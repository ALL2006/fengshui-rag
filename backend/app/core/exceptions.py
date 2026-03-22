"""
自定义异常类
"""
from typing import Any, Dict, Optional


class RAGException(Exception):
    """RAG 系统基础异常"""

    def __init__(
        self,
        message: str,
        code: str = "UNKNOWN_ERROR",
        status_code: int = 500,
        details: Optional[Dict[str, Any]] = None
    ):
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or {}
        super().__init__(self.message)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典，用于 API 响应"""
        return {
            "success": False,
            "error": {
                "code": self.code,
                "message": self.message,
                "details": self.details
            }
        }


# ==================== 认证相关异常 ====================

class AuthenticationError(RAGException):
    """认证失败"""

    def __init__(self, message: str = "认证失败", details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            code="AUTHENTICATION_ERROR",
            status_code=401,
            details=details
        )


class TokenExpiredError(RAGException):
    """Token 过期"""

    def __init__(self, message: str = "登录已过期，请重新登录"):
        super().__init__(
            message=message,
            code="TOKEN_EXPIRED",
            status_code=401
        )


class InvalidTokenError(RAGException):
    """无效 Token"""

    def __init__(self, message: str = "无效的认证令牌"):
        super().__init__(
            message=message,
            code="INVALID_TOKEN",
            status_code=401
        )


class PermissionDeniedError(RAGException):
    """权限不足"""

    def __init__(self, message: str = "权限不足"):
        super().__init__(
            message=message,
            code="PERMISSION_DENIED",
            status_code=403
        )


# ==================== 文件上传相关异常 ====================

class FileUploadError(RAGException):
    """文件上传错误"""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            code="FILE_UPLOAD_ERROR",
            status_code=400,
            details=details
        )


class FileTypeNotAllowedError(RAGException):
    """文件类型不允许"""

    def __init__(self, allowed_types: list):
        super().__init__(
            message=f"不支持的文件类型，仅支持: {', '.join(allowed_types)}",
            code="FILE_TYPE_NOT_ALLOWED",
            status_code=400,
            details={"allowed_types": allowed_types}
        )


class FileTooLargeError(RAGException):
    """文件过大"""

    def __init__(self, max_size_mb: int):
        super().__init__(
            message=f"文件大小超过限制（最大 {max_size_mb}MB）",
            code="FILE_TOO_LARGE",
            status_code=400,
            details={"max_size_mb": max_size_mb}
        )


# ==================== 请求相关异常 ====================

class RateLimitExceededError(RAGException):
    """请求频率超限"""

    def __init__(self, retry_after: int = 60):
        super().__init__(
            message="请求过于频繁，请稍后再试",
            code="RATE_LIMIT_EXCEEDED",
            status_code=429,
            details={"retry_after": retry_after}
        )
        self.retry_after = retry_after


class ValidationError(RAGException):
    """数据验证错误"""

    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(
            message=message,
            code="VALIDATION_ERROR",
            status_code=422,
            details=details
        )


# ==================== 服务相关异常 ====================

class ServiceUnavailableError(RAGException):
    """服务不可用"""

    def __init__(self, service_name: str, message: str = None):
        super().__init__(
            message=message or f"{service_name} 服务暂时不可用",
            code="SERVICE_UNAVAILABLE",
            status_code=503,
            details={"service": service_name}
        )


class LLMError(RAGException):
    """LLM 服务错误"""

    def __init__(self, message: str = "AI 服务暂时不可用"):
        super().__init__(
            message=message,
            code="LLM_ERROR",
            status_code=503
        )


class EmbeddingError(RAGException):
    """嵌入服务错误"""

    def __init__(self, message: str = "嵌入服务暂时不可用"):
        super().__init__(
            message=message,
            code="EMBEDDING_ERROR",
            status_code=503
        )


class VectorStoreError(RAGException):
    """向量存储错误"""

    def __init__(self, message: str = "向量数据库错误"):
        super().__init__(
            message=message,
            code="VECTOR_STORE_ERROR",
            status_code=500
        )
