"""Admin chunk workflow: uploader recorded, mandatory review note, no self-verification,
edits cancel verification, delete is audited. Uses an in-memory fake instead of Supabase."""
import asyncio
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.api.v1 import admin
from app.schemas.rag import ChunkCreateRequest, ChunkUpdateRequest, ChunkVerifyRequest

NOTE = "compared with printed edition vol 1 p 128: identical"


class _Res:
    def __init__(self, data):
        self.data = data


class _Query:
    def __init__(self, db, table):
        self.db, self.table = db, table
        self.op, self.payload, self.filters = "select", None, []

    def select(self, *a, **k):
        self.op = "select"
        return self

    def insert(self, row):
        self.op, self.payload = "insert", row
        return self

    def update(self, row):
        self.op, self.payload = "update", row
        return self

    def delete(self):
        self.op = "delete"
        return self

    def eq(self, col, val):
        self.filters.append((col, val))
        return self

    def limit(self, n):
        return self

    def execute(self):
        rows = self.db.tables.setdefault(self.table, [])
        if self.op == "insert":
            if self.db.insert_error:
                raise Exception(self.db.insert_error)
            rows.append(dict(self.payload))
            return _Res([dict(self.payload)])
        match = [r for r in rows if all(r.get(c) == v for c, v in self.filters)]
        if self.op == "select":
            return _Res([dict(r) for r in match])
        if self.op == "update":
            if self.db.update_error:
                raise Exception(self.db.update_error)
            for r in match:
                r.update(self.payload)
            return _Res([dict(r) for r in match])
        if self.op == "delete":
            for r in match:
                rows.remove(r)
            return _Res([dict(r) for r in match])


class _DB:
    def __init__(self):
        self.tables = {
            "reference_documents": [{"id": "d1", "madhhab": "hanbali"}],
            "reference_chunks": [],
            "chunk_status_log": [],
        }
        self.insert_error = None
        self.update_error = None

    def table(self, name):
        return _Query(self, name)

    def chunk(self, cid="c1"):
        return next(r for r in self.tables["reference_chunks"] if r["id"] == cid)


@pytest.fixture
def db(monkeypatch):
    fake = _DB()
    monkeypatch.setattr(admin, "get_supabase_admin", lambda: fake)
    monkeypatch.setattr(
        admin,
        "embedding_service",
        SimpleNamespace(is_real=True, embed_text=lambda text, task: [float(len(text))] * admin.EMBEDDING_DIM),
    )
    return fake


def run(coro):
    return asyncio.run(coro)


def add_chunk(db, status="DEMO_DATA", uploaded_by="u1", cid="c1"):
    db.tables["reference_chunks"].append({
        "id": cid, "document_id": "d1", "madhhab": "hanbali", "content": "old text",
        "embedding": [1.0] * admin.EMBEDDING_DIM, "page_number": 128, "volume": 1, "chapter": "ch",
        "source_status": status, "uploaded_by": uploaded_by, "verified_by": None, "review_note": None,
    })


def verify(db, status_val="VERIFIED_CORPUS", admin_id="u2", note=NOTE, cid="c1"):
    body = ChunkVerifyRequest(review_note=note) if note else None
    return run(admin.update_chunk_verification(cid, status_val, body, admin_id))


def code_of(excinfo):
    return excinfo.value.status_code


# --- upload ---------------------------------------------------------------------------
def test_create_chunk_records_uploader_and_starts_as_demo(db):
    req = ChunkCreateRequest(document_id="d1", madhhab="hanbali", chapter="ch", page_number=5,
                             content="some text", source_status="VERIFIED_CORPUS")
    out = run(admin.create_reference_chunk(req, "u1"))
    row = db.chunk(out["chunk_id"])
    assert row["uploaded_by"] == "u1"
    assert row["source_status"] == "DEMO_DATA"


def test_create_duplicate_chunk_returns_409(db):
    db.insert_error = 'duplicate key value violates unique constraint "reference_chunks_no_duplicates"'
    req = ChunkCreateRequest(document_id="d1", madhhab="hanbali", chapter="ch", page_number=5, content="x")
    with pytest.raises(HTTPException) as exc:
        run(admin.create_reference_chunk(req, "u1"))
    assert code_of(exc) == 409


# --- verification -------------------------------------------------------------------
def test_verify_requires_review_note(db):
    add_chunk(db)
    with pytest.raises(HTTPException) as exc:
        verify(db, note=None)
    assert code_of(exc) == 400
    with pytest.raises(HTTPException) as exc:
        verify(db, note=" " * 12 + "ok")  # long enough for the schema, empty after strip
    assert code_of(exc) == 400
    assert db.chunk()["source_status"] == "DEMO_DATA"


def test_uploader_cannot_verify_own_chunk(db):
    add_chunk(db, uploaded_by="u1")
    with pytest.raises(HTTPException) as exc:
        verify(db, admin_id="u1")
    assert code_of(exc) == 403
    assert db.chunk()["source_status"] == "DEMO_DATA"


def test_another_admin_can_verify_and_it_is_recorded(db):
    add_chunk(db, uploaded_by="u1")
    out = verify(db, admin_id="u2")
    row = db.chunk()
    assert out["updated_status"] == "VERIFIED_CORPUS"
    assert row["source_status"] == "VERIFIED_CORPUS"
    assert row["verified_by"] == "u2"
    assert row["review_note"] == NOTE


def test_verifying_twice_is_rejected(db):
    add_chunk(db, status="VERIFIED_CORPUS")
    with pytest.raises(HTTPException) as exc:
        verify(db, admin_id="u3")
    assert code_of(exc) == 409


def test_database_guard_errors_are_translated(db):
    add_chunk(db)
    db.update_error = "the document has no edition details; page numbers are meaningless without them"
    with pytest.raises(HTTPException) as exc:
        verify(db)
    assert code_of(exc) == 400
    db.update_error = "the person who uploaded a chunk cannot verify it"
    with pytest.raises(HTTPException) as exc:
        verify(db)
    assert code_of(exc) == 403


def test_unverify_clears_verification_data(db):
    add_chunk(db)
    verify(db)
    verify(db, status_val="DEMO_DATA", note=None)
    row = db.chunk()
    assert row["source_status"] == "DEMO_DATA"
    assert row["verified_by"] is None and row["review_note"] is None


# --- edit -----------------------------------------------------------------------------
def test_editing_text_reembeds_and_returns_verified_chunk_to_demo(db):
    add_chunk(db)
    verify(db)
    out = run(admin.update_reference_chunk("c1", ChunkUpdateRequest(content="fixed text"), "u2"))
    row = db.chunk()
    assert out["needs_review"] is True
    assert row["content"] == "fixed text"
    assert row["embedding"] == [float(len("fixed text"))] * admin.EMBEDDING_DIM
    assert row["source_status"] == "DEMO_DATA"
    assert row["verified_by"] is None and row["review_note"] is None


def test_editing_section_only_keeps_verification(db):
    add_chunk(db)
    verify(db)
    out = run(admin.update_reference_chunk("c1", ChunkUpdateRequest(section="new section"), "u2"))
    assert out["needs_review"] is False
    assert db.chunk()["source_status"] == "VERIFIED_CORPUS"


def test_edit_with_no_fields_or_missing_chunk(db):
    add_chunk(db)
    with pytest.raises(HTTPException) as exc:
        run(admin.update_reference_chunk("c1", ChunkUpdateRequest(), "u1"))
    assert code_of(exc) == 400
    with pytest.raises(HTTPException) as exc:
        run(admin.update_reference_chunk("nope", ChunkUpdateRequest(content="x"), "u1"))
    assert code_of(exc) == 404


def test_edit_rejects_blank_content_and_bad_page(db):
    add_chunk(db)
    with pytest.raises(HTTPException) as exc:
        run(admin.update_reference_chunk("c1", ChunkUpdateRequest(content="   "), "u1"))
    assert code_of(exc) == 400
    with pytest.raises(HTTPException) as exc:
        run(admin.update_reference_chunk("c1", ChunkUpdateRequest(page_number=0), "u1"))
    assert code_of(exc) == 400


# --- delete ---------------------------------------------------------------------------
def test_delete_removes_chunk_and_leaves_a_log_row(db):
    add_chunk(db, status="VERIFIED_CORPUS")
    run(admin.delete_reference_chunk("c1", "u2"))
    assert db.tables["reference_chunks"] == []
    log = db.tables["chunk_status_log"][0]
    assert log["to_status"] == "DELETED" and log["changed_by"] == "u2"


def test_delete_missing_chunk_returns_404(db):
    with pytest.raises(HTTPException) as exc:
        run(admin.delete_reference_chunk("nope", "u1"))
    assert code_of(exc) == 404
