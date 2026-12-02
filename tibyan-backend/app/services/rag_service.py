import logging
from typing import List, Optional

from fastapi import HTTPException, status

from app.core.config import settings
from app.core.database import get_supabase_admin
from app.services.embedding_service import embedding_service
from app.schemas.rag import CorpusChunkItem, CorpusSearchResponse

logger = logging.getLogger(__name__)

# Sample demonstration corpus for Hanbali school (Al-Rawd Al-Murbi - Unverified Demo Data)
# Kept strictly as DEMO_DATA until independent physical page auditing.
# Used in development ONLY.
HANBALI_CORE_CHUNKS = [
    {
        "id": "chunk_salat_shurut",
        "document_title": "الروض المربع بشرح زاد المستقنع",
        "author": "منصور بن يونس البهوتي",
        "madhhab": "hanbali",
        "chapter": "كتاب الصلاة - باب شروط الصلاة",
        "section": "شروط وجوبها وصحتها",
        "volume": 1,
        "page_number": 128,
        "content": "شروط الصلاة تسعة: الإسلام، والعقل، والتمييز، ورفع الحدث، وطهارة الخبث من البدن والثوب والبقعة، وستر العورة، ودخول الوقت، واستقبال القبلة، والنية. فلا تصح من كافر، ولا مجنون، ولا مميز دون سبع سنين.",
        "source_status": "DEMO_DATA"
    },
    {
        "id": "chunk_salat_arkan",
        "document_title": "الروض المربع بشرح زاد المستقنع",
        "author": "منصور بن يونس البهوتي",
        "madhhab": "hanbali",
        "chapter": "كتاب الصلاة - باب أركان الصلاة وواجباتها",
        "section": "أركان الصلاة",
        "volume": 1,
        "page_number": 135,
        "content": "أركان الصلاة أربعة عشر: القيام مع القدرة في الفرض، وتكبيرة الإحرام، وقراءة الفاتحة، والركوع، والرفع منه، والاعتدال قائماً، والسجود على الأعضاء السبعة، والرفع منه، والجلوس بين السجدتين، والطمأنينة في الكل، والتشهد الأخير، والجلوس له، والتسليمتان، والترتيب.",
        "source_status": "DEMO_DATA"
    },
    {
        "id": "chunk_salat_mubtilat",
        "document_title": "الروض المربع بشرح زاد المستقنع",
        "author": "منصور بن يونس البهوتي",
        "madhhab": "hanbali",
        "chapter": "كتاب الصلاة - باب مبطلات الصلاة",
        "section": "مبطلات الصلاة ومكروهاتها",
        "volume": 1,
        "page_number": 145,
        "content": "تبطل الصلاة بترك ركن أو شرط مما تقدم عمداً، أو بالحدث عمداً أو سهواً، وبالكلام عمداً لغير إصلاحها، والقهقهة، والحركة الكثيرة المتوالية لغير ضرورة، والأكل والشرب عمداً.",
        "source_status": "DEMO_DATA"
    },
    {
        "id": "chunk_wudu_arkan",
        "document_title": "الروض المربع بشرح زاد المستقنع",
        "author": "منصور بن يونس البهوتي",
        "madhhab": "hanbali",
        "chapter": "كتاب الطهارة - باب فروض الوضوء وصفته",
        "section": "فروض الوضوء الستة",
        "volume": 1,
        "page_number": 45,
        "content": "فروض الوضوء ستة: غسل الوجه ومنه الفم والأنف (المضمضة والاستنشاق)، وغسل اليدين مع المرفقين، ومسح الرأس كله ومنه الأذنان، وغسل الرجلين مع الكعبين، والترتيب، والموالاة. لقوله تعالى: يا أيها الذين آمنوا إذا قمتم إلى الصلاة فاغسلوا وجوهكم...",
        "source_status": "DEMO_DATA"
    },
    {
        "id": "chunk_wudu_nawaqid",
        "document_title": "الروض المربع بشرح زاد المستقنع",
        "author": "منصور بن يونس البهوتي",
        "madhhab": "hanbali",
        "chapter": "كتاب الطهارة - باب نواقض الوضوء",
        "section": "نواقض الوضوء الثمانية",
        "volume": 1,
        "page_number": 52,
        "content": "نواقض الوضوء ثمانية: الخارج من السبيلين مطلقاً، والخارج الفاحش النجس من غيرهما، وزوال العقل إلا يسير نوم من قائم وقاعد، ومس فرج الآدمي باليد قبلاً كان أو دبراً، ومس المرأة بشهوة، وغسل الميت، وأكل لحم الإبل، والردة عن الإسلام.",
        "source_status": "DEMO_DATA"
    }
]


class RAGService:
    def __init__(self):
        self.default_threshold = settings.RAG_SIMILARITY_THRESHOLD
        self.top_k = settings.RAG_TOP_K

    @staticmethod
    def _tree_search_queries(query: str) -> List[str]:
        if (
            "وضوء" in query
            and any(term in query for term in ("فروض", "فرائض", "واجبات"))
            and any(term in query for term in ("نواقض", "ناقض"))
        ):
            return ["فروض الوضوء", "نواقض الوضوء"]
        return [query]

    def search_corpus(
        self,
        query: str,
        madhhab: str = "hanbali",
        top_k: Optional[int] = None,
        threshold: Optional[float] = None
    ) -> CorpusSearchResponse:
        k = max(1, top_k or self.top_k)
        min_sim = threshold if threshold is not None else self.default_threshold
        is_dev = settings.ENVIRONMENT == "development"
        search_queries = self._tree_search_queries(query)
        results_by_query: List[List[CorpusChunkItem]] = []

        if query and query.strip():
            # 1. Semantic search in Supabase (VERIFIED_CORPUS only)
            try:
                results_by_query = [
                    self._search_database(search_query, madhhab, k, min_sim)
                    for search_query in search_queries
                ]
            except Exception as e:
                logger.error(f"RAG database search failed: {e}")
                if not is_dev:
                    raise HTTPException(
                        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                        detail="خدمة البحث في المصادر غير متاحة حالياً"
                    )

            # 2. Demo corpus: development only
            if not any(results_by_query) and is_dev:
                logger.warning("DEV ONLY: using the DEMO_DATA fallback corpus.")
                results_by_query = [
                    self._search_demo_corpus(search_query, madhhab, min_sim)
                    for search_query in search_queries
                ]

        if len(results_by_query) > 1:
            results: List[CorpusChunkItem] = []
            seen_ids = set()
            for rank in range(max((len(group) for group in results_by_query), default=0)):
                for group in results_by_query:
                    if rank < len(group) and group[rank].id not in seen_ids:
                        results.append(group[rank])
                        seen_ids.add(group[rank].id)
                        if len(results) == k:
                            break
                if len(results) == k:
                    break
        else:
            results = results_by_query[0] if results_by_query else []
            results.sort(key=lambda x: x.similarity, reverse=True)
            results = results[:k]

        has_verified = any(r.source_status == "VERIFIED_CORPUS" for r in results)

        return CorpusSearchResponse(
            query=query,
            count=len(results),
            threshold_applied=min_sim,
            results=results,
            has_verified_evidence=has_verified
        )

    def _search_database(self, query: str, madhhab: str, k: int, min_sim: float) -> List[CorpusChunkItem]:
        query_vector = embedding_service.embed_text(query, task_type="RETRIEVAL_QUERY")
        rpc_res = get_supabase_admin().rpc(
            "match_reference_chunks",
            {
                "query_embedding": query_vector,
                "match_threshold": min_sim,
                "match_count": k,
                "filter_madhhab": madhhab
            }
        ).execute()

        # No invented defaults: the book title, author and page come from the database.
        return [
            CorpusChunkItem(
                id=row["id"],
                document_id=row["document_id"],
                document_title=row["document_title"],
                author=row["author"],
                madhhab=row["madhhab"],
                chapter=row["chapter"],
                section=row.get("section"),
                volume=row["volume"],
                page_number=row["page_number"],
                content=row["content"],
                similarity=round(row["similarity"], 4),
                source_status=row["source_status"]
            )
            for row in (rpc_res.data or [])
        ]

    def _search_demo_corpus(self, query: str, madhhab: str, min_sim: float) -> List[CorpusChunkItem]:
        """Simple keyword overlap over the demo chunks (not real semantic search)."""
        results: List[CorpusChunkItem] = []
        query_words = set(query.split())

        for item in HANBALI_CORE_CHUNKS:
            if item["madhhab"] != madhhab:
                continue
            item_words = set(item["content"].split() + item["chapter"].split())
            overlap = len(item_words.intersection(query_words))
            score = min(0.95, 0.65 + (overlap * 0.08)) if overlap > 0 else 0.40

            if score >= min_sim:
                results.append(CorpusChunkItem(
                    document_id="doc_hanbali_1",
                    similarity=round(score, 4),
                    **item
                ))
        return results


rag_service = RAGService()
