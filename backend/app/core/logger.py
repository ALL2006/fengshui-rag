"""
结构化日志系统
"""
import sys
import os
from datetime import datetime
from typing import Optional
from contextvars import ContextVar

from loguru import logger

from app.core.config import settings


# 请求 ID 上下文
request_id_ctx: ContextVar[str] = ContextVar("request_id", default="")


def get_request_id() -> str:
    """获取当前请求 ID"""
    return request_id_ctx.get()


def set_request_id(request_id: str) -> None:
    """设置当前请求 ID"""
    request_id_ctx.set(request_id)


def setup_logging():
    """
    配置日志系统
    """
    # 移除默认处理器
    logger.remove()

    # 确保日志目录存在
    log_dir = settings.LOG_DIR
    os.makedirs(log_dir, exist_ok=True)

    # 日志格式
    console_format = (
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{extra[request_id]}</cyan> | "
        "<level>{message}</level>"
    )

    file_format = (
        "{time:YYYY-MM-DD HH:mm:ss} | "
        "{level: <8} | "
        "{extra[request_id]} | "
        "{name}:{function}:{line} | "
        "{message}"
    )

    # 控制台输出
    logger.add(
        sys.stdout,
        format=console_format,
        level="DEBUG" if settings.DEBUG else "INFO",
        colorize=True,
        filter=lambda record: record["extra"].setdefault("request_id", "")
    )

    # 文件输出 - 所有日志
    logger.add(
        os.path.join(log_dir, "app_{time:YYYY-MM-DD}.log"),
        format=file_format,
        level="DEBUG",
        rotation="00:00",  # 每天轮转
        retention="30 days",  # 保留 30 天
        compression="zip",  # 压缩旧日志
        encoding="utf-8",
        filter=lambda record: record["extra"].setdefault("request_id", "")
    )

    # 文件输出 - 错误日志
    logger.add(
        os.path.join(log_dir, "error_{time:YYYY-MM-DD}.log"),
        format=file_format,
        level="ERROR",
        rotation="00:00",
        retention="90 days",  # 错误日志保留更久
        compression="zip",
        encoding="utf-8",
        filter=lambda record: record["extra"].setdefault("request_id", "")
    )

    # JSON 格式日志（用于 ELK 等日志系统）
    if not settings.DEBUG:
        logger.add(
            os.path.join(log_dir, "json_{time:YYYY-MM-DD}.log"),
            format="{message}",
            level="INFO",
            rotation="00:00",
            retention="30 days",
            compression="zip",
            serialize=True,  # 输出 JSON 格式
            filter=lambda record: record["extra"].setdefault("request_id", "")
        )

    logger.info("日志系统初始化完成")


class RequestLogger:
    """
    请求日志记录器
    """

    def __init__(self, request_id: str, method: str, path: str):
        self.request_id = request_id
        self.method = method
        self.path = path
        self.start_time = datetime.utcnow()

        # 设置请求 ID 到上下文
        set_request_id(request_id)

        # 绑定到 logger
        self.logger = logger.bind(request_id=request_id)

    def log_request(self, **kwargs):
        """记录请求开始"""
        self.logger.info(
            f"→ {self.method} {self.path} | "
            f"args={kwargs.get('args', {})}"
        )

    def log_response(self, status_code: int, **kwargs):
        """记录响应"""
        duration = (datetime.utcnow() - self.start_time).total_seconds() * 1000

        self.logger.info(
            f"← {self.method} {self.path} | "
            f"status={status_code} | "
            f"duration={duration:.2f}ms"
        )

    def log_error(self, error: Exception, **kwargs):
        """记录错误"""
        duration = (datetime.utcnow() - self.start_time).total_seconds() * 1000

        self.logger.error(
            f"✗ {self.method} {self.path} | "
            f"error={type(error).__name__}: {str(error)} | "
            f"duration={duration:.2f}ms"
        )

    def debug(self, message: str, **kwargs):
        """调试日志"""
        self.logger.debug(message, **kwargs)

    def info(self, message: str, **kwargs):
        """信息日志"""
        self.logger.info(message, **kwargs)

    def warning(self, message: str, **kwargs):
        """警告日志"""
        self.logger.warning(message, **kwargs)

    def error(self, message: str, **kwargs):
        """错误日志"""
        self.logger.error(message, **kwargs)


# 导出便捷函数
def get_logger(request_id: str = None) -> RequestLogger:
    """获取请求日志记录器"""
    if request_id is None:
        request_id = get_request_id() or "system"

    return RequestLogger(
        request_id=request_id,
        method="",
        path=""
    )
