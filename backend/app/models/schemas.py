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