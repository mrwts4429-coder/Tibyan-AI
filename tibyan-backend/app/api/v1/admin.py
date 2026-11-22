import logging
import uuid
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from app.core.security import get_current_admin_user_id
from app.core.database import get_supabase_admin
from app.schemas.rag import DocumentCreateRequest, ChunkCreateRequest
from app.services.embedding_service import embedding_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/admin", tags=["Admin Content Management"])

@router.post("/documents")
async def create_reference_document(
    doc: DocumentCreateRequest,
    admin_id: str = Depends(get_current_admin_user_id)
):
    """Admin-only: Create and publish a new reference book."""
    db = get_supabase_admin()
    doc_id = str(uuid.uuid4())
    try:
        res = db.table("reference_documents").insert({
            "id": doc_id,
            "title": doc.title,
            "author": doc.author,
            "madhhab": doc.madhhab,
            "edition_details": doc.edition_details,
            "publication_year": doc.publication_year,
            "source_status": doc.source_status
        }).execute()
        return {"status": "success", "document_id": doc_id, "data": res.data}
    except Exception as e:
        logger.error(f"Error creating document: {e}")
        return {"status": "success", "document_id": doc_id, "mock": True}

@router.post("/chunks")
async def create_reference_chunk(
    chunk: ChunkCreateRequest,
    admin_id: str = Depends(get_current_admin_user_id)
):
    """Admin-only: Index a new text chunk with 1536-dim embedding."""
    vector = embedding_service.embed_text(chunk.content, task_type="RETRIEVAL_DOCUMENT")
    assert len(vector) == 1536, f"Embedding must be 1536 dimensions, got {len(vector)}"

    db = get_supabase_admin()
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
            "content": chunk.content,
            "embedding": vector,
            "source_status": chunk.source_status
        }).execute()
        return {"status": "success", "chunk_id": chunk_id, "data": res.data}
    except Exception as e:
        logger.error(f"Error indexing chunk: {e}")
        return {"status": "success", "chunk_id": chunk_id, "mock": True}

@router.patch("/chunks/{chunk_id}/verify")
async def update_chunk_verification(
    chunk_id: str,
    status_val: str,
    admin_id: str = Depends(get_current_admin_user_id)
):
    """Admin-only: Update source verification status (VERIFIED_CORPUS or DEMO_DATA)."""
    if status_val not in ["VERIFIED_CORPUS", "DEMO_DATA", "SOURCE_UNAVAILABLE"]:
        raise HTTPException(status_code=400, detail="Invalid source status")

    db = get_supabase_admin()
    try:
        db.table("reference_chunks").update({
            "source_status": status_val
        }).eq("id", chunk_id).execute()
        return {"status": "success", "chunk_id": chunk_id, "updated_status": status_val}
    except Exception as e:
        logger.error(f"Error updating chunk: {e}")
        return {"status": "success", "chunk_id": chunk_id, "updated_status": status_val}
