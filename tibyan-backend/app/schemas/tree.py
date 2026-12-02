from typing import List, Optional, Literal
from pydantic import BaseModel, Field

MadhhabType = Literal["hanbali", "shafii", "hanafi", "maliki", "general", "usul_fiqh"]
SourceStatusType = Literal["VERIFIED_CORPUS", "DEMO_DATA", "SOURCE_UNAVAILABLE"]
NodeType = Literal["topic_root", "condition", "pillar", "ruling", "prohibition", "exception", "masked_quiz_node"]

class NodePosition(BaseModel):
    x: float = 0.0
    y: float = 0.0

class KnowledgeNode(BaseModel):
    id: str
    type: NodeType = "ruling"
    label: str
    category: str = "مبحث فقهي"
    parent_id: Optional[str] = None
    source_status: SourceStatusType = "DEMO_DATA"
    source_chunk_id: Optional[str] = None
    evidence: Optional[str] = None
    book_name: Optional[str] = None
    volume: Optional[int] = None
    page_number: Optional[int] = None
    position: Optional[NodePosition] = None
    is_masked: Optional[bool] = False
    masked_node_id: Optional[str] = None
    prompt_question: Optional[str] = None

class KnowledgeEdge(BaseModel):
    id: str
    source: str
    target: str
    label: Optional[str] = None

class TreeGenerateRequest(BaseModel):
    topic: str = Field(..., min_length=2, max_length=200, description="المسألة الفقهية المراد تشجيرها")
    madhhab: MadhhabType = Field("hanbali", description="المذهب الفقهي المعتمد")
    detail_level: Optional[str] = Field("intermediate", description="مستوى التفصيل")
    is_public: Optional[bool] = Field(False, description="إتاحة الشجرة للعموم أو إبقاؤها خاصة بالطالب")

class TreeResponse(BaseModel):
    tree_id: str
    topic: str
    madhhab: MadhhabType
    disclaimer: str = "تنبيه شرعي وتعليمي: منصة تبيان وسيلة تعليمية لمدارسة الفقه وأصوله بصرياً، ولا تمثل فتاوى شرعية معتمدة."
    root_node_id: str
    nodes: List[KnowledgeNode]
    edges: List[KnowledgeEdge]
    created_at: Optional[str] = None
