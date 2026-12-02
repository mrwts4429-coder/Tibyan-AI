import json
from unittest.mock import MagicMock, patch

import pytest

from app.core.config import settings
from app.schemas.rag import CorpusChunkItem, CorpusSearchResponse
from app.schemas.tree import KnowledgeEdge, KnowledgeNode
from app.services.gemini_service import GeminiService, TreeGenerationError
from app.services.rag_service import RAGService


def _chunk(chunk_id: str, section: str, similarity: float) -> CorpusChunkItem:
    return CorpusChunkItem(
        id=chunk_id,
        document_id="document-1",
        document_title="الروض المربع بشرح زاد المستقنع",
        author="منصور بن يونس البهوتي",
        madhhab="hanbali",
        chapter=section,
        section=section,
        volume=1,
        page_number=117,
        content=section,
        similarity=similarity,
        source_status="VERIFIED_CORPUS",
    )


def test_compound_wudu_query_retrieves_both_sections():
    service = RAGService()
    obligations = [_chunk("obligation-1", "فروض الوضوء", 0.9)]
    nullifiers = [_chunk("nullifier-1", "نواقض الوضوء", 0.8)]
    search_results = {
        "فروض الوضوء": obligations,
        "نواقض الوضوء": nullifiers,
    }

    with patch.object(
        service,
        "_search_database",
        side_effect=lambda query, madhhab, top_k, threshold: search_results[query],
    ) as search:
        response = service.search_corpus(
            "فروض الوضوء ونواقضه",
            madhhab="hanbali",
            top_k=10,
            threshold=0.55,
        )

    assert [call.args[0] for call in search.call_args_list] == [
        "فروض الوضوء",
        "نواقض الوضوء",
    ]
    assert {chunk.id for chunk in response.results} == {"obligation-1", "nullifier-1"}
    assert response.has_verified_evidence is True


def test_tree_generation_requests_complete_rag_context_and_output_budget():
    topic = "فروض الوضوء ونواقضه"
    chunk = _chunk("chunk-1", "فروض الوضوء", 0.8)
    search_response = CorpusSearchResponse(
        query=topic,
        count=1,
        threshold_applied=0.55,
        results=[chunk],
        has_verified_evidence=True,
    )
    model_response = {
        "topic": topic,
        "root_node_id": "root",
        "nodes": [
            {"id": "root", "type": "topic_root", "label": topic, "parent_id": None},
            {
                "id": "pillar-1",
                "type": "pillar",
                "label": "غسل الوجه",
                "parent_id": "root",
                "source_status": "VERIFIED_CORPUS",
                "source_chunk_id": "chunk-1",
                "evidence": "اقتباس غير حرفي",
                "page_number": 999,
            },
        ],
        "edges": [{"id": "edge-1", "source": "root", "target": "pillar-1"}],
    }
    client = MagicMock()
    client.models.generate_content.return_value.text = json.dumps(model_response, ensure_ascii=False)
    service = GeminiService()
    service.client = client

    with patch(
        "app.services.gemini_service.rag_service.search_corpus",
        return_value=search_response,
    ) as search:
        tree = service.generate_fiqh_tree(topic, "hanbali")

    search.assert_called_once_with(
        query=topic,
        madhhab="hanbali",
        top_k=max(settings.RAG_TOP_K, 10),
        threshold=min(settings.RAG_SIMILARITY_THRESHOLD, 0.55),
    )
    generation_call = client.models.generate_content.call_args.kwargs
    assert generation_call["config"].max_output_tokens == 8192
    assert "ولا تكتف بأول عنصرين" in generation_call["config"].system_instruction
    assert chunk.content in generation_call["contents"]
    assert [node.label for node in tree.nodes] == [topic, "غسل الوجه"]
    assert tree.nodes[1].parent_id == "root"
    assert tree.nodes[1].source_chunk_id == chunk.id
    assert tree.nodes[1].page_number == chunk.page_number
    assert tree.nodes[1].book_name == chunk.document_title
    assert tree.nodes[1].evidence == chunk.content


def test_hierarchy_infers_parent_ids_from_edges():
    nodes = [
        KnowledgeNode(id="root", type="topic_root", label="الوضوء"),
        KnowledgeNode(id="category", type="condition", label="شروط الوضوء"),
        KnowledgeNode(id="item", type="condition", label="الإسلام"),
    ]
    edges = [
        KnowledgeEdge(id="edge-1", source="root", target="category"),
        KnowledgeEdge(id="edge-2", source="category", target="item"),
    ]

    normalized_nodes, _ = GeminiService._ensure_hierarchy(nodes, edges, "root")

    assert [node.parent_id for node in normalized_nodes] == [None, "root", "category"]


def test_verified_nodes_reject_unretrieved_chunk_ids():
    chunk = _chunk("verified-chunk", "شروط الوضوء", 0.8)
    node = KnowledgeNode(
        id="item",
        type="condition",
        label="الإسلام",
        source_status="VERIFIED_CORPUS",
        source_chunk_id="unknown-chunk",
    )

    with pytest.raises(ValueError, match="unretrieved source chunk"):
        GeminiService._attach_verified_sources([node], [chunk], "root")


def test_missing_gemini_does_not_return_ungrounded_tree_for_verified_context():
    topic = "فروض الوضوء"
    chunk = _chunk("chunk-1", topic, 0.8)
    search_response = CorpusSearchResponse(
        query=topic,
        count=1,
        threshold_applied=0.55,
        results=[chunk],
        has_verified_evidence=True,
    )
    service = GeminiService()
    service.client = None

    with patch(
        "app.services.gemini_service.rag_service.search_corpus",
        return_value=search_response,
    ):
        with pytest.raises(TreeGenerationError):
            service.generate_fiqh_tree(topic, "hanbali")
