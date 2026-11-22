from app.services.embedding_service import embedding_service
from app.services.rag_service import rag_service

def test_embedding_vector_dimension():
    vec = embedding_service.embed_text("شروط الصلاة وأركانها وفق مذهب الإمام أحمد بن حنبل")
    assert isinstance(vec, list)
    assert len(vec) == 1536, f"Expected 1536 dimensions, got {len(vec)}"

def test_rag_search_threshold():
    res = rag_service.search_corpus("شروط الصلاة", madhhab="hanbali", threshold=0.70)
    assert res.count > 0
    assert res.threshold_applied == 0.70
    for chunk in res.results:
        assert chunk.similarity >= 0.70

def test_source_status_integrity():
    # Unverified seed chunks must remain DEMO_DATA until audited against physical edition
    res = rag_service.search_corpus("شروط الصلاة", madhhab="hanbali")
    demo_chunks = [c for c in res.results if c.source_status == "DEMO_DATA"]
    assert len(demo_chunks) > 0
    for d in demo_chunks:
        assert d.page_number > 0
        assert "الروض المربع" in d.document_title
