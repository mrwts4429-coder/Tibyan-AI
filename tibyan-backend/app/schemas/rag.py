from typing import List, Optional, Literal
from pydantic import BaseModel, Field

MadhhabType = Literal["hanbali", "shafii", "hanafi", "maliki"]
SourceStatusType = Literal["VERIFIED_CORPUS", "DEMO_DATA", "SOURCE_UNAVAILABLE"]

class CorpusSearchRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=300)
    madhhab: Optional[MadhhabType] = "hanbali"
    top_k: Optional[int] = 5
    threshold: Optional[float] = None

class CorpusChunkItem(BaseModel):
    id: str
    document_id: str
    document_title: str
    author: str
    madhhab: MadhhabType
    chapter: str
    section: Optional[str] = None
    volume: int
    page_number: int
    content: str
    similarity: float
    source_status: SourceStatusType

class CorpusSearchResponse(BaseModel):
    query: str
    count: int
    threshold_applied: float
    results: List[CorpusChunkItem]
    has_verified_evidence: bool

class DocumentCreateRequest(BaseModel):
    title: str
    author: str
    madhhab: MadhhabType
    edition_details: str
    publication_year: Optional[int] = None
    source_status: SourceStatusType = "DEMO_DATA"

class ChunkCreateRequest(BaseModel):
    document_id: str
    madhhab: MadhhabType
    chapter: str
    section: Optional[str] = None
    volume: int = 1
    page_number: int
    content: str
    source_status: SourceStatusType = "DEMO_DATA"
