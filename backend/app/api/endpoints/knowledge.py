"""
知识库管理 API 端点
"""
from fastapi import APIRouter, UploadFile, File, Depends

from app.models.user import UserInDB
from app.middleware.auth_middleware import get_current_active_user, require_admin
from app.services.document_processor import get_document_processor, DocumentProcessor
from app.services.vector_store import get_vector_store, VectorStore
from app.core.exceptions import (
    FileUploadError,
    FileTypeNotAllowedError,
    FileTooLargeError,
    RAGException
)

router = APIRouter()


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    current_user: UserInDB = Depends(require_admin),
    doc_processor: DocumentProcessor = Depends(get_document_processor),
    vector_store: VectorStore = Depends(get_vector_store)
):
    """
    上传文档到知识库（需要管理员权限）

    支持 .docx, .pdf, .txt, .md 格式，最大 10MB
    """
    # 文件处理
    result = await doc_processor.process_upload(file)

    # 添加到向量存储
    if result["chunks"]:
        await vector_store.add_documents(result["chunks"])

    return {
        "status": "success",
        "message": "文档上传并处理成功",
        "filename": result["filename"],
        "chunks_created": result["chunks_count"]
    }


@router.get("/status")
async def get_knowledge_base_status(
    current_user: UserInDB = Depends(get_current_active_user),
    vector_store: VectorStore = Depends(get_vector_store)
):
    """
    获取知识库状态（需要认证）
    """
    stats = await vector_store.get_stats()
    return {
        "status": "success",
        "data": {
            "total_documents": stats["document_count"],
            "total_chunks": stats["chunk_count"],
            "last_updated": stats["last_updated"]
        }
    }


@router.post("/rebuild")
async def rebuild_knowledge_base(
    current_user: UserInDB = Depends(require_admin),
    doc_processor: DocumentProcessor = Depends(get_document_processor),
    vector_store: VectorStore = Depends(get_vector_store)
):
    """
    重建知识库（需要管理员权限）

    清空现有向量库并重新处理所有文档
    """
    # 清空向量存储
    await vector_store.clear()

    # 重新处理所有文档
    result = await doc_processor.process_all_documents()

    # 添加到向量存储
    if result["chunks"]:
        await vector_store.add_documents(result["chunks"])

    return {
        "status": "success",
        "message": "知识库重建成功",
        "data": {
            "documents_processed": result["documents_count"],
            "total_chunks": result["chunks_count"]
        }
    }


@router.delete("/clear")
async def clear_knowledge_base(
    current_user: UserInDB = Depends(require_admin),
    vector_store: VectorStore = Depends(get_vector_store)
):
    """
    清空知识库（需要管理员权限）
    """
    await vector_store.clear()
    return {
        "status": "success",
        "message": "知识库已清空"
    }
