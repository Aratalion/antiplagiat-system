from pydantic import BaseModel
from typing import List, Optional

class MatchResult(BaseModel):
    suspicious_text: str
    source_document_id: int
    source_filename: str
    source_text: str
    lexical_score: float
    shingle_score: float
    semantic_score: Optional[float] = None
    combined_score: float
    risk_level: str
    segment_index: int

class ReportResponse(BaseModel):
    report_id: int
    filename: str
    originality_percent: float
    suspicious_percent: float
    total_segments: int
    suspicious_segments: int
    matches: List[MatchResult]
    report_url: str
