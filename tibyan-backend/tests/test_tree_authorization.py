"""
Tree Authorization Tests — Tibyan AI
=====================================
Covers both the local-cache fallback path (DB unavailable) and the
database-authoritative path (DB reachable), including:

  Local-cache fallback path (DB unreachable):
    - Owner accesses own private tree (200)
    - Intruder denied access to private tree (403) + no session/secrets created
    - Guest accesses public tree (200)
    - Non-existent tree raises 404

  Database-authoritative path (DB reachable — new tests):
    - Owner accesses own private tree via DB row (200)
    - Intruder denied via DB row (403) — local cache cannot override
    - Public tree accessible to any authenticated student via DB row (200)
    - DB row with missing user_id fails closed (403)
    - DB row with empty-string user_id fails closed (403)
    - DB row with is_public=False and correct owner passes (200)
    - DB denial cannot be bypassed by seeding local cache (403 stands)
    - No session, secret store changes, or DB inserts on unauthorized DB-path access
"""
import pytest
import httpx
from unittest.mock import MagicMock, patch, AsyncMock
from app.main import app
from app.core.security import get_current_user_id
from app.api.v1.trees import _SAVED_TREES_LOCAL
from app.services.quiz_engine import _LOCAL_QUIZ_STORE, _LOCAL_SECRETS_STORE

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
PRIVATE_TREE_ID = "tree-private-owner-123"
PUBLIC_TREE_ID = "tree-public-open-456"
NON_EXISTENT_TREE_ID = "tree-does-not-exist-999"
DB_ONLY_PRIVATE_TREE_ID = "tree-db-only-private-789"
DB_ONLY_PUBLIC_TREE_ID = "tree-db-only-public-abc"
DB_MISSING_OWNER_TREE_ID = "tree-db-missing-owner-def"
DB_EMPTY_OWNER_TREE_ID = "tree-db-empty-owner-ghi"

OWNER_USER_ID = "student-owner-id"
INTRUDER_USER_ID = "student-intruder-id"
GUEST_USER_ID = "student-guest-id"

SAMPLE_TREE_GRAPH = {
    "topic": "شروط الصلاة وأركانها",
    "madhhab": "hanbali",
    "root_node_id": "root",
    "nodes": [
        {"id": "root", "type": "topic_root", "label": "الصلاة", "category": "مبحث"},
        {
            "id": "c1",
            "type": "condition",
            "label": "طهارة الحدث",
            "category": "شرط",
            "evidence": "لا يقبل الله صلاة بغير طهور",
            "book_name": "الروض المربع",
            "page_number": 128,
        },
        {
            "id": "c2",
            "type": "condition",
            "label": "ستر العورة",
            "category": "شرط",
            "evidence": "خذوا زينتكم عند كل مسجد",
            "book_name": "الروض المربع",
            "page_number": 129,
        },
    ],
    "edges": [
        {"id": "e1", "source": "root", "target": "c1"},
        {"id": "e2", "source": "root", "target": "c2"},
    ],
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_db_row(tree_id: str, user_id: str, is_public: bool) -> dict:
    """Simulate a full knowledge_trees DB row with top-level auth columns."""
    return {
        "id": tree_id,
        "user_id": user_id,
        "is_public": is_public,
        "topic": SAMPLE_TREE_GRAPH["topic"],
        "madhhab": SAMPLE_TREE_GRAPH["madhhab"],
        "root_node_id": SAMPLE_TREE_GRAPH["root_node_id"],
        # full_graph_json is the nested graph blob — it intentionally does NOT
        # contain user_id or is_public, mirroring the real DB column structure.
        "full_graph_json": SAMPLE_TREE_GRAPH,
    }


def _make_mock_db_returning(db_row: dict) -> MagicMock:
    """Return a mock DB client whose .table().select().eq().single().execute()
    returns the given row as res.data (a dict), simulating a successful DB lookup."""
    mock_db = MagicMock()
    mock_res = MagicMock()
    mock_res.data = db_row
    mock_db.table.return_value.select.return_value.eq.return_value.single.return_value.execute.return_value = mock_res
    mock_db.table.return_value.insert.return_value.execute.return_value = MagicMock(data=[])
    mock_db.table.return_value.update.return_value.execute.return_value = MagicMock(data=[])
    return mock_db


def _make_mock_db_returning_empty() -> MagicMock:
    """Return a mock DB client whose single().execute() returns data=[] (tree not in DB)."""
    mock_db = MagicMock()
    mock_res = MagicMock()
    mock_res.data = []  # list, not dict → tree not found in DB
    mock_db.table.return_value.select.return_value.eq.return_value.single.return_value.execute.return_value = mock_res
    mock_db.table.return_value.insert.return_value.execute.return_value = MagicMock(data=[])
    mock_db.table.return_value.update.return_value.execute.return_value = MagicMock(data=[])
    return mock_db


def _make_mock_db_unavailable() -> MagicMock:
    """Return a mock DB client that raises an exception, simulating DB unreachable."""
    mock_db = MagicMock()
    mock_db.table.return_value.select.return_value.eq.return_value.single.return_value.execute.side_effect = (
        ConnectionError("Simulated DB unreachable")
    )
    mock_db.table.return_value.insert.return_value.execute.return_value = MagicMock(data=[])
    mock_db.table.return_value.update.return_value.execute.return_value = MagicMock(data=[])
    return mock_db


# ---------------------------------------------------------------------------
# Shared fixture — cleans state before/after each test
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def cleanup_state():
    """Clean local stores and dependency overrides around each test."""
    # Snapshot keys before test to restore only test-added entries
    keys_before = set(_SAVED_TREES_LOCAL.keys())
    yield
    for k in list(_SAVED_TREES_LOCAL.keys()):
        if k not in keys_before:
            _SAVED_TREES_LOCAL.pop(k, None)
    app.dependency_overrides.clear()


# ===========================================================================
# GROUP A — LOCAL CACHE FALLBACK PATH (DB unavailable)
# These tests verify the offline/dev fallback path.
# The mock DB raises ConnectionError so verify_tree_access falls through to cache.
# ===========================================================================

@pytest.mark.asyncio
async def test_cache_owner_can_access_own_private_tree():
    """[Cache path] Owner can start a quiz on their own private tree when DB is unavailable."""
    _SAVED_TREES_LOCAL[PRIVATE_TREE_ID] = {
        **SAMPLE_TREE_GRAPH,
        "tree_id": PRIVATE_TREE_ID,
        "user_id": OWNER_USER_ID,
        "is_public": False,
    }
    app.dependency_overrides[get_current_user_id] = lambda: OWNER_USER_ID

    mock_db = _make_mock_db_unavailable()
    with patch("app.core.security.get_supabase_admin", return_value=mock_db), \
         patch("app.core.database.get_supabase_admin", return_value=mock_db), \
         patch("app.services.quiz_engine.get_supabase_admin", return_value=mock_db):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/api/v1/quiz/visual/start", json={"tree_id": PRIVATE_TREE_ID})

    assert response.status_code == 200
    data = response.json()
    assert "quiz_session_id" in data
    assert data["tree_id"] == PRIVATE_TREE_ID
    assert data["total_questions"] > 0


@pytest.mark.asyncio
async def test_cache_intruder_denied_private_tree():
    """[Cache path] Intruder gets 403; no session or secrets are created."""
    _SAVED_TREES_LOCAL[PRIVATE_TREE_ID] = {
        **SAMPLE_TREE_GRAPH,
        "tree_id": PRIVATE_TREE_ID,
        "user_id": OWNER_USER_ID,
        "is_public": False,
    }
    app.dependency_overrides[get_current_user_id] = lambda: INTRUDER_USER_ID

    quiz_snapshot = dict(_LOCAL_QUIZ_STORE)
    secrets_snapshot = dict(_LOCAL_SECRETS_STORE)

    mock_db = _make_mock_db_unavailable()
    with patch("app.core.security.get_supabase_admin", return_value=mock_db), \
         patch("app.core.database.get_supabase_admin", return_value=mock_db), \
         patch("app.services.quiz_engine.get_supabase_admin", return_value=mock_db):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/api/v1/quiz/visual/start", json={"tree_id": PRIVATE_TREE_ID})

    assert response.status_code == 403
    assert "غير مصرح لك بالوصول" in response.json()["detail"]
    assert _LOCAL_QUIZ_STORE == quiz_snapshot
    assert _LOCAL_SECRETS_STORE == secrets_snapshot


@pytest.mark.asyncio
async def test_cache_guest_can_access_public_tree():
    """[Cache path] Any authenticated user can access a public tree."""
    _SAVED_TREES_LOCAL[PUBLIC_TREE_ID] = {
        **SAMPLE_TREE_GRAPH,
        "tree_id": PUBLIC_TREE_ID,
        "user_id": OWNER_USER_ID,
        "is_public": True,
    }
    app.dependency_overrides[get_current_user_id] = lambda: GUEST_USER_ID

    mock_db = _make_mock_db_unavailable()
    with patch("app.core.security.get_supabase_admin", return_value=mock_db), \
         patch("app.core.database.get_supabase_admin", return_value=mock_db), \
         patch("app.services.quiz_engine.get_supabase_admin", return_value=mock_db):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/api/v1/quiz/visual/start", json={"tree_id": PUBLIC_TREE_ID})

    assert response.status_code == 200
    data = response.json()
    assert "quiz_session_id" in data


@pytest.mark.asyncio
async def test_cache_non_existent_tree_returns_404():
    """[Cache path] Non-existent tree ID (not in DB, not in cache) returns 404."""
    app.dependency_overrides[get_current_user_id] = lambda: OWNER_USER_ID

    mock_db = _make_mock_db_unavailable()
    with patch("app.core.security.get_supabase_admin", return_value=mock_db), \
         patch("app.core.database.get_supabase_admin", return_value=mock_db), \
         patch("app.services.quiz_engine.get_supabase_admin", return_value=mock_db):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/api/v1/quiz/visual/start", json={"tree_id": NON_EXISTENT_TREE_ID})

    assert response.status_code == 404
    assert "غير موجودة" in response.json()["detail"]


@pytest.mark.asyncio
async def test_cache_missing_user_id_fails_closed():
    """[Cache path] Cache entry without user_id must fail closed (403), not grant access."""
    _SAVED_TREES_LOCAL[PRIVATE_TREE_ID] = {
        **SAMPLE_TREE_GRAPH,
        "tree_id": PRIVATE_TREE_ID,
        # Intentionally omit user_id to simulate a legacy/malformed cache entry
        "is_public": False,
    }
    app.dependency_overrides[get_current_user_id] = lambda: INTRUDER_USER_ID

    mock_db = _make_mock_db_unavailable()
    with patch("app.core.security.get_supabase_admin", return_value=mock_db), \
         patch("app.core.database.get_supabase_admin", return_value=mock_db), \
         patch("app.services.quiz_engine.get_supabase_admin", return_value=mock_db):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/api/v1/quiz/visual/start", json={"tree_id": PRIVATE_TREE_ID})

    assert response.status_code == 403
    assert "Ownership metadata missing" in response.json()["detail"]


# ===========================================================================
# GROUP B — DATABASE AUTHORITATIVE PATH (DB reachable)
# These tests verify the primary production path: DB query first,
# ownership from top-level row columns (not full_graph_json).
# ===========================================================================

@pytest.mark.asyncio
async def test_db_owner_can_access_own_private_tree():
    """[DB path] Owner accesses private tree — DB row consulted, 200 returned."""
    db_row = _make_db_row(DB_ONLY_PRIVATE_TREE_ID, OWNER_USER_ID, is_public=False)
    app.dependency_overrides[get_current_user_id] = lambda: OWNER_USER_ID

    mock_db = _make_mock_db_returning(db_row)
    with patch("app.core.security.get_supabase_admin", return_value=mock_db), \
         patch("app.core.database.get_supabase_admin", return_value=mock_db), \
         patch("app.services.quiz_engine.get_supabase_admin", return_value=mock_db):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/api/v1/quiz/visual/start", json={"tree_id": DB_ONLY_PRIVATE_TREE_ID})

    assert response.status_code == 200
    data = response.json()
    assert "quiz_session_id" in data
    assert data["tree_id"] == DB_ONLY_PRIVATE_TREE_ID
    assert data["total_questions"] > 0


@pytest.mark.asyncio
async def test_legacy_graph_id_is_replaced_by_persisted_tree_id():
    """Loading an older tree must return its knowledge_trees row ID for quiz requests."""
    db_row = _make_db_row(DB_ONLY_PRIVATE_TREE_ID, OWNER_USER_ID, is_public=False)
    db_row["full_graph_json"]["tree_id"] = "legacy-temporary-tree-id"
    app.dependency_overrides[get_current_user_id] = lambda: OWNER_USER_ID

    mock_db = _make_mock_db_returning(db_row)
    with patch("app.core.security.get_supabase_admin", return_value=mock_db), \
         patch("app.core.database.get_supabase_admin", return_value=mock_db), \
         patch("app.services.quiz_engine.get_supabase_admin", return_value=mock_db):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
            tree_response = await ac.get(f"/api/v1/trees/{DB_ONLY_PRIVATE_TREE_ID}")
            assert tree_response.status_code == 200
            assert tree_response.json()["tree_id"] == DB_ONLY_PRIVATE_TREE_ID

            quiz_response = await ac.post(
                "/api/v1/quiz/visual/start",
                json={"tree_id": tree_response.json()["tree_id"]},
            )

    assert quiz_response.status_code == 200
    assert quiz_response.json()["tree_id"] == DB_ONLY_PRIVATE_TREE_ID


@pytest.mark.asyncio
async def test_saved_tree_list_returns_persisted_tree_id():
    db_row = _make_db_row(DB_ONLY_PRIVATE_TREE_ID, OWNER_USER_ID, is_public=False)
    db_row["full_graph_json"]["tree_id"] = "legacy-temporary-tree-id"
    app.dependency_overrides[get_current_user_id] = lambda: OWNER_USER_ID

    mock_db = MagicMock()
    mock_res = MagicMock()
    mock_res.data = [db_row]
    mock_db.table.return_value.select.return_value.eq.return_value.order.return_value.limit.return_value.execute.return_value = mock_res

    with patch("app.api.v1.trees.get_supabase_admin", return_value=mock_db):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.get("/api/v1/trees/user/saved")

    assert response.status_code == 200
    assert response.json()[0]["tree_id"] == DB_ONLY_PRIVATE_TREE_ID


@pytest.mark.asyncio
async def test_db_intruder_denied_private_tree():
    """[DB path] Intruder gets 403 from DB row — ownership enforced from row columns."""
    db_row = _make_db_row(DB_ONLY_PRIVATE_TREE_ID, OWNER_USER_ID, is_public=False)
    app.dependency_overrides[get_current_user_id] = lambda: INTRUDER_USER_ID

    quiz_snapshot = dict(_LOCAL_QUIZ_STORE)
    secrets_snapshot = dict(_LOCAL_SECRETS_STORE)

    mock_db = _make_mock_db_returning(db_row)
    with patch("app.core.security.get_supabase_admin", return_value=mock_db), \
         patch("app.core.database.get_supabase_admin", return_value=mock_db), \
         patch("app.services.quiz_engine.get_supabase_admin", return_value=mock_db):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/api/v1/quiz/visual/start", json={"tree_id": DB_ONLY_PRIVATE_TREE_ID})

    assert response.status_code == 403
    assert "غير مصرح لك بالوصول" in response.json()["detail"]
    # Verify no session or answer-key data was created
    assert _LOCAL_QUIZ_STORE == quiz_snapshot
    assert _LOCAL_SECRETS_STORE == secrets_snapshot
    # Verify DB inserts for sessions/questions were never attempted
    mock_db.table("quiz_sessions").insert.assert_not_called()
    mock_db.table("quiz_session_questions").insert.assert_not_called()


@pytest.mark.asyncio
async def test_db_guest_can_access_public_tree():
    """[DB path] Any authenticated student can access a public tree."""
    db_row = _make_db_row(DB_ONLY_PUBLIC_TREE_ID, OWNER_USER_ID, is_public=True)
    app.dependency_overrides[get_current_user_id] = lambda: GUEST_USER_ID

    mock_db = _make_mock_db_returning(db_row)
    with patch("app.core.security.get_supabase_admin", return_value=mock_db), \
         patch("app.core.database.get_supabase_admin", return_value=mock_db), \
         patch("app.services.quiz_engine.get_supabase_admin", return_value=mock_db):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/api/v1/quiz/visual/start", json={"tree_id": DB_ONLY_PUBLIC_TREE_ID})

    assert response.status_code == 200
    data = response.json()
    assert "quiz_session_id" in data
    assert data["tree_id"] == DB_ONLY_PUBLIC_TREE_ID


@pytest.mark.asyncio
async def test_db_missing_user_id_fails_closed():
    """[DB path] DB row with user_id=None must fail closed (403) — never grant access."""
    db_row = _make_db_row(DB_MISSING_OWNER_TREE_ID, OWNER_USER_ID, is_public=False)
    db_row["user_id"] = None  # Simulate missing/null user_id in DB
    app.dependency_overrides[get_current_user_id] = lambda: INTRUDER_USER_ID

    mock_db = _make_mock_db_returning(db_row)
    with patch("app.core.security.get_supabase_admin", return_value=mock_db), \
         patch("app.core.database.get_supabase_admin", return_value=mock_db), \
         patch("app.services.quiz_engine.get_supabase_admin", return_value=mock_db):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/api/v1/quiz/visual/start", json={"tree_id": DB_MISSING_OWNER_TREE_ID})

    assert response.status_code == 403
    assert "Ownership metadata missing" in response.json()["detail"]


@pytest.mark.asyncio
async def test_db_empty_string_user_id_fails_closed():
    """[DB path] DB row with user_id='' (empty string) must fail closed (403)."""
    db_row = _make_db_row(DB_EMPTY_OWNER_TREE_ID, OWNER_USER_ID, is_public=False)
    db_row["user_id"] = "   "  # whitespace-only string — also treated as malformed
    app.dependency_overrides[get_current_user_id] = lambda: INTRUDER_USER_ID

    mock_db = _make_mock_db_returning(db_row)
    with patch("app.core.security.get_supabase_admin", return_value=mock_db), \
         patch("app.core.database.get_supabase_admin", return_value=mock_db), \
         patch("app.services.quiz_engine.get_supabase_admin", return_value=mock_db):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/api/v1/quiz/visual/start", json={"tree_id": DB_EMPTY_OWNER_TREE_ID})

    assert response.status_code == 403
    assert "Ownership metadata missing" in response.json()["detail"]


@pytest.mark.asyncio
async def test_db_denial_cannot_be_bypassed_by_local_cache():
    """
    [DB path — critical] DB returns a valid row denying the intruder.
    Even if the local cache contains the same tree_id with no user_id guard,
    the DB denial must stand. The local cache must NOT be consulted after a
    confirmed DB response.
    """
    db_row = _make_db_row(PRIVATE_TREE_ID, OWNER_USER_ID, is_public=False)
    app.dependency_overrides[get_current_user_id] = lambda: INTRUDER_USER_ID

    # Seed local cache with the same tree_id as if it were an unguarded entry
    # (simulates a legacy cache entry with no user_id that WOULD have passed the
    # old `if user_id and ...` guard silently).
    _SAVED_TREES_LOCAL[PRIVATE_TREE_ID] = {
        **SAMPLE_TREE_GRAPH,
        "tree_id": PRIVATE_TREE_ID,
        # No user_id — old code would have skipped the 403 check here
    }

    quiz_snapshot = dict(_LOCAL_QUIZ_STORE)
    secrets_snapshot = dict(_LOCAL_SECRETS_STORE)

    mock_db = _make_mock_db_returning(db_row)
    with patch("app.core.security.get_supabase_admin", return_value=mock_db), \
         patch("app.core.database.get_supabase_admin", return_value=mock_db), \
         patch("app.services.quiz_engine.get_supabase_admin", return_value=mock_db):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/api/v1/quiz/visual/start", json={"tree_id": PRIVATE_TREE_ID})

    # DB denial must stand — local cache must NOT have granted access
    assert response.status_code == 403
    assert "غير مصرح لك بالوصول" in response.json()["detail"]

    # Confirm no session, questions, or answer-key data was created or exposed
    assert _LOCAL_QUIZ_STORE == quiz_snapshot
    assert _LOCAL_SECRETS_STORE == secrets_snapshot
    mock_db.table("quiz_sessions").insert.assert_not_called()
    mock_db.table("quiz_session_questions").insert.assert_not_called()


@pytest.mark.asyncio
async def test_db_no_session_or_secrets_on_unauthorized_db_path(
):
    """
    [DB path] On 403 from DB, verify that no quiz session, answer keys, questions,
    or nodes are created or exposed for any unauthorized attempt.
    """
    private_db_row = _make_db_row(DB_ONLY_PRIVATE_TREE_ID, OWNER_USER_ID, is_public=False)
    app.dependency_overrides[get_current_user_id] = lambda: INTRUDER_USER_ID

    quiz_snapshot = dict(_LOCAL_QUIZ_STORE)
    secrets_snapshot = dict(_LOCAL_SECRETS_STORE)

    mock_db = _make_mock_db_returning(private_db_row)
    with patch("app.core.security.get_supabase_admin", return_value=mock_db), \
         patch("app.core.database.get_supabase_admin", return_value=mock_db), \
         patch("app.services.quiz_engine.get_supabase_admin", return_value=mock_db):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
            # Attempt 1: private tree — intruder
            res1 = await ac.post("/api/v1/quiz/visual/start", json={"tree_id": DB_ONLY_PRIVATE_TREE_ID})
            assert res1.status_code == 403
            assert "nodes" not in res1.json()
            assert "quiz_session_id" not in res1.json()
            assert "masked_nodes" not in res1.json()

    # In-memory stores strictly unchanged
    assert _LOCAL_QUIZ_STORE == quiz_snapshot
    assert _LOCAL_SECRETS_STORE == secrets_snapshot

    # DB inserts were never attempted
    mock_db.table("quiz_sessions").insert.assert_not_called()
    mock_db.table("quiz_session_questions").insert.assert_not_called()


@pytest.mark.asyncio
async def test_db_tree_not_found_returns_404():
    """[DB path] DB available but returns no row for tree_id → definitive 404."""
    app.dependency_overrides[get_current_user_id] = lambda: OWNER_USER_ID

    mock_db = _make_mock_db_returning_empty()
    with patch("app.core.security.get_supabase_admin", return_value=mock_db), \
         patch("app.core.database.get_supabase_admin", return_value=mock_db), \
         patch("app.services.quiz_engine.get_supabase_admin", return_value=mock_db):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/api/v1/quiz/visual/start", json={"tree_id": NON_EXISTENT_TREE_ID})

    assert response.status_code == 404
    assert "غير موجودة" in response.json()["detail"]


@pytest.mark.asyncio
async def test_db_tree_not_found_ignores_local_cache():
    """
    [DB path] DB is available and returns no row. Even if the local cache contains
    the tree_id, the definitive DB 404 must be returned — cache must not rescue a
    DB-confirmed absence.
    """
    # Seed local cache with the tree (simulates a stale cache entry)
    _SAVED_TREES_LOCAL[NON_EXISTENT_TREE_ID] = {
        **SAMPLE_TREE_GRAPH,
        "tree_id": NON_EXISTENT_TREE_ID,
        "user_id": OWNER_USER_ID,
        "is_public": False,
    }
    app.dependency_overrides[get_current_user_id] = lambda: OWNER_USER_ID

    mock_db = _make_mock_db_returning_empty()
    with patch("app.core.security.get_supabase_admin", return_value=mock_db), \
         patch("app.core.database.get_supabase_admin", return_value=mock_db), \
         patch("app.services.quiz_engine.get_supabase_admin", return_value=mock_db):
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/api/v1/quiz/visual/start", json={"tree_id": NON_EXISTENT_TREE_ID})

    # DB says tree doesn't exist — cache must not override this
    assert response.status_code == 404
    assert "غير موجودة" in response.json()["detail"]
