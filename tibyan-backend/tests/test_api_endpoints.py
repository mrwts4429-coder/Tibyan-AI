import pytest
import httpx
from unittest.mock import MagicMock, patch
from app.main import app
from app.core.security import get_current_user_id

@pytest.fixture(autouse=True)
def setup_auth_and_mocks():
    """
    Isolates external database and auth calls during endpoint testing.
    Uses FastAPI dependency override and mock clients so no real network requests occur.
    """
    app.dependency_overrides[get_current_user_id] = lambda: "student-test-id"

    with patch("app.core.database.get_supabase_admin") as mock_admin, \
         patch("app.core.security.get_supabase_admin") as mock_sec_admin, \
         patch("app.api.v1.trees.get_supabase_admin") as mock_trees_admin, \
         patch("app.services.quiz_engine.get_supabase_admin") as mock_quiz_admin, \
         patch("app.services.rag_service.get_supabase_admin") as mock_rag_admin:

        mock_db = MagicMock()
        mock_db.table.return_value.insert.return_value.execute.return_value = MagicMock(data=[])
        mock_db.table.return_value.select.return_value.execute.return_value = MagicMock(data=[])
        mock_db.table.return_value.update.return_value.execute.return_value = MagicMock(data=[])
        mock_db.rpc.return_value.execute.return_value = MagicMock(data=None)

        mock_admin.return_value = mock_db
        mock_sec_admin.return_value = mock_db
        mock_trees_admin.return_value = mock_db
        mock_quiz_admin.return_value = mock_db
        mock_rag_admin.return_value = mock_db

        yield

    app.dependency_overrides.clear()

@pytest.mark.asyncio
async def test_root_endpoint():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "operational"

@pytest.mark.asyncio
async def test_health_endpoint():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["embedding_dimensions"] == 1536

@pytest.mark.asyncio
async def test_generate_tree_endpoint():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.post(
            "/api/v1/trees/generate",
            json={"topic": "شروط الصلاة وأركانها", "madhhab": "hanbali"}
        )
    assert response.status_code == 200
    data = response.json()
    assert data["topic"] == "شروط الصلاة وأركانها"
    assert data["madhhab"] == "hanbali"
    assert len(data["nodes"]) > 0
    assert len(data["edges"]) > 0

@pytest.mark.asyncio
async def test_quiz_start_endpoint_no_leaks():
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as ac:
        tree_res = await ac.post(
            "/api/v1/trees/generate",
            json={"topic": "فروض الوضوء", "madhhab": "hanbali"}
        )
        assert tree_res.status_code == 200
        tree_id = tree_res.json()["tree_id"]

        quiz_res = await ac.post(
            "/api/v1/quiz/visual/start",
            json={"tree_id": tree_id}
        )
    assert quiz_res.status_code == 200
    quiz_data = quiz_res.json()
    assert quiz_data["total_questions"] > 0

    # Ensure zero leaks of expected answers, references or evidence in masked nodes
    for node in quiz_data["nodes"]:
        if node.get("is_masked"):
            assert node.get("label") == "[مخفي للاختبار]"
            assert node.get("evidence") is None
            assert node.get("book_name") is None
            assert node.get("page_number") is None
