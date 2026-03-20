"""
认证 API 端点
"""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.exceptions import AuthenticationError, RAGException
from app.core.security import PasswordManager, TokenManager
from app.middleware.auth_middleware import (
    get_user_db,
    get_user_by_username,
    init_default_users,
)
from app.models.user import (
    LoginResponse,
    RefreshTokenRequest,
    TokenResponse,
    UserCreate,
    UserInDB,
    UserResponse,
    UserRole,
)

router = APIRouter()


@router.on_event("startup")
async def startup():
    """初始化默认用户"""
    init_default_users()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(user_data: UserCreate):
    """
    用户注册

    创建新用户账户
    """
    user_db = get_user_db()

    # 检查用户名是否已存在
    if user_data.username in user_db:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户名已被注册"
        )

    # 创建新用户
    new_user = UserInDB(
        id=str(len(user_db) + 1),
        username=user_data.username,
        email=user_data.email,
        hashed_password=PasswordManager.hash_password(user_data.password),
        role=UserRole.USER,
        is_active=True
    )

    user_db[user_data.username] = new_user

    return UserResponse(
        id=new_user.id,
        username=new_user.username,
        email=new_user.email,
        role=new_user.role,
        is_active=new_user.is_active,
        created_at=new_user.created_at
    )


@router.post("/login", response_model=LoginResponse)
async def login(credentials: UserCreate):
    """
    用户登录

    验证凭据并返回 JWT Token
    """
    # 获取用户
    user = get_user_by_username(credentials.username)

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
    user.last_login = datetime.utcnow()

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
async def refresh_token(request: RefreshTokenRequest):
    """
    刷新访问令牌

    使用 refresh_token 获取新的 access_token
    """
    try:
        # 验证刷新令牌
        payload = TokenManager.verify_refresh_token(request.refresh_token)
        user_id = payload.get("sub")

        # 获取用户
        from app.middleware.auth_middleware import get_user_by_id
        user = get_user_by_id(user_id)

        if not user or not user.is_active:
            raise AuthenticationError("用户无效或已被禁用")

        # 生成新的 Token
        access_token = TokenManager.create_access_token(
            user_id=user.id,
            username=user.username
        )
        new_refresh_token = TokenManager.create_refresh_token(user_id=user.id)

        return TokenResponse(
            access_token=access_token,
            refresh_token=new_refresh_token,
            token_type="bearer",
            expires_in=TokenManager.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        )

    except Exception as e:
        if isinstance(e, RAGException):
            raise
        raise AuthenticationError(f"刷新令牌失败: {str(e)}")


@router.post("/logout")
async def logout():
    """
    用户登出

    注：JWT 是无状态的，真正的登出需要客户端删除 Token
    或服务端维护 Token 黑名单（需要 Redis）
    """
    return {"message": "登出成功", "success": True}
