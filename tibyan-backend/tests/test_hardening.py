"""Hardening tests (mocked DB, no network). They prove Python logic only, not live DB/RLS."""
import pytest
import httpx
from unittest.mock import patch
from postgrest.exceptions import APIError
from app.main import app
from app.core.security import get_current_user_id, verify_tree_access
from app.api.v1.trees import _SAVED_TREES_LOCAL
from tests.fake_db import FakeDB
from fastapi import HTTPException

GRAPH = {"tree_id": "t1", "topic": "الوضوء", "madhhab": "hanbali", "root_node_id": "root",
         "nodes": [{"id": "root", "type": "topic_root", "label": "الوضوء"}], "edges": []}


def client():
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")


@pytest.fixture
def db():
    fake = FakeDB()
    _SAVED_TREES_LOCAL.clear()
    with patch("app.core.security.get_supabase_admin", return_value=fake), \
         patch("app.api.v1.trees.get_supabase_admin", return_value=fake):
        yield fake
    app.dependency_overrides.clear()
    _SAVED_TREES_LOCAL.clear()


def as_user(uid):
    app.dependency_overrides[get_current_user_id] = lambda: uid


def add_tree(db, tid, owner, public, graph_extra=None):
    g = {**GRAPH, "tree_id": tid, **(graph_extra or {})}
    db.store.setdefault("knowledge_trees", []).append(
        {"id": tid, "user_id": owner, "is_public": public, "full_graph_json": g})


@pytest.mark.asyncio
async def test_get_tree_requires_auth(db):
    async with client() as c:
        r = await c.get("/api/v1/trees/t1")
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_get_tree_owner_ok_other_denied_public_ok_missing_404(db):
    add_tree(db, "priv", "owner", False)
    add_tree(db, "pub", "owner", True)
    async with client() as c:
        as_user("owner");  assert (await c.get("/api/v1/trees/priv")).status_code == 200
        as_user("other");  assert (await c.get("/api/v1/trees/priv")).status_code == 403
        as_user("other");  assert (await c.get("/api/v1/trees/pub")).status_code == 200
        as_user("other");  assert (await c.get("/api/v1/trees/nope")).status_code == 404


@pytest.mark.asyncio
async def test_graph_payload_cannot_grant_access(db):
    # Payload claims is_public/user_id, but DB columns say private/owner.
    add_tree(db, "priv", "owner", False, {"user_id": "other", "is_public": True})
    as_user("other")
    async with client() as c:
        assert (await c.get("/api/v1/trees/priv")).status_code == 403


@pytest.mark.asyncio
@pytest.mark.parametrize("bad", ["false", "true", 1, "yes", None])
async def test_malformed_is_public_is_not_public(db, bad):
    add_tree(db, "x", "owner", bad)
    as_user("other")
    async with client() as c:
        assert (await c.get("/api/v1/trees/x")).status_code == 403


@pytest.mark.asyncio
async def test_db_says_no_row_cache_must_not_serve(db):
    # Real postgrest raises APIError PGRST116 on .single() with zero rows.
    _SAVED_TREES_LOCAL["ghost"] = {**GRAPH, "tree_id": "ghost", "user_id": "other", "is_public": True}
    with pytest.raises(HTTPException) as e:
        await verify_tree_access("ghost", "other")
    assert e.value.status_code == 404


@pytest.mark.asyncio
async def test_other_db_error_fails_closed_503_not_cache(db):
    _SAVED_TREES_LOCAL["c"] = {**GRAPH, "tree_id": "c", "user_id": "u", "is_public": True}

    class Boom:
        def table(self, *_):
            raise APIError({"message": "perm", "code": "42501", "hint": None, "details": None})
    with patch("app.core.security.get_supabase_admin", return_value=Boom()):
        with pytest.raises(HTTPException) as e:
            await verify_tree_access("c", "u")
    assert e.value.status_code == 503


@pytest.mark.asyncio
async def test_saved_trees_only_own_even_when_db_empty(db):
    _SAVED_TREES_LOCAL["a"] = {**GRAPH, "tree_id": "a", "user_id": "alice", "is_public": False}
    _SAVED_TREES_LOCAL["b"] = {**GRAPH, "tree_id": "b", "user_id": "bob", "is_public": False}
    add_tree(db, "mine", "alice", False)
    as_user("alice")
    async with client() as c:
        r = await c.get("/api/v1/trees/user/saved")
    assert [t["tree_id"] for t in r.json()] == ["mine"]


@pytest.mark.asyncio
async def test_saved_trees_offline_cache_is_owner_filtered(db):
    _SAVED_TREES_LOCAL["a"] = {**GRAPH, "tree_id": "a", "user_id": "alice", "is_public": False}
    _SAVED_TREES_LOCAL["b"] = {**GRAPH, "tree_id": "b", "user_id": "bob", "is_public": False}

    class Down:
        def table(self, *_): raise ConnectionError("down")
    as_user("alice")
    with patch("app.api.v1.trees.get_supabase_admin", return_value=Down()):
        async with client() as c:
            r = await c.get("/api/v1/trees/user/saved")
    assert [t["tree_id"] for t in r.json()] == ["a"]


@pytest.mark.asyncio
async def test_rag_endpoints_require_auth(db):
    async with client() as c:
        assert (await c.get("/api/v1/rag/documents")).status_code == 401
        assert (await c.post("/api/v1/rag/search", json={"query": "الصلاة"})).status_code == 401


@pytest.mark.asyncio
async def test_generate_fails_loudly_when_configured_db_write_fails(db):
    class FailInsert:
        def table(self, *_): raise ConnectionError("write failed")
    as_user("alice")
    with patch("app.api.v1.trees.get_supabase_admin", return_value=FailInsert()), \
         patch("app.api.v1.trees.settings") as s:
        s.SUPABASE_URL, s.SUPABASE_SERVICE_ROLE_KEY = "https://x.supabase.co", "k"
        async with client() as c:
            r = await c.post("/api/v1/trees/generate", json={"topic": "الوضوء", "madhhab": "hanbali"})
    assert r.status_code == 503
    assert _SAVED_TREES_LOCAL == {}


@pytest.mark.asyncio
async def test_cors_rejects_foreign_origin(db):
    async with client() as c:
        r = await c.options("/api/v1/trees/user/saved", headers={
            "Origin": "https://evil.example", "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in r.headers
