"""
JWT 认证中间件
使用数据库存储用户信息
"""
from typing import Optional

from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import AuthenticationError, PermissionDeniedError
from app.core.security import TokenManager
from app.core.logger import get_logger
from app.models.user import UserInDB, UserRole
from app.repositories.user_repository import UserRepository

logger = get_logger(__name__)

# HTTP Bearer 认证方案
security = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> UserInDB:
    """
    获取当前用户（依赖注入）

    从请求头中提取 Bearer Token，验证并返回用户信息

    Args:
        credentials: HTTP Bearer 凭据
        db: 数据库会话

    Returns:
        UserInDB: 当前用户

    Raises:
        AuthenticationError: 认证失败
    """
    if credentials is None:
        raise AuthenticationError("未提供认证令牌")

    token = credentials.credentials

    try:
        # 验证 Token
        payload = TokenManager.verify_access_token(token)

        # 获取用户ID
        user_id = payload.get("sub")
        if not user_id:
            raise AuthenticationError("无效的令牌载荷")

        # 从数据库获取用户
        repo = UserRepository(db)
        user = await repo.get_by_id(user_id)

        if not user:
            raise AuthenticationError("用户不存在")

        return user

    except Exception as e:
        if isinstance(e, (AuthenticationError, PermissionDeniedError)):
            raise
        logger.warning(f"认证失败: {e}")
        raise AuthenticationError(f"认证失败: {str(e)}")


async def get_current_active_user(
    current_user: UserInDB = Depends(get_current_user)
) -> UserInDB:
    """
    获取当前活跃用户

    确保用户已被激活

    Args:
        current_user: 当前用户

    Returns:
        UserInDB: 活跃用户

    Raises:
        AuthenticationError: 用户已被禁用
    """
    if not current_user.is_active:
        raise AuthenticationError("用户已被禁用")

    return current_user


async def require_admin(
    current_user: UserInDB = Depends(get_current_active_user)
) -> UserInDB:
    """
    要求管理员权限

    确保当前用户是管理员

    Args:
        current_user: 当前活跃用户

    Returns:
        UserInDB: 管理员用户

    Raises:
        PermissionDeniedError: 需要管理员权限
    """
    if current_user.role != UserRole.ADMIN:
        raise PermissionDeniedError("需要管理员权限")

    return current_user


async def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> Optional[UserInDB]:
    """
    可选的用户认证

    如果提供了 Token 则验证，否则返回 None

    Args:
        credentials: HTTP Bearer 凭据
        db: 数据库会话

    Returns:
        Optional[UserInDB]: 用户或 None
    """
    if credentials is None:
        return None

    try:
        return await get_current_user(credentials, db)
    except Exception:
        return None


# ==================== 辅助函数（用于非依赖注入场景）====================

async def get_user_by_username(db: AsyncSession, username: str) -> Optional[UserInDB]:
    """
    根据用户名获取用户

    Args:
        db: 数据库会话
        username: 用户名

    Returns:
        UserInDB 或 None
    """
    repo = UserRepository(db)
    return await repo.get_by_username(username)


async def get_user_by_id(db: AsyncSession, user_id: str) -> Optional[UserInDB]:
    """
    根据用户ID获取用户

    Args:
        db: 数据库会话
        user_id: 用户ID

    Returns:
        UserInDB 或 None
    """
    repo = UserRepository(db)
    return await repo.get_by_id(user_id)
