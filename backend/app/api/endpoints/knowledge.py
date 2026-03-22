"""
知识库管理 API 端点

使用异步任务模式处理长时间操作，避免Nginx超时
"""
from fastapi import APIRouter, UploadFile, File, Depends, BackgroundTasks

from app.models.user import UserInDB
from app.middleware.auth_middleware import get_current_active_user, require_admin
from app.services.document_processor import get_document_processor, DocumentProcessor
from app.services.vector_store import get_vector_store, VectorStore
from app.services.task_manager import get_task_manager, TaskManager, TaskStatus
from app.core.exceptions import (
    FileUploadError,
    FileTypeNotAllowedError,
    FileTooLargeError,
    RAGException
)

router = APIRouter()


async def process_upload_task(
    task_id: str,
    file_content: bytes,
    filename: str,
    content_type: str,
    doc_processor: DocumentProcessor,
    vector_store: VectorStore,
    task_manager: TaskManager
):
    """后台处理文档上传任务"""
    try:
        await task_manager.update_task(task_id, progress=10, message="正在解析文档...")

        # 处理文档
        result = await doc_processor.process_upload_from_bytes(
            file_content, filename, content_type
        )

        await task_manager.update_task(task_id, progress=50, message="正在向量化...")

        # 添加到向量存储
        if result["chunks"]:
            await vector_store.add_documents(result["chunks"])

        await task_manager.update_task(
            task_id,
            status=TaskStatus.COMPLETED,
            progress=100,
            message="文档上传成功",
            result={
                "filename": result["filename"],
                "chunks_created": result["chunks_count"]
            }
        )

    except Exception as e:
        await task_manager.update_task(
            task_id,
            status=TaskStatus.FAILED,
            error=str(e),
            message=f"处理失败: {e}"
        )


async def rebuild_knowledge_task(
    task_id: str,
    doc_processor: DocumentProcessor,
    vector_store: VectorStore,
    task_manager: TaskManager
):
    """后台重建知识库任务"""
    try:
        await task_manager.update_task(task_id, progress=5, message="正在清空向量库...")

        # 清空向量存储
        await vector_store.clear()

        await task_manager.update_task(task_id, progress=10, message="正在扫描文档...")

        # 重新处理所有文档
        result = await doc_processor.process_all_documents()

        await task_manager.update_task(task_id, progress=50, message="正在向量化文档...")

        # 添加到向量存储
        if result["chunks"]:
            await vector_store.add_documents(result["chunks"])

        await task_manager.update_task(
            task_id,
            status=TaskStatus.COMPLETED,
            progress=100,
            message="知识库重建成功",
            result={
                "documents_processed": result["documents_count"],
                "total_chunks": result["chunks_count"]
            }
        )

    except Exception as e:
        await task_manager.update_task(
            task_id,
            status=TaskStatus.FAILED,
            error=str(e),
            message=f"重建失败: {e}"
        )


@router.post("/upload")
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: UserInDB = Depends(require_admin),
    doc_processor: DocumentProcessor = Depends(get_document_processor),
    vector_store: VectorStore = Depends(get_vector_store),
    task_manager: TaskManager = Depends(get_task_manager)
):
    """
    上传文档到知识库（异步模式）

    支持 .docx, .pdf, .txt, .md 格式，最大 10MB
    立即返回任务ID，可通过 /knowledge/task/{task_id} 查询进度
    """
    # 读取文件内容
    content = await file.read()

    # 创建任务
    task_id = await task_manager.create_task("upload")

    # 启动后台任务
    background_tasks.add_task(
        process_upload_task,
        task_id,
        content,
        file.filename,
        file.content_type,
        doc_processor,
        vector_store,
        task_manager
    )

    return {
        "status": "accepted",
        "message": "文档上传任务已创建",
        "task_id": task_id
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
    background_tasks: BackgroundTasks,
    current_user: UserInDB = Depends(require_admin),
    doc_processor: DocumentProcessor = Depends(get_document_processor),
    vector_store: VectorStore = Depends(get_vector_store),
    task_manager: TaskManager = Depends(get_task_manager)
):
    """
    重建知识库（异步模式）

    清空现有向量库并重新处理所有文档
    立即返回任务ID，可通过 /knowledge/task/{task_id} 查询进度
    """
    # 创建任务
    task_id = await task_manager.create_task("rebuild")

    # 启动后台任务
    background_tasks.add_task(
        rebuild_knowledge_task,
        task_id,
        doc_processor,
        vector_store,
        task_manager
    )

    return {
        "status": "accepted",
        "message": "知识库重建任务已创建",
        "task_id": task_id
    }


@router.get("/task/{task_id}")
async def get_task_status(
    task_id: str,
    current_user: UserInDB = Depends(get_current_active_user),
    task_manager: TaskManager = Depends(get_task_manager)
):
    """
    查询任务状态
    """
    task = await task_manager.get_task(task_id)
    if not task:
        return {
            "status": "error",
            "message": "任务不存在"
        }

    return {
        "status": "success",
        "data": {
            "task_id": task.task_id,
            "task_type": task.task_type,
            "status": task.status.value,
            "progress": task.progress,
            "message": task.message,
            "result": task.result,
            "error": task.error,
            "created_at": task.created_at.isoformat() if task.created_at else None,
            "started_at": task.started_at.isoformat() if task.started_at else None,
            "completed_at": task.completed_at.isoformat() if task.completed_at else None
        }
    }


@router.get("/tasks")
async def list_tasks(
    task_type: str = None,
    current_user: UserInDB = Depends(get_current_active_user),
    task_manager: TaskManager = Depends(get_task_manager)
):
    """
    列出所有任务
    """
    tasks = await task_manager.list_tasks(task_type)
    return {
        "status": "success",
        "data": [
            {
                "task_id": t.task_id,
                "task_type": t.task_type,
                "status": t.status.value,
                "progress": t.progress,
                "message": t.message,
                "created_at": t.created_at.isoformat() if t.created_at else None
            }
            for t in tasks
        ]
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
