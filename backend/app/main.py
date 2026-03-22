"""
RAG 系统主入口
"""
import asyncio
from contextlib import asynccontextmanager
from typing import Dict, Any
from datetime import datetime
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.endpoints import chat, knowledge, auth, bazi, user, admin
from app.core.config import settings
from app.core.exceptions import RAGException
from app.core.logger import get_logger

logger = get_logger(__name__)

# 全局服务实例
_services: Dict[str, Any] = {}


async def check_redis() -> Dict[str, Any]:
    """检查 Redis 连接"""
    if not settings.REDIS_ENABLED:
        return {"status": "disabled", "message": "Redis 未启用"}

    try:
        import redis.asyncio as aioredis
        client = aioredis.from_url(settings.redis_url)
        await client.ping()
        await client.close()
        return {"status": "healthy", "message": "Redis 连接正常"}
    except Exception as e:
        return {"status": "unhealthy", "message": f"Redis 连接失败: {str(e)}"}


async def check_chroma() -> Dict[str, Any]:
    """检查 ChromaDB 连接"""
    try:
        from app.services.vector_store import get_vector_store
        vector_store = get_vector_store()
        await vector_store.initialize()
        count = vector_store.collection.count() if vector_store.collection else 0
        return {"status": "healthy", "message": f"ChromaDB 正常, 集合数: {count}"}
    except Exception as e:
        return {"status": "unhealthy", "message": f"ChromaDB 连接失败: {str(e)}"}


async def check_embedding_model() -> Dict[str, Any]:
    """检查嵌入模型"""
    try:
        from app.services.embedding import EmbeddingService
        service = EmbeddingService()

        # 检查 API Key 是否配置
        if service.is_loaded():
            return {"status": "healthy", "message": "嵌入模型已加载"}
        else:
            return {"status": "unhealthy", "message": "智谱 AI API Key 未配置"}
    except Exception as e:
        return {"status": "unhealthy", "message": f"嵌入模型检查失败: {str(e)}"}


async def check_llm_api() -> Dict[str, Any]:
    """检查 LLM API 可用性"""
    try:
        from openai import OpenAI
        client = OpenAI(
            api_key=settings.DEEPSEEK_API_KEY,
            base_url=settings.DEEPSEEK_API_BASE
        )
        # 不实际调用 API，只检查配置
        if settings.DEEPSEEK_API_KEY and settings.DEEPSEEK_API_KEY != "your-api-key":
            return {"status": "healthy", "message": "LLM API 已配置"}
        else:
            return {"status": "unhealthy", "message": "LLM API 密钥未配置"}
    except Exception as e:
        return {"status": "unhealthy", "message": f"LLM API 检查失败: {str(e)}"}


async def warmup_services():
    """预热服务（启动时加载模型等）"""
    print("正在预热服务...")

    # 预热嵌入服务（验证 API Key）
    try:
        from app.services.embedding import get_embedding_service
        service = get_embedding_service()
        if service.is_loaded():
            print("嵌入服务预热完成（智谱 AI）")
        else:
            print("嵌入服务未配置 API Key")
    except Exception as e:
        print(f"嵌入服务预热失败: {e}")

    print("服务预热完成")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时
    logger.info(f"启动 {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"Debug 模式: {settings.DEBUG}")

    # 初始化数据库
    from app.core.database import init_db, async_session
    from app.repositories.user_repository import UserRepository
    from app.models.user import UserInDB, UserRole
    from app.core.security import PasswordManager

    await init_db()
    logger.info("数据库初始化完成")

    # 创建默认用户（如果不存在）
    async with async_session() as db:
        repo = UserRepository(db)

        # 创建管理员账户
        if not await repo.get_by_username("admin"):
            admin_user = UserInDB(
                id=str(uuid.uuid4()),
                username="admin",
                email="admin@example.com",
                hashed_password=PasswordManager.hash_password("admin123"),
                role=UserRole.ADMIN,
                is_active=True,
                created_at=datetime.utcnow()
            )
            await repo.create(admin_user)
            logger.info("默认管理员账户创建成功: admin / admin123")

        # 创建普通用户账户
        if not await repo.get_by_username("user"):
            normal_user = UserInDB(
                id=str(uuid.uuid4()),
                username="user",
                email="user@example.com",
                hashed_password=PasswordManager.hash_password("user123"),
                role=UserRole.USER,
                is_active=True,
                created_at=datetime.utcnow()
            )
            await repo.create(normal_user)
            logger.info("默认用户账户创建成功: user / user123")

    logger.info("默认用户初始化完成")

    # 预热服务（可选，在后台执行）
    asyncio.create_task(warmup_services())

    yield

    # 关闭时
    logger.info("正在关闭服务...")

    # 关闭数据库连接
    from app.core.database import close_db
    await close_db()

    # 清理资源
    _services.clear()
    logger.info("服务已关闭")


# 创建 FastAPI 应用
app = FastAPI(
    title=settings.APP_NAME,
    description="Professional Feng Shui Q&A System powered by RAG",
    version=settings.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)


# ==================== 中间件配置 ====================

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
    allow_methods=settings.CORS_ALLOW_METHODS,
    allow_headers=settings.CORS_ALLOW_HEADERS,
)


# ==================== 异常处理 ====================

@app.exception_handler(RAGException)
async def rag_exception_handler(request: Request, exc: RAGException):
    """RAG 异常处理器"""
    return JSONResponse(
        status_code=exc.status_code,
        content=exc.to_dict()
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """通用异常处理器"""
    # 生产环境不暴露详细错误
    error_detail = str(exc) if settings.DEBUG else "服务器内部错误"

    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": {
                "code": "INTERNAL_ERROR",
                "message": error_detail
            }
        }
    )


# ==================== 路由配置 ====================

# 认证路由（无需认证）
app.include_router(auth.router, prefix="/api/auth", tags=["auth"])

# 聊天路由
app.include_router(chat.router, prefix="/api/chat", tags=["chat"])

# 知识库路由
app.include_router(knowledge.router, prefix="/api/knowledge", tags=["knowledge"])

# 八字排盘路由
app.include_router(bazi.router, prefix="/api/tools/bazi", tags=["tools-bazi"])

# 用户接口路由
app.include_router(user.router, prefix="/api/user", tags=["user"])

# 管理后台路由
app.include_router(admin.router, prefix="/api/admin", tags=["admin"])


# ==================== 健康检查 ====================

@app.get("/", tags=["root"])
async def root():
    """根路径"""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "health": "/health"
    }


@app.get("/health", tags=["health"])
async def health_check():
    """
    健康检查端点

    检查所有依赖服务的状态
    """
    checks = await asyncio.gather(
        check_redis(),
        check_chroma(),
        check_embedding_model(),
        check_llm_api(),
        return_exceptions=True
    )

    health_status = {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "checks": {
            "redis": checks[0] if not isinstance(checks[0], Exception) else {"status": "error"},
            "chroma": checks[1] if not isinstance(checks[1], Exception) else {"status": "error"},
            "embedding": checks[2] if not isinstance(checks[2], Exception) else {"status": "error"},
            "llm_api": checks[3] if not isinstance(checks[3], Exception) else {"status": "error"},
        }
    }

    # 如果任何检查失败，整体状态为 unhealthy
    for check in health_status["checks"].values():
        if isinstance(check, dict) and check.get("status") == "unhealthy":
            health_status["status"] = "degraded"
            break

    return health_status


@app.get("/health/live", tags=["health"])
async def liveness():
    """存活探针"""
    return {"status": "alive"}


@app.get("/health/ready", tags=["health"])
async def readiness():
    """就绪探针"""
    # 检查关键服务
    redis_status = await check_redis()
    chroma_status = await check_chroma()

    if redis_status["status"] == "unhealthy" or chroma_status["status"] == "unhealthy":
        return JSONResponse(
            status_code=503,
            content={"status": "not ready", "checks": {"redis": redis_status, "chroma": chroma_status}}
        )

    return {"status": "ready"}
