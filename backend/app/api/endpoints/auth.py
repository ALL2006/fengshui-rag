"""
认证 API 端点
使用数据库存储用户
"""
from datetime import datetime
import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import AuthenticationError, RAGException
from app.core.security import PasswordManager, TokenManager
from app.core.logger import get_logger
from app.models.user import (
    LoginResponse,
    RefreshTokenRequest,
    TokenResponse,
    UserCreate,
    UserInDB,
    UserResponse,
    UserRole,
)
from app.repositories.user_repository import UserRepository

logger = get_logger(__name__)
router = APIRouter()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    用户注册

    创建新用户账户

    Args:
        user_data: 用户注册数据
        db: 数据库会话

    Returns:
        UserResponse: 创建的用户信息

    Raises:
        HTTPException: 用户名已被注册
    """
    repo = UserRepository(db)

    # 检查用户名是否已存在
    existing_user = await repo.get_by_username(user_data.username)
    if existing_user:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户名已被注册"
        )

    # 检查邮箱是否已存在（如果提供了邮箱）
    if user_data.email:
        existing_email = await repo.get_by_email(user_data.email)
        if existing_email:
            from fastapi import HTTPException
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="邮箱已被注册"
            )

    # 创建新用户
    new_user = UserInDB(
        id=str(uuid.uuid4()),
        username=user_data.username,
        email=user_data.email,
        hashed_password=PasswordManager.hash_password(user_data.password),
        role=UserRole.USER,
        is_active=True,
        created_at=datetime.utcnow()
    )

    # 保存到数据库
    created_user = await repo.create(new_user)

    logger.info(f"用户注册成功: {created_user.username}")

    return UserResponse(
        id=created_user.id,
        username=created_user.username,
        email=created_user.email,
        role=created_user.role,
        is_active=created_user.is_active,
        created_at=created_user.created_at
    )


@router.post("/login", response_model=LoginResponse)
async def login(
    credentials: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    用户登录

    验证凭据并返回 JWT Token

    Args:
        credentials: 登录凭据
        db: 数据库会话

    Returns:
        LoginResponse: 用户信息和 Token

    Raises:
        AuthenticationError: 认证失败
    """
    repo = UserRepository(db)

    # 获取用户
    user = await repo.get_by_username(credentials.username)

    if not user:
        raise AuthenticationError("用户名或密码错误")

    # 验证密码
    if not PasswordManager.verify_password(credentials.password, user.hashed_password):
        raise AuthenticationError("用户名或密码错误")

    # 检查用户状态
    if not user.is_active:
        raise AuthenticationError("账户已被禁用")

    # 生成 Token
    access_token = TokenManager.create_access_token(
        user_id=user.id,
        username=user.username
    )
    refresh_token = TokenManager.create_refresh_token(user_id=user.id)

    # 更新最后登录时间
    await repo.update_last_login(user.id)

    logger.info(f"用户登录成功: {user.username}")

    return LoginResponse(
        user=UserResponse(
            id=user.id,
            username=user.username,
            email=user.email,
            role=user.role,
            is_active=user.is_active,
            created_at=user.created_at
        ),
        token=TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=TokenManager.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    request: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    刷新访问令牌

    使用 refresh_token 获取新的 access_token

    Args:
        request: 刷新令牌请求
        db: 数据库会话

    Returns:
        TokenResponse: 新的 Token

    Raises:
        AuthenticationError: 刷新失败
    """
    try:
        # 验证刷新令牌
        payload = TokenManager.verify_refresh_token(request.refresh_token)
        user_id = payload.get("sub")

        if not user_id:
            raise AuthenticationError("无效的刷新令牌")

        # 获取用户
        repo = UserRepository(db)
        user = await repo.get_by_id(user_id)

        if not user or not user.is_active:
            raise AuthenticationError("用户无效或已被禁用")

        # 生成新的 Token
        access_token = TokenManager.create_access_token(
            user_id=user.id,
            username=user.username
        )
        new_refresh_token = TokenManager.create_refresh_token(user_id=user.id)

        logger.info(f"Token 刷新成功: {user.username}")

        return TokenResponse(
            access_token=access_token,
            refresh_token=new_refresh_token,
            token_type="bearer",
            expires_in=TokenManager.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )

    except Exception as e:
        if isinstance(e, RAGException):
            raise
        logger.warning(f"刷新令牌失败: {e}")
        raise AuthenticationError(f"刷新令牌失败: {str(e)}")


@router.post("/logout")
async def logout():
    """
    用户登出

    注：JWT 是无状态的，真正的登出需要客户端删除 Token
    或服务端维护 Token 黑名单（需要 Redis）

    Returns:
        dict: 登出成功消息
    """
    return {"message": "登出成功", "success": True}
