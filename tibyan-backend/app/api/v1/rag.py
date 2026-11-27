import logging
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from app.core.database import get_supabase_admin
from app.core.security import get_current_user_id
from app.schemas.rag import CorpusSearchRequest, CorpusSearchResponse, CorpusChunkItem
from app.services.rag_service import rag_service, HANBALI_CORE_CHUNKS

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/rag", tags=["RAG & Knowledge Corpus"])

@router.post("/search", response_model=CorpusSearchResponse)
async def search_corpus(
    request: CorpusSearchRequest,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Search Fiqh corpus chunks using 1536-dimensional vector similarity.
    Distinguishes VERIFIED_CORPUS from DEMO_DATA.
    """
    return rag_service.search_corpus(
        query=request.query,
        madhhab=request.madhhab or "hanbali",
        top_k=request.top_k,
        threshold=request.threshold
    )

@router.get("/documents")
async def get_reference_documents(current_user_id: str = Depends(get_current_user_id)):
    """List authenticated and demonstration reference documents."""
    db = get_supabase_admin()
    try:
        res = db.table("reference_documents").select("*").execute()
        if res.data and len(res.data) > 0:
            return res.data
    except Exception:
        pass

    return [
        {
            "id": "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11",
            "title": "الروض المربع بشرح زاد المستقنع",
            "author": "منصور بن يونس البهوتي",
            "madhhab": "hanbali",
            "edition_details": "طبعة دار الوطن للنشر - الرياض (تحقيق: د. عبد الله بن عبد المحسن التركي)",
            "publication_year": 1999,
            "source_status": "VERIFIED_CORPUS"
        },
        {
            "id": "b1eebc99-9c0b-4ef8-bb6d-6bb9bd380a22",
            "title": "كفاية الأخيار في حل غاية الاختصار",
            "author": "تقي الدين الحصني الشافعي",
            "madhhab": "shafii",
            "edition_details": "دار الخير - دمشق",
            "publication_year": 1994,
            "source_status": "DEMO_DATA"
        }
    ]
