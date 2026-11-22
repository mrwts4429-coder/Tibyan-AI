from typing import List, Optional
from pydantic import BaseModel

class StudentProfileResponse(BaseModel):
    id: str
    display_name: str
    avatar_url: Optional[str] = None
    preferred_madhhab: str = "hanbali"
    is_admin: bool = False
    created_at: str

class StudentProgressResponse(BaseModel):
    trees_generated_count: int = 0
    quizzes_taken_count: int = 0
    correct_answers_count: int = 0
    total_answers_count: int = 0
    accuracy_percentage: float = 0.0
    streak_days: int = 1
    last_active_at: str

class StudentMistakeItem(BaseModel):
    id: str
    tree_id: str
    topic: str
    madhhab: str
    target_node_id: str
    user_answer: str
    correct_answer: str
    explanation: str
    book_name: Optional[str] = None
    page_number: Optional[int] = None
    is_resolved: bool = False
    created_at: str

class MistakesResponse(BaseModel):
    total_unresolved: int
    mistakes: List[StudentMistakeItem]

class ResolveMistakeRequest(BaseModel):
    is_resolved: bool = True
