import asyncio
import logging
import uuid
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import settings
from app.core.database import get_supabase_admin
from app.core.security import get_current_admin_user_id
from app.schemas.rag import ChunkCreateRequest, DocumentCreateRequest
from app.services.embedding_service import embedding_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/admin", tags=["Admin Content Management"])

EMBEDDING_DIM = settings.EMBEDDING_DIMENSIONS
VerifyStatus = Literal["VERIFIED_CORPUS", "DEMO_DATA", "SOURCE_UNAVAILABLE"]


def _http_error(code: int, detail: str) -> HTTPException:
    return HTTPException(status_code=code, detail=detail)


@router.post("/documents", status_code=status.HTTP_201_CREATED)
async def create_reference_document(
    doc: DocumentCreateRequest,
    admin_id: str = Depends(get_current_admin_user_id),
):
    """Admin-only: create a reference book. Always starts as DEMO_DATA."""
    if not doc.title.strip() or not doc.author.strip():
        raise _http_error(400, "عنوان الكتاب واسم المؤلف مطلوبان")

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
        raise _http_error(500, "فشل حفظ الكتاب في قاعدة البيانات")

    logger.info(f"Admin {admin_id} created document {doc_id}")
    return {"status": "success", "document_id": doc_id, "data": res.data}


@router.post("/chunks", status_code=status.HTTP_201_CREATED)
async def create_reference_chunk(
    chunk: ChunkCreateRequest,
    admin_id: str = Depends(get_current_admin_user_id),
):
    """Admin-only: index a text chunk. Always starts as DEMO_DATA."""
    content = chunk.content.strip()
    if not content:
        raise _http_error(400, "نص المقطع فارغ")
    if chunk.page_number < 1:
        raise _http_error(400, "رقم الصفحة يجب أن يكون موجباً")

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
        raise _http_error(500, "تعذر التحقق من الكتاب المرجعي")

    if not doc_res.data:
        raise _http_error(404, "الكتاب المرجعي غير موجود")
    if doc_res.data[0]["madhhab"] != chunk.madhhab:
        raise _http_error(400, "مذهب المقطع لا يطابق مذهب الكتاب")

    # Real embeddings only (dev fallback vectors are meaningless).
    if not embedding_service.is_real and settings.ENVIRONMENT != "development":
        raise _http_error(503, "خدمة التضمين (Embedding) غير مُهيّأة")

    try:
        vector = await asyncio.to_thread(
            embedding_service.embed_text, content, "RETRIEVAL_DOCUMENT"
        )
    except Exception as e:
        logger.error(f"Admin {admin_id}: embedding failed: {e}")
        raise _http_error(502, "فشل توليد التضمين (Embedding)")

    if len(vector) != EMBEDDING_DIM:
        logger.error(f"Embedding length {len(vector)} != {EMBEDDING_DIM}")
        raise _http_error(500, "طول متجه التضمين لا يطابق المخطط")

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
        }).execute()
    except Exception as e:
        logger.error(f"Admin {admin_id}: failed to index chunk: {e}")
        raise _http_error(500, "فشل حفظ المقطع في قاعدة البيانات")

    logger.info(f"Admin {admin_id} indexed chunk {chunk_id} (doc {chunk.document_id})")
    return {"status": "success", "chunk_id": chunk_id, "data": res.data}


@router.patch("/chunks/{chunk_id}/verify")
async def update_chunk_verification(
    chunk_id: str,
    status_val: VerifyStatus,
    admin_id: str = Depends(get_current_admin_user_id),
):
    """Admin-only: change a chunk's verification status (audited in logs)."""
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
        raise _http_error(500, "تعذر قراءة المقطع")

    if not existing.data:
        raise _http_error(404, "المقطع غير موجود")

    if status_val == "VERIFIED_CORPUS" and not embedding_service.is_real \
            and settings.ENVIRONMENT != "development":
        raise _http_error(503, "لا يمكن التوثيق: خدمة التضمين غير مُهيّأة")

    old_status = existing.data[0]["source_status"]
    try:
        db.table("reference_chunks").update(
            {"source_status": status_val}
        ).eq("id", chunk_id).execute()
    except Exception as e:
        logger.error(f"Admin {admin_id}: failed to update chunk {chunk_id}: {e}")
        raise _http_error(500, "فشل تحديث حالة المقطع")

    logger.warning(
        f"AUDIT: admin={admin_id} chunk={chunk_id} status {old_status} -> {status_val}"
    )
    return {
        "status": "success",
        "chunk_id": chunk_id,
        "previous_status": old_status,
        "updated_status": status_val,
    } 
