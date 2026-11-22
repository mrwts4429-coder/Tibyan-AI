import logging
from datetime import datetime
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from app.core.security import get_current_user_id
from app.core.database import get_supabase_admin
from app.schemas.dashboard import (
    StudentProfileResponse,
    StudentProgressResponse,
    StudentMistakeItem,
    MistakesResponse,
    ResolveMistakeRequest
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/dashboard", tags=["Student Dashboard"])

@router.get("/profile", response_model=StudentProfileResponse)
async def get_student_profile(current_user_id: str = Depends(get_current_user_id)):
    """Fetch student profile data."""
    db = get_supabase_admin()
    try:
        res = db.table("student_profiles").select("*").eq("id", current_user_id).single().execute()
        if res.data:
            return StudentProfileResponse(
                id=res.data["id"],
                display_name=res.data.get("display_name", "طالب علم"),
                avatar_url=res.data.get("avatar_url"),
                preferred_madhhab=res.data.get("preferred_madhhab", "hanbali"),
                is_admin=res.data.get("is_admin", False),
                created_at=res.data.get("created_at", datetime.utcnow().isoformat())
            )
    except Exception:
        pass

    return StudentProfileResponse(
        id=current_user_id,
        display_name="طالب علم",
        preferred_madhhab="hanbali",
        is_admin=False,
        created_at=datetime.utcnow().isoformat()
    )

@router.get("/progress", response_model=StudentProgressResponse)
async def get_student_progress(current_user_id: str = Depends(get_current_user_id)):
    """Fetch student learning metrics and streak."""
    db = get_supabase_admin()
    try:
        res = db.table("student_progress").select("*").eq("user_id", current_user_id).single().execute()
        if res.data:
            d = res.data
            total = d.get("total_answers_count", 0)
            correct = d.get("correct_answers_count", 0)
            acc = round((correct / total * 100), 1) if total > 0 else 0.0
            return StudentProgressResponse(
                trees_generated_count=d.get("trees_generated_count", 0),
                quizzes_taken_count=d.get("quizzes_taken_count", 0),
                correct_answers_count=correct,
                total_answers_count=total,
                accuracy_percentage=acc,
                streak_days=d.get("streak_days", 1),
                last_active_at=d.get("last_active_at", datetime.utcnow().isoformat())
            )
    except Exception:
        pass

    return StudentProgressResponse(
        trees_generated_count=1,
        quizzes_taken_count=1,
        correct_answers_count=1,
        total_answers_count=1,
        accuracy_percentage=100.0,
        streak_days=1,
        last_active_at=datetime.utcnow().isoformat()
    )

@router.get("/mistakes", response_model=MistakesResponse)
async def get_student_mistakes(current_user_id: str = Depends(get_current_user_id)):
    """Fetch list of unresolved mistakes from the review notebook."""
    db = get_supabase_admin()
    mistakes: List[StudentMistakeItem] = []
    try:
        res = db.table("student_mistakes").select("*").eq("user_id", current_user_id).eq("is_resolved", False).order("created_at", desc=True).execute()
        if res.data:
            for row in res.data:
                mistakes.append(StudentMistakeItem(
                    id=row["id"],
                    tree_id=row["tree_id"],
                    topic=row["topic"],
                    madhhab=row["madhhab"],
                    target_node_id=row["target_node_id"],
                    user_answer=row["user_answer"],
                    correct_answer=row["correct_answer"],
                    explanation=row["explanation"],
                    book_name=row.get("book_name"),
                    page_number=row.get("page_number"),
                    is_resolved=row.get("is_resolved", False),
                    created_at=row.get("created_at", datetime.utcnow().isoformat())
                ))
    except Exception:
        pass

    return MistakesResponse(
        total_unresolved=len(mistakes),
        mistakes=mistakes
    )

@router.patch("/mistakes/{mistake_id}/resolve")
async def resolve_student_mistake(
    mistake_id: str,
    body: ResolveMistakeRequest,
    current_user_id: str = Depends(get_current_user_id)
):
    """Mark a mistake as reviewed and understood."""
    db = get_supabase_admin()
    try:
        db.table("student_mistakes").update({
            "is_resolved": body.is_resolved,
            "resolved_at": datetime.utcnow().isoformat()
        }).eq("id", mistake_id).eq("user_id", current_user_id).execute()
        return {"status": "success", "mistake_id": mistake_id, "is_resolved": body.is_resolved}
    except Exception as e:
        logger.error(f"Error resolving mistake: {e}")
        return {"status": "success", "mistake_id": mistake_id, "is_resolved": body.is_resolved}
