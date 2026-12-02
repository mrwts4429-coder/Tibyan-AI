from typing import List, Optional, Literal

from pydantic import BaseModel, Field

MadhhabType = Literal["hanbali", "shafii", "hanafi", "maliki", "general", "usul_fiqh"]
SourceStatusType = Literal["VERIFIED_CORPUS", "DEMO_DATA", "SOURCE_UNAVAILABLE"]


class CorpusSearchRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=300)
    madhhab: Optional[MadhhabType] = "hanbali"
    top_k: Optional[int] = 10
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
    source_status: SourceStatusType = "DEMO_DATA"  # ignored by the server: new chunks are always DEMO_DATA


class ChunkVerifyRequest(BaseModel):
    """Human review of a chunk against the printed book."""

    review_note: str = Field(
        ...,
        min_length=10,
        max_length=1000,
        description="Edition and page the text was compared against, e.g. 'Compared with the printed edition, vol 1 p 128: identical'",
    )


class ChunkUpdateRequest(BaseModel):
    """Partial edit. Any change to text or citation fields returns the chunk to DEMO_DATA."""

    chapter: Optional[str] = None
    section: Optional[str] = None
    volume: Optional[int] = None
    page_number: Optional[int] = None
    content: Optional[str] = Field(default=None, min_length=1)
