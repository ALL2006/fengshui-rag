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


# ==================== 用户相关 schemas ====================

class UserProfileResponse(BaseModel):
    """用户信息响应"""
    id: str
    username: str
    email: Optional[str] = None
    role: str
    is_active: bool
    created_at: datetime
    last_login: Optional[datetime] = None
    stats: Dict[str, int] = {}  # {questions: 0, charts: 0, favorites: 0}


class UserProfileUpdate(BaseModel):
    """用户信息更新"""
    email: Optional[str] = None


class ChartHistoryResponse(BaseModel):
    """排盘历史响应"""
    id: str
    chart_type: str
    name: Optional[str] = None
    chart_data: Dict[str, Any]
    created_at: datetime


class ChartHistoryListResponse(BaseModel):
    """排盘历史列表响应"""
    total: int
    page: int
    page_size: int
    items: List[ChartHistoryResponse]


class UserFavoriteResponse(BaseModel):
    """用户收藏响应"""
    id: str
    target_type: str
    target_id: str
    title: Optional[str] = None
    created_at: datetime


class UserFavoriteListResponse(BaseModel):
    """用户收藏列表响应"""
    total: int
    items: List[UserFavoriteResponse]


class UserFavoriteCreate(BaseModel):
    """创建收藏请求"""
    target_type: str  # knowledge/case/chart
    target_id: str
    title: Optional[str] = None


class UserSettingsResponse(BaseModel):
    """用户设置响应"""
    theme: str
    notifications_enabled: bool
    language: str
    updated_at: datetime


class UserSettingsUpdate(BaseModel):
    """用户设置更新"""
    theme: Optional[str] = None
    notifications_enabled: Optional[bool] = None
    language: Optional[str] = None


# ==================== 管理后台 schemas ====================

class AdminUserResponse(BaseModel):
    """管理员用户响应"""
    id: str
    username: str
    email: Optional[str] = None
    role: str
    is_active: bool
    created_at: datetime
    last_login: Optional[datetime] = None
    chart_count: int = 0
    favorite_count: int = 0


class AdminUserListResponse(BaseModel):
    """管理员用户列表响应"""
    total: int
    page: int
    page_size: int
    items: List[AdminUserResponse]


class AdminStatsResponse(BaseModel):
    """系统统计响应"""
    total_users: int
    active_users: int
    total_charts: int
    total_favorites: int
    users_today: int
    charts_today: int