import logging
import uuid
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from app.core.security import get_current_user_id, verify_tree_access
from app.core.config import settings
from app.core.database import get_supabase_admin
from app.schemas.tree import TreeGenerateRequest, TreeResponse
from app.services.gemini_service import TreeGenerationError, gemini_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/trees", tags=["Knowledge Trees"])

# Local tree store for offline/in-memory fallback
_SAVED_TREES_LOCAL: Dict[str, Dict[str, Any]] = {}

@router.post("/generate", response_model=TreeResponse)
async def generate_knowledge_tree(
    request: TreeGenerateRequest,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Generates an authentic Arabic Islamic decision tree.
    Grounded strictly in verified RAG passages.
    """
    try:
        tree = gemini_service.generate_fiqh_tree(topic=request.topic, madhhab=request.madhhab)
    except TreeGenerationError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e),
        )
    
    is_public = bool(request.is_public)
    tree_dict = tree.model_dump()
    tree_dict["user_id"] = current_user_id
    tree_dict["is_public"] = is_public

    # Persist the tree. With a configured Supabase a failed write must be loud:
    # otherwise the student gets a tree that later 404s.
    db_configured = bool(settings.SUPABASE_URL and settings.SUPABASE_SERVICE_ROLE_KEY)
    try:
        db = get_supabase_admin()
        db.table("knowledge_trees").insert({
            "id": tree.tree_id,
            "user_id": current_user_id,
            "topic": tree.topic,
            "madhhab": tree.madhhab,
            "root_node_id": tree.root_node_id,
            "full_graph_json": tree_dict,
            "is_public": is_public
        }).execute()
    except Exception as e:
        if db_configured:
            logger.error(f"Failed to persist tree {tree.tree_id}: {e}")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="تعذر حفظ الشجرة في قاعدة البيانات، حاول مرة أخرى لاحقاً"
            )
        logger.debug(f"No database configured, keeping tree in memory only: {e}")

    _SAVED_TREES_LOCAL[tree.tree_id] = tree_dict
    return tree

@router.get("/user/saved", response_model=List[TreeResponse])
async def get_user_saved_trees(current_user_id: str = Depends(get_current_user_id)):
    """List ONLY the trees owned by the authenticated student."""
    db = get_supabase_admin()
    trees: List[TreeResponse] = []
    try:
        res = (
            db.table("knowledge_trees").select("*")
            .eq("user_id", current_user_id)
            .order("created_at", desc=True).limit(20).execute()
        )
        for row in (res.data or []) if isinstance(res.data, list) else []:
            if row.get("user_id") == current_user_id and isinstance(row.get("full_graph_json"), dict):
                trees.append(TreeResponse(**{
                    **row["full_graph_json"],
                    "tree_id": row["id"],
                }))
        return trees
    except Exception as e:
        logger.debug(f"Database unavailable for saved trees, using owner-filtered cache: {e}")

    # Offline fallback: only this user's own trees, never anyone else's.
    for tree_id, t_dict in _SAVED_TREES_LOCAL.items():
        if t_dict.get("user_id") == current_user_id:
            trees.append(TreeResponse(**{**t_dict, "tree_id": tree_id}))
    return trees

@router.get("/{tree_id}", response_model=TreeResponse)
async def get_knowledge_tree(
    tree_id: str,
    current_user_id: str = Depends(get_current_user_id)
):
    """Retrieve a tree. Owner can read private trees; authenticated students can read public ones."""
    tree_dict = await verify_tree_access(tree_id, current_user_id)
    try:
        return TreeResponse(**tree_dict)
    except Exception as e:
        logger.error(f"Stored tree {tree_id} is malformed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="بيانات الشجرة المخزنة غير صالحة"
        )
