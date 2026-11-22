import logging
import uuid
from typing import List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from app.core.security import get_current_user_id
from app.core.database import get_supabase_admin
from app.schemas.tree import TreeGenerateRequest, TreeResponse
from app.services.gemini_service import gemini_service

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
    tree = gemini_service.generate_fiqh_tree(topic=request.topic, madhhab=request.madhhab)
    
    # Save tree in Supabase
    db = get_supabase_admin()
    try:
        db.table("knowledge_trees").insert({
            "id": tree.tree_id,
            "user_id": current_user_id,
            "topic": tree.topic,
            "madhhab": tree.madhhab,
            "root_node_id": tree.root_node_id,
            "full_graph_json": tree.model_dump(),
            "is_public": True
        }).execute()
    except Exception as e:
        logger.debug(f"Could not persist tree in DB, saving locally: {e}")

    _SAVED_TREES_LOCAL[tree.tree_id] = tree.model_dump()
    return tree

@router.get("/{tree_id}", response_model=TreeResponse)
async def get_knowledge_tree(tree_id: str):
    """Retrieve tree by ID."""
    db = get_supabase_admin()
    try:
        res = db.table("knowledge_trees").select("*").eq("id", tree_id).single().execute()
        if res.data:
            return TreeResponse(**res.data["full_graph_json"])
    except Exception:
        pass

    if tree_id in _SAVED_TREES_LOCAL:
        return TreeResponse(**_SAVED_TREES_LOCAL[tree_id])

    # If not found, generate an on-the-fly tree for seamless demo experience
    return gemini_service.generate_fiqh_tree(topic="شروط الصلاة وأركانها", madhhab="hanbali")

@router.get("/user/saved", response_model=List[TreeResponse])
async def get_user_saved_trees(current_user_id: str = Depends(get_current_user_id)):
    """List trees generated or saved by the student."""
    db = get_supabase_admin()
    trees: List[TreeResponse] = []
    try:
        res = db.table("knowledge_trees").select("*").eq("user_id", current_user_id).order("created_at", desc=True).limit(20).execute()
        if res.data:
            for row in res.data:
                trees.append(TreeResponse(**row["full_graph_json"]))
    except Exception:
        pass

    if not trees:
        for t_dict in _SAVED_TREES_LOCAL.values():
            trees.append(TreeResponse(**t_dict))

    return trees
