"""
JWT 认证中间件
"""
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.core.exceptions import AuthenticationError, PermissionDeniedError
from app.core.security import TokenManager
from app.models.user import UserInDB, UserRole

# HTTP Bearer 认证方案
security = HTTPBearer(auto_error=False)

# 模拟用户数据库（生产环境应使用真实数据库）
# TODO: 替换为真实的数据库存储
_fake_users_db: dict = {}


def get_user_db() -> dict:
    """获取用户数据库"""
    return _fake_users_db


def init_default_users():
    """初始化默认用户"""
    from app.core.security import PasswordManager

    if "admin" not in _fake_users_db:
        _fake_users_db["admin"] = UserInDB(
            id="1",
            username="admin",
            email="admin@example.com",
            hashed_password=PasswordManager.hash_password("admin123"),
            role=UserRole.ADMIN,
            is_active=True
        )

    if "user" not in _fake_users_db:
        _fake_users_db["user"] = UserInDB(
            id="2",
            username="user",
            email="user@example.com",
            hashed_password=PasswordManager.hash_password("user123"),
            role=UserRole.USER,
            is_active=True
        )


def get_user_by_username(username: str) -> Optional[UserInDB]:
    """根据用户名获取用户"""
    return _fake_users_db.get(username)


def get_user_by_id(user_id: str) -> Optional[UserInDB]:
    """根据用户ID获取用户"""
    for user in _fake_users_db.values():
        if user.id == user_id:
            return user
    return None


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> UserInDB:
    """
    获取当前用户（依赖注入）

    从请求头中提取 Bearer Token，验证并返回用户信息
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

        # 获取用户
        user = get_user_by_id(user_id)
        if not user:
            raise AuthenticationError("用户不存在")

        return user

    except Exception as e:
        if isinstance(e, (AuthenticationError, PermissionDeniedError)):
            raise
        raise AuthenticationError(f"认证失败: {str(e)}")


async def get_current_active_user(
    current_user: UserInDB = Depends(get_current_user)
) -> UserInDB:
    """
    获取当前活跃用户

    确保用户已被激活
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
    """
    if current_user.role != UserRole.ADMIN:
        raise PermissionDeniedError("需要管理员权限")

    return current_user


async def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> Optional[UserInDB]:
    """
    可选的用户认证

    如果提供了 Token 则验证，否则返回 None
    """
    if credentials is None:
        return None

    try:
        return await get_current_user(credentials)
    except Exception:
        return None
