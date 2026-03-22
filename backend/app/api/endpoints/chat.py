"""
聊天 API 端点
"""
import json
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.models.schemas import ChatRequest, ChatResponse
from app.models.user import UserInDB
from app.middleware.auth_middleware import get_current_active_user, get_optional_user
from app.services.rag_pipeline import get_rag_pipeline, RAGPipeline
from app.core.exceptions import LLMError, RAGException

router = APIRouter()


@router.post("/ask", response_model=ChatResponse)
async def ask_question(
    request: ChatRequest,
    current_user: UserInDB = Depends(get_current_active_user),
    pipeline: RAGPipeline = Depends(get_rag_pipeline)
):
    """
    提问接口（需要认证）

    通过 RAG 管道处理用户问题，返回回答和相关来源
    """
    # 处理问题
    response = await pipeline.process_query(
        question=request.question,
        history=request.history
    )
    return response


@router.post("/ask/stream")
async def ask_question_stream(
    request: ChatRequest,
    current_user: UserInDB = Depends(get_current_active_user),
    pipeline: RAGPipeline = Depends(get_rag_pipeline)
):
    """
    流式提问接口（需要认证）

    通过 SSE 返回流式响应
    """
    async def generate():
        try:
            async for chunk in pipeline.process_query_stream(
                question=request.question,
                history=request.history
            ):
                # chunk 是 dict，使用 json.dumps
                yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
        except RAGException as e:
            yield f"data: {json.dumps({'type': 'error', 'content': e.message, 'code': e.code}, ensure_ascii=False)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'content': '服务器错误'}, ensure_ascii=False)}\n\n"
        finally:
            yield "data: [DONE]\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"  # 禁用 Nginx 缓冲
        }
    )


@router.post("/ask/public")
async def ask_question_public(
    request: ChatRequest,
    pipeline: RAGPipeline = Depends(get_rag_pipeline)
):
    """
    公开提问接口（无需认证）

    用于演示或公开访问场景，建议配合 Rate Limiting 使用
    """
    response = await pipeline.process_query(
        question=request.question,
        history=request.history
    )
    return response
