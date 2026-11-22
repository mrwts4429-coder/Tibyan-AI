import logging
from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status
from app.core.security import get_current_user_id, verify_quiz_session_owner
from app.schemas.quiz import (
    QuizStartRequest,
    VisualQuizStartResponse,
    VerifyAnswerRequest,
    VerifyAnswerResponse,
    MiniQuizResponse,
    SubmitMiniQuizRequest,
    SubmitMiniQuizResponse
)
from app.services.quiz_engine import quiz_engine
from app.api.v1.trees import _SAVED_TREES_LOCAL
from app.services.gemini_service import gemini_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/quiz", tags=["Quiz System"])

@router.post("/visual/start", response_model=VisualQuizStartResponse)
async def start_visual_quiz(
    request: QuizStartRequest,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Starts a visual quiz session.
    Masks target nodes and securely locks answer keys in backend.
    """
    tree_dict = _SAVED_TREES_LOCAL.get(request.tree_id)
    if not tree_dict:
        # Generate default tree if not in memory
        default_tree = gemini_service.generate_fiqh_tree("شروط الصلاة وأركانها", "hanbali")
        tree_dict = default_tree.model_dump()

    return quiz_engine.create_visual_quiz(
        tree_id=request.tree_id,
        user_id=current_user_id,
        tree_data=tree_dict
    )

@router.post("/visual/verify", response_model=VerifyAnswerResponse)
async def verify_visual_answer(
    request: VerifyAnswerRequest,
    current_user_id: str = Depends(get_current_user_id)
):
    """
    Verifies student's node answer.
    Answer key is retrieved securely on backend using session_id and masked_node_id.
    """
    # Verify session ownership & status
    await verify_quiz_session_owner(request.quiz_session_id, current_user_id)

    return quiz_engine.verify_visual_answer(
        session_id=request.quiz_session_id,
        user_id=current_user_id,
        masked_node_id=request.masked_node_id,
        user_answer=request.user_answer
    )

@router.get("/mini/{tree_id}", response_model=MiniQuizResponse)
async def get_mini_quiz(
    tree_id: str,
    current_user_id: str = Depends(get_current_user_id)
):
    """Fetches multiple-choice questions without revealing the correct answers."""
    tree_dict = _SAVED_TREES_LOCAL.get(tree_id)
    if not tree_dict:
        default_tree = gemini_service.generate_fiqh_tree("شروط الصلاة وأركانها", "hanbali")
        tree_dict = default_tree.model_dump()

    return quiz_engine.create_mini_quiz(
        tree_id=tree_id,
        user_id=current_user_id,
        tree_data=tree_dict
    )

@router.post("/mini/submit", response_model=SubmitMiniQuizResponse)
async def submit_mini_quiz(
    request: SubmitMiniQuizRequest,
    current_user_id: str = Depends(get_current_user_id)
):
    """Grades multiple choice quiz answers server-side."""
    await verify_quiz_session_owner(request.quiz_session_id, current_user_id)

    return quiz_engine.submit_mini_quiz(
        session_id=request.quiz_session_id,
        user_id=current_user_id,
        answers=request.answers
    )
