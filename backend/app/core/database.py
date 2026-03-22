"""
数据库配置
使用 SQLAlchemy + SQLite 异步引擎
"""
import os
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings
from app.core.logger import get_logger

logger = get_logger(__name__)

# 数据库文件路径
DB_DIR = os.path.dirname(settings.VECTOR_DB_PATH)
DATABASE_PATH = os.path.join(DB_DIR, "users.db")
DATABASE_URL = f"sqlite+aiosqlite:///{DATABASE_PATH}"

# 创建异步引擎
engine = create_async_engine(
    DATABASE_URL,
    echo=settings.DATABASE_ECHO,
    future=True
)

# 创建异步会话工厂
async_session = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)


class Base(DeclarativeBase):
    """SQLAlchemy 基类"""
    pass


async def get_db() -> AsyncSession:
    """
    获取数据库会话（依赖注入）

    Yields:
        AsyncSession: 数据库会话
    """
    async with async_session() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db():
    """
    初始化数据库表

    创建所有未创建的表
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info(f"数据库初始化完成: {DATABASE_PATH}")


async def close_db():
    """
    关闭数据库连接

    在应用关闭时调用
    """
    await engine.dispose()
    logger.info("数据库连接已关闭")
