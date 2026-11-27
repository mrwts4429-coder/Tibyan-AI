import asyncio
import logging
import uuid
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import settings
from app.core.database import get_supabase_admin
from app.core.security import get_current_admin_user_id
from app.schemas.rag import (
    ChunkCreateRequest,
    ChunkUpdateRequest,
    ChunkVerifyRequest,
    DocumentCreateRequest,
)
from app.services.embedding_service import embedding_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/admin", tags=["Admin Content Management"])

EMBEDDING_DIM = settings.EMBEDDING_DIMENSIONS
VerifyStatus = Literal["VERIFIED_CORPUS", "DEMO_DATA", "SOURCE_UNAVAILABLE"]

# Fields that make up the text and its citation. Editing any of them cancels a verification.
CITATION_FIELDS = {"content", "page_number", "volume", "chapter"}


def _http_error(code: int, detail: str) -> HTTPException:
    return HTTPException(status_code=code, detail=detail)


def _guard_error(e: Exception) -> Optional[HTTPException]:
    """Translate errors raised by the database guard triggers (migration 05) into clear HTTP errors."""
    msg = str(e)
    if "cannot verify it" in msg:
        return _http_error(403, "\u0644\u0627 \u064a\u0645\u0643\u0646 \u0644\u0645\u0646 \u0631\u0641\u0639 \u0627\u0644\u0645\u0642\u0637\u0639 \u0623\u0646 \u064a\u0648\u062b\u0651\u0642\u0647 \u0628\u0646\u0641\u0633\u0647")
    if "review_note" in msg:
        return _http_error(400, "\u0645\u0644\u0627\u062d\u0638\u0629 \u0627\u0644\u0645\u0631\u0627\u062c\u0639\u0629 (\u0627\u0644\u0637\u0628\u0639\u0629 \u0648\u0627\u0644\u0635\u0641\u062d\u0629) \u0645\u0637\u0644\u0648\u0628\u0629")
    if "edition details" in msg:
        return _http_error(400, "\u0644\u0627 \u064a\u0645\u0643\u0646 \u0627\u0644\u062a\u0648\u062b\u064a\u0642: \u0628\u064a\u0627\u0646\u0627\u062a \u0637\u0628\u0639\u0629 \u0627\u0644\u0643\u062a\u0627\u0628 \u0646\u0627\u0642\u0635\u0629")
    if "duplicate key" in msg or "23505" in msg:
        return _http_error(409, "\u0647\u0630\u0627 \u0627\u0644\u0645\u0642\u0637\u0639 \u0645\u0648\u062c\u0648\u062f \u0628\u0627\u0644\u0641\u0639\u0644 \u0641\u064a \u0646\u0641\u0633 \u0627\u0644\u0635\u0641\u062d\u0629")
    return None


async def _embed_content(content: str, admin_id: str):
    """Real embeddings only (dev fallback vectors are meaningless)."""
    if not embedding_service.is_real and settings.ENVIRONMENT != "development":
        raise _http_error(503, "\u062e\u062f\u0645\u0629 \u0627\u0644\u062a\u0636\u0645\u064a\u0646 (Embedding) \u063a\u064a\u0631 \u0645\u064f\u0647\u064a\u0651\u0623\u0629")

    try:
        vector = await asyncio.to_thread(
            embedding_service.embed_text, content, "RETRIEVAL_DOCUMENT"
        )
    except Exception as e:
        logger.error(f"Admin {admin_id}: embedding failed: {e}")
        raise _http_error(502, "\u0641\u0634\u0644 \u062a\u0648\u0644\u064a\u062f \u0627\u0644\u062a\u0636\u0645\u064a\u0646 (Embedding)")

    if len(vector) != EMBEDDING_DIM:
        logger.error(f"Embedding length {len(vector)} != {EMBEDDING_DIM}")
        raise _http_error(500, "\u0637\u0648\u0644 \u0645\u062a\u062c\u0647 \u0627\u0644\u062a\u0636\u0645\u064a\u0646 \u0644\u0627 \u064a\u0637\u0627\u0628\u0642 \u0627\u0644\u0645\u062e\u0637\u0637")
    return vector


@router.post("/documents", status_code=status.HTTP_201_CREATED)
async def create_reference_document(
    doc: DocumentCreateRequest,
    admin_id: str = Depends(get_current_admin_user_id),
):
    """Admin-only: create a reference book. Always starts as DEMO_DATA."""
    if not doc.title.strip() or not doc.author.strip():
        raise _http_error(400, "\u0639\u0646\u0648\u0627\u0646 \u0627\u0644\u0643\u062a\u0627\u0628 \u0648\u0627\u0633\u0645 \u0627\u0644\u0645\u0624\u0644\u0641 \u0645\u0637\u0644\u0648\u0628\u0627\u0646")

    db = get_supabase_admin()
    doc_id = str(uuid.uuid4())
    try:
        res = db.table("reference_documents").insert({
            "id": doc_id,
            "title": doc.title.strip(),
            "author": doc.author.strip(),
            "madhhab": doc.madhhab,
            "edition_details": doc.edition_details,
            "publication_year": doc.publication_year,
            "source_status": "DEMO_DATA",  # never trusted from the request
        }).execute()
    except Exception as e:
        logger.error(f"Admin {admin_id}: failed to create document: {e}")
        raise _http_error(500, "\u0641\u0634\u0644 \u062d\u0641\u0638 \u0627\u0644\u0643\u062a\u0627\u0628 \u0641\u064a \u0642\u0627\u0639\u062f\u0629 \u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a")

    logger.info(f"Admin {admin_id} created document {doc_id}")
    return {"status": "success", "document_id": doc_id, "data": res.data}


@router.post("/chunks", status_code=status.HTTP_201_CREATED)
async def create_reference_chunk(
    chunk: ChunkCreateRequest,
    admin_id: str = Depends(get_current_admin_user_id),
):
    """Admin-only: index a text chunk. Always starts as DEMO_DATA, recorded with its uploader."""
    content = chunk.content.strip()
    if not content:
        raise _http_error(400, "\u0646\u0635 \u0627\u0644\u0645\u0642\u0637\u0639 \u0641\u0627\u0631\u063a")
    if chunk.page_number < 1:
        raise _http_error(400, "\u0631\u0642\u0645 \u0627\u0644\u0635\u0641\u062d\u0629 \u064a\u062c\u0628 \u0623\u0646 \u064a\u0643\u0648\u0646 \u0645\u0648\u062c\u0628\u0627\u064b")

    db = get_supabase_admin()

    # The book must exist and the chunk's madhhab must match the book's madhhab.
    try:
        doc_res = (
            db.table("reference_documents")
            .select("id, madhhab")
            .eq("id", chunk.document_id)
            .limit(1)
            .execute()
        )
    except Exception as e:
        logger.error(f"Admin {admin_id}: document lookup failed: {e}")
        raise _http_error(500, "\u062a\u0639\u0630\u0631 \u0627\u0644\u062a\u062d\u0642\u0642 \u0645\u0646 \u0627\u0644\u0643\u062a\u0627\u0628 \u0627\u0644\u0645\u0631\u062c\u0639\u064a")

    if not doc_res.data:
        raise _http_error(404, "\u0627\u0644\u0643\u062a\u0627\u0628 \u0627\u0644\u0645\u0631\u062c\u0639\u064a \u063a\u064a\u0631 \u0645\u0648\u062c\u0648\u062f")
    if doc_res.data[0]["madhhab"] != chunk.madhhab:
        raise _http_error(400, "\u0645\u0630\u0647\u0628 \u0627\u0644\u0645\u0642\u0637\u0639 \u0644\u0627 \u064a\u0637\u0627\u0628\u0642 \u0645\u0630\u0647\u0628 \u0627\u0644\u0643\u062a\u0627\u0628")

    vector = await _embed_content(content, admin_id)

    chunk_id = str(uuid.uuid4())
    try:
        res = db.table("reference_chunks").insert({
            "id": chunk_id,
            "document_id": chunk.document_id,
            "madhhab": chunk.madhhab,
            "chapter": chunk.chapter,
            "section": chunk.section,
            "volume": chunk.volume,
            "page_number": chunk.page_number,
            "content": content,
            "embedding": vector,
            "source_status": "DEMO_DATA",  # never trusted from the request
            "uploaded_by": admin_id,
        }).execute()
    except Exception as e:
        mapped = _guard_error(e)
        if mapped:
            raise mapped
        logger.error(f"Admin {admin_id}: failed to index chunk: {e}")
        raise _http_error(500, "\u0641\u0634\u0644 \u062d\u0641\u0638 \u0627\u0644\u0645\u0642\u0637\u0639 \u0641\u064a \u0642\u0627\u0639\u062f\u0629 \u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a")

    logger.info(f"Admin {admin_id} indexed chunk {chunk_id} (doc {chunk.document_id})")
    return {"status": "success", "chunk_id": chunk_id, "data": res.data}


@router.patch("/chunks/{chunk_id}/verify")
async def update_chunk_verification(
    chunk_id: str,
    status_val: VerifyStatus,
    body: Optional[ChunkVerifyRequest] = None,
    admin_id: str = Depends(get_current_admin_user_id),
):
    """
    Admin-only: change a chunk's verification status.

    Verifying requires a review_note (edition + page compared against the printed book),
    and the person who uploaded the chunk cannot verify it. Every change is stored in
    chunk_status_log by the database.
    """
    db = get_supabase_admin()

    try:
        existing = (
            db.table("reference_chunks")
            .select("id, source_status, uploaded_by")
            .eq("id", chunk_id)
            .limit(1)
            .execute()
        )
    except Exception as e:
        logger.error(f"Admin {admin_id}: chunk lookup failed: {e}")
        raise _http_error(500, "\u062a\u0639\u0630\u0631 \u0642\u0631\u0627\u0621\u0629 \u0627\u0644\u0645\u0642\u0637\u0639")

    if not existing.data:
        raise _http_error(404, "\u0627\u0644\u0645\u0642\u0637\u0639 \u063a\u064a\u0631 \u0645\u0648\u062c\u0648\u062f")

    row = existing.data[0]
    old_status = row["source_status"]

    if status_val == "VERIFIED_CORPUS":
        if old_status == "VERIFIED_CORPUS":
            raise _http_error(409, "\u0627\u0644\u0645\u0642\u0637\u0639 \u0645\u0648\u062b\u0651\u0642 \u0628\u0627\u0644\u0641\u0639\u0644")
        if body is None or len(body.review_note.strip()) < 10:
            raise _http_error(400, "\u0645\u0644\u0627\u062d\u0638\u0629 \u0627\u0644\u0645\u0631\u0627\u062c\u0639\u0629 (\u0627\u0644\u0637\u0628\u0639\u0629 \u0648\u0627\u0644\u0635\u0641\u062d\u0629 \u0627\u0644\u062a\u064a \u0637\u0627\u0628\u0642\u062a\u0647\u0627) \u0645\u0637\u0644\u0648\u0628\u0629 \u0644\u0644\u062a\u0648\u062b\u064a\u0642")
        if not embedding_service.is_real and settings.ENVIRONMENT != "development":
            raise _http_error(503, "\u0644\u0627 \u064a\u0645\u0643\u0646 \u0627\u0644\u062a\u0648\u062b\u064a\u0642: \u062e\u062f\u0645\u0629 \u0627\u0644\u062a\u0636\u0645\u064a\u0646 \u063a\u064a\u0631 \u0645\u064f\u0647\u064a\u0651\u0623\u0629")
        uploader = row.get("uploaded_by")
        if uploader and str(uploader) == str(admin_id):
            raise _http_error(403, "\u0644\u0627 \u064a\u0645\u0643\u0646 \u0644\u0645\u0646 \u0631\u0641\u0639 \u0627\u0644\u0645\u0642\u0637\u0639 \u0623\u0646 \u064a\u0648\u062b\u0651\u0642\u0647 \u0628\u0646\u0641\u0633\u0647")
        changes = {
            "source_status": status_val,
            "verified_by": admin_id,
            "review_note": body.review_note.strip(),
        }
    else:
        changes = {"source_status": status_val, "verified_by": None, "review_note": None}

    try:
        db.table("reference_chunks").update(changes).eq("id", chunk_id).execute()
    except Exception as e:
        mapped = _guard_error(e)
        if mapped:
            raise mapped
        logger.error(f"Admin {admin_id}: failed to update chunk {chunk_id}: {e}")
        raise _http_error(500, "\u0641\u0634\u0644 \u062a\u062d\u062f\u064a\u062b \u062d\u0627\u0644\u0629 \u0627\u0644\u0645\u0642\u0637\u0639")

    logger.warning(
        f"AUDIT: admin={admin_id} chunk={chunk_id} status {old_status} -> {status_val}"
    )
    return {
        "status": "success",
        "chunk_id": chunk_id,
        "previous_status": old_status,
        "updated_status": status_val,
        "verified_by": admin_id if status_val == "VERIFIED_CORPUS" else None,
    }


@router.patch("/chunks/{chunk_id}")
async def update_reference_chunk(
    chunk_id: str,
    patch: ChunkUpdateRequest,
    admin_id: str = Depends(get_current_admin_user_id),
):
    """
    Admin-only: fix a chunk (typo, wrong page...). Changing the text or its citation
    returns a verified chunk to DEMO_DATA, so it needs a new human review.
    """
    fields = {
        name: getattr(patch, name)
        for name in ("chapter", "section", "volume", "page_number", "content")
        if getattr(patch, name) is not None
    }
    if not fields:
        raise _http_error(400, "\u0644\u0627 \u062a\u0648\u062c\u062f \u062d\u0642\u0648\u0644 \u0644\u0644\u062a\u0639\u062f\u064a\u0644")

    if "content" in fields:
        fields["content"] = fields["content"].strip()
        if not fields["content"]:
            raise _http_error(400, "\u0646\u0635 \u0627\u0644\u0645\u0642\u0637\u0639 \u0641\u0627\u0631\u063a")
    if "page_number" in fields and fields["page_number"] < 1:
        raise _http_error(400, "\u0631\u0642\u0645 \u0627\u0644\u0635\u0641\u062d\u0629 \u064a\u062c\u0628 \u0623\u0646 \u064a\u0643\u0648\u0646 \u0645\u0648\u062c\u0628\u0627\u064b")
    if "volume" in fields and fields["volume"] < 1:
        raise _http_error(400, "\u0631\u0642\u0645 \u0627\u0644\u0645\u062c\u0644\u062f \u064a\u062c\u0628 \u0623\u0646 \u064a\u0643\u0648\u0646 \u0645\u0648\u062c\u0628\u0627\u064b")
    if "chapter" in fields and not fields["chapter"].strip():
        raise _http_error(400, "\u0627\u0633\u0645 \u0627\u0644\u0628\u0627\u0628 \u0641\u0627\u0631\u063a")

    db = get_supabase_admin()
    try:
        existing = (
            db.table("reference_chunks")
            .select("id, source_status")
            .eq("id", chunk_id)
            .limit(1)
            .execute()
        )
    except Exception as e:
        logger.error(f"Admin {admin_id}: chunk lookup failed: {e}")
        raise _http_error(500, "\u062a\u0639\u0630\u0631 \u0642\u0631\u0627\u0621\u0629 \u0627\u0644\u0645\u0642\u0637\u0639")

    if not existing.data:
        raise _http_error(404, "\u0627\u0644\u0645\u0642\u0637\u0639 \u063a\u064a\u0631 \u0645\u0648\u062c\u0648\u062f")
    old_status = existing.data[0]["source_status"]

    changes = dict(fields)
    if "content" in fields:
        # A new text needs a new embedding, otherwise search would match the old text.
        changes["embedding"] = await _embed_content(fields["content"], admin_id)

    new_status = old_status
    if old_status == "VERIFIED_CORPUS" and CITATION_FIELDS & set(fields):
        new_status = "DEMO_DATA"
        changes.update({"source_status": new_status, "verified_by": None, "review_note": None})

    try:
        db.table("reference_chunks").update(changes).eq("id", chunk_id).execute()
    except Exception as e:
        mapped = _guard_error(e)
        if mapped:
            raise mapped
        logger.error(f"Admin {admin_id}: failed to edit chunk {chunk_id}: {e}")
        raise _http_error(500, "\u0641\u0634\u0644 \u062a\u0639\u062f\u064a\u0644 \u0627\u0644\u0645\u0642\u0637\u0639")

    logger.warning(
        f"AUDIT: admin={admin_id} chunk={chunk_id} edited fields={sorted(fields)} "
        f"status {old_status} -> {new_status}"
    )
    return {
        "status": "success",
        "chunk_id": chunk_id,
        "previous_status": old_status,
        "updated_status": new_status,
        "needs_review": new_status != old_status,
    }


@router.delete("/chunks/{chunk_id}")
async def delete_reference_chunk(
    chunk_id: str,
    admin_id: str = Depends(get_current_admin_user_id),
):
    """Admin-only: delete a chunk (audited in logs and in chunk_status_log)."""
    db = get_supabase_admin()
    try:
        existing = (
            db.table("reference_chunks")
            .select("id, source_status")
            .eq("id", chunk_id)
            .limit(1)
            .execute()
        )
    except Exception as e:
        logger.error(f"Admin {admin_id}: chunk lookup failed: {e}")
        raise _http_error(500, "\u062a\u0639\u0630\u0631 \u0642\u0631\u0627\u0621\u0629 \u0627\u0644\u0645\u0642\u0637\u0639")

    if not existing.data:
        raise _http_error(404, "\u0627\u0644\u0645\u0642\u0637\u0639 \u063a\u064a\u0631 \u0645\u0648\u062c\u0648\u062f")
    old_status = existing.data[0]["source_status"]

    try:
        db.table("reference_chunks").delete().eq("id", chunk_id).execute()
    except Exception as e:
        logger.error(f"Admin {admin_id}: failed to delete chunk {chunk_id}: {e}")
        raise _http_error(500, "\u0641\u0634\u0644 \u062d\u0630\u0641 \u0627\u0644\u0645\u0642\u0637\u0639")

    # Best effort: keep a trace in the database as well (the chunk row itself is gone).
    try:
        db.table("chunk_status_log").insert({
            "chunk_id": chunk_id,
            "from_status": old_status,
            "to_status": "DELETED",
            "changed_by": admin_id,
        }).execute()
    except Exception as e:
        logger.warning(f"Admin {admin_id}: could not write delete log for {chunk_id}: {e}")

    logger.warning(f"AUDIT: admin={admin_id} chunk={chunk_id} deleted (was {old_status})")
    return {"status": "success", "chunk_id": chunk_id, "deleted": True}
