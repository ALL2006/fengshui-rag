from pydantic import BaseModel
from typing import List, Optional, Dict, Any
from datetime import datetime

# Chat-related schemas
class ChatMessage(BaseModel):
    role: str  # 'user' or 'assistant'
    content: str
    timestamp: datetime

class ChatRequest(BaseModel):
    question: str
    history: Optional[List[Dict[str, str]]] = []

class SourceInfo(BaseModel):
    title: str
    file: str
    similarity: float

class ChatResponse(BaseModel):
    answer: str
    sources: List[SourceInfo]
    context_used: bool

# Knowledge base schemas
class DocumentUploadResponse(BaseModel):
    status: str
    message: str
    chunks_created: int
    file_path: str

class KnowledgeBaseStatus(BaseModel):
    status: str
    total_documents: int
    total_chunks: int
    last_updated: datetime

class RebuildResponse(BaseModel):
    status: str
    message: str
    documents_processed: int
    total_chunks: int

# Document processing schemas
class DocumentChunk(BaseModel):
    text: str
    source_file: str
    chunk_index: int
    metadata: Dict[str, Any]

class ProcessingResult(BaseModel):
    chunks: List[DocumentChunk]
    chunks_count: int

# ==================== 八字排盘 schemas ====================

class BaziChartRequest(BaseModel):
    """八字排盘请求"""
    name: Optional[str] = None
    gender: str  # male/female
    birth_type: str = 'solar'  # solar/lunar
    birth_year: int
    birth_month: int
    birth_day: int
    birth_hour: int  # 0-23
    birth_minute: int = 0

class PillarInfo(BaseModel):
    """柱信息"""
    stem: str
    branch: str
    nayin: str
    wuxing: Optional[str] = None
    ten_god: Optional[str] = None
    is_day_master: Optional[bool] = False

class ShenshaInfo(BaseModel):
    """神煞信息"""
    name: str
    position: str

class DayunInfo(BaseModel):
    """大运信息"""
    order: int
    stem: str
    branch: str
    age_range: str

class LiunianInfo(BaseModel):
    """流年信息"""
    stem: str
    branch: str

class BaziChartResponse(BaseModel):
    """八字排盘响应"""
    chart_id: str
    basic_info: Dict[str, Any]
    four_pillars: Dict[str, Any]
    five_elements: Dict[str, int]
    ten_gods: Dict[str, str]
    shensha: List[ShenshaInfo]
    dayun: List[DayunInfo]
    liunian: Dict[str, LiunianInfo]

class BaziAnalyzeRequest(BaseModel):
    """八字分析请求"""
    chart_id: Optional[str] = None
    birth_data: Optional[BaziChartRequest] = None
    analysis_type: str = 'full'  # full/basic/career/marriage

class BaziAnalyzeResponse(BaseModel):
    """八字分析响应"""
    chart_id: str
    analysis: Dict[str, Any]
    sources: List[Dict[str, str]]