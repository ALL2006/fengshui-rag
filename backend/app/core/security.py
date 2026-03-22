"""
JWT 认证安全工具
"""
from datetime import datetime, timedelta
from typing import Any, Dict, Optional

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings
from app.core.exceptions import InvalidTokenError, TokenExpiredError

# 密码哈希上下文
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class PasswordManager:
    """密码管理器"""

    @staticmethod
    def hash_password(password: str) -> str:
        """生成密码哈希"""
        return pwd_context.hash(password)

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """验证密码"""
        return pwd_context.verify(plain_password, hashed_password)


# 保留旧函数的兼容性别名
get_password_hash = PasswordManager.hash_password
verify_password = PasswordManager.verify_password


class TokenManager:
    """JWT Token 管理器"""

    ALGORITHM = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 24 小时
    REFRESH_TOKEN_EXPIRE_DAYS = 7  # 7 天

    @classmethod
    def create_access_token(
        cls,
        user_id: str,
        username: str,
        expires_delta: Optional[timedelta] = None,
        additional_claims: Optional[Dict[str, Any]] = None
    ) -> str:
        """创建访问令牌"""
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=cls.ACCESS_TOKEN_EXPIRE_MINUTES)

        to_encode = {
            "sub": user_id,
            "username": username,
            "type": "access",
            "exp": expire,
            "iat": datetime.utcnow()
        }

        if additional_claims:
            to_encode.update(additional_claims)

        encoded_jwt = jwt.encode(
            to_encode,
            settings.JWT_SECRET_KEY,
            algorithm=cls.ALGORITHM
        )
        return encoded_jwt

    @classmethod
    def create_refresh_token(
        cls,
        user_id: str,
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """创建刷新令牌"""
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(days=cls.REFRESH_TOKEN_EXPIRE_DAYS)

        to_encode = {
            "sub": user_id,
            "type": "refresh",
            "exp": expire,
            "iat": datetime.utcnow()
        }

        encoded_jwt = jwt.encode(
            to_encode,
            settings.JWT_SECRET_KEY,
            algorithm=cls.ALGORITHM
        )
        return encoded_jwt

    @classmethod
    def decode_token(cls, token: str) -> Dict[str, Any]:
        """解码并验证令牌"""
        try:
            payload = jwt.decode(
                token,
                settings.JWT_SECRET_KEY,
                algorithms=[cls.ALGORITHM]
            )
            return payload
        except jwt.ExpiredSignatureError:
            raise TokenExpiredError()
        except JWTError as e:
            raise InvalidTokenError(f"令牌解析失败: {str(e)}")

    @classmethod
    def verify_access_token(cls, token: str) -> Dict[str, Any]:
        """验证访问令牌"""
        payload = cls.decode_token(token)

        if payload.get("type") != "access":
            raise InvalidTokenError("不是有效的访问令牌")

        return payload

    @classmethod
    def verify_refresh_token(cls, token: str) -> Dict[str, Any]:
        """验证刷新令牌"""
        payload = cls.decode_token(token)

        if payload.get("type") != "refresh":
            raise InvalidTokenError("不是有效的刷新令牌")

        return payload

    @classmethod
    def get_token_expiry(cls, token: str) -> Optional[datetime]:
        """获取令牌过期时间"""
        try:
            payload = cls.decode_token(token)
            exp = payload.get("exp")
            if exp:
                return datetime.fromtimestamp(exp)
            return None
        except Exception:
            return None
