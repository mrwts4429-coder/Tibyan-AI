from typing import List, Optional, Dict, Any, Literal
from pydantic import BaseModel, Field
from app.schemas.tree import KnowledgeNode, KnowledgeEdge

QuizType = Literal["VISUAL_TREE", "MINI_MCQ"]

class QuizStartRequest(BaseModel):
    tree_id: str = Field(..., description="معرف الشجرة الفقهية")
    difficulty: Optional[str] = "standard"

class MaskedNodeMapping(BaseModel):
    node_id: str
    masked_node_id: str

class VisualQuizStartResponse(BaseModel):
    quiz_session_id: str
    tree_id: str
    quiz_type: QuizType = "VISUAL_TREE"
    total_questions: int
    masked_nodes: List[MaskedNodeMapping]
    nodes: List[KnowledgeNode]
    edges: List[KnowledgeEdge]

class VerifyAnswerRequest(BaseModel):
    quiz_session_id: str
    masked_node_id: str
    user_answer: str = Field(..., min_length=1, max_length=300)

class SourceAttribution(BaseModel):
    book_name: Optional[str] = None
    volume: Optional[int] = None
    page_number: Optional[int] = None
    evidence_text: Optional[str] = None

class VerifyAnswerResponse(BaseModel):
    is_correct: bool
    submitted_answer: str
    correct_answer: str
    explanation: str
    source_attribution: Optional[SourceAttribution] = None
    source_verified: bool = False
    mistake_logged: bool = False
    session_completed: bool = False
    current_score: int = 0
    total_questions: int = 0
    match_method: Optional[Literal["NORMALIZED", "SEMANTIC"]] = "NORMALIZED"

class MiniQuizOption(BaseModel):
    option_id: str
    text: str

class MiniQuizQuestion(BaseModel):
    question_id: str
    question_text: str
    options: List[MiniQuizOption]

class MiniQuizResponse(BaseModel):
    quiz_session_id: str
    tree_id: str
    content_status: Literal["DEMO_DATA", "VERIFIED_CORPUS"] = "DEMO_DATA"
    questions: List[MiniQuizQuestion]

class UserAnswerItem(BaseModel):
    question_id: str
    selected_option_id: str

class SubmitMiniQuizRequest(BaseModel):
    quiz_session_id: str
    answers: List[UserAnswerItem]

class QuestionResult(BaseModel):
    question_id: str
    is_correct: bool
    selected_option_id: str
    correct_option_id: str
    explanation: str
    explanation_source: Literal["STATIC", "AI"] = "STATIC"
    reference: Optional[SourceAttribution] = None
    source_verified: bool = False

class SubmitMiniQuizResponse(BaseModel):
    score: int
    total: int
    percentage: float
    results: List[QuestionResult]
