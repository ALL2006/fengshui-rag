"""
请求限流中间件
"""
import time
from typing import Callable, Optional
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import settings
from app.core.exceptions import RateLimitExceededError


class InMemoryRateLimiter:
    """
    内存限流器（单机版）

    生产环境建议使用 Redis 实现
    """

    def __init__(self):
        # 存储格式: {ip: [(timestamp, path), ...]}
        self._requests: dict = {}
        self._cleanup_interval = 60  # 清理间隔（秒）
        self._last_cleanup = time.time()

    def _cleanup_old_requests(self, current_time: float) -> None:
        """清理过期的请求记录"""
        if current_time - self._last_cleanup < self._cleanup_interval:
            return

        cutoff_time = current_time - 60  # 只保留最近 60 秒的记录

        for ip in list(self._requests.keys()):
            self._requests[ip] = [
                (ts, path) for ts, path in self._requests[ip]
                if ts > cutoff_time
            ]

            # 如果该 IP 没有记录了，删除
            if not self._requests[ip]:
                del self._requests[ip]

        self._last_cleanup = current_time

    def is_allowed(self, ip: str, path: str, max_requests: int, window_seconds: int = 60) -> tuple:
        """
        检查请求是否被允许

        Returns:
            (is_allowed, remaining_requests, retry_after)
        """
        current_time = time.time()

        # 清理过期记录
        self._cleanup_old_requests(current_time)

        # 获取该 IP 的请求记录
        if ip not in self._requests:
            self._requests[ip] = []

        # 过滤掉窗口外的请求
        cutoff_time = current_time - window_seconds
        recent_requests = [
            (ts, p) for ts, p in self._requests[ip]
            if ts > cutoff_time
        ]

        # 检查是否超限
        if len(recent_requests) >= max_requests:
            # 计算需要等待的时间
            oldest_request = min(ts for ts, _ in recent_requests)
            retry_after = int(oldest_request + window_seconds - current_time) + 1
            return False, 0, max(1, retry_after)

        # 记录本次请求
        recent_requests.append((current_time, path))
        self._requests[ip] = recent_requests

        remaining = max_requests - len(recent_requests)
        return True, remaining, 0


class RedisRateLimiter:
    """
    Redis 限流器（分布式版）

    使用滑动窗口算法
    """

    def __init__(self, redis_client):
        self.redis = redis_client

    async def is_allowed(self, ip: str, path: str, max_requests: int, window_seconds: int = 60) -> tuple:
        """
        检查请求是否被允许

        Returns:
            (is_allowed, remaining_requests, retry_after)
        """
        import time

        key = f"rate_limit:{ip}:{path}"
        current_time = time.time()
        window_start = current_time - window_seconds

        try:
            # 使用 Redis 事务
            async with self.redis.pipeline() as pipe:
                # 移除窗口外的记录
                await pipe.zremrangebyscore(key, 0, window_start)

                # 获取当前窗口内的请求数
                await pipe.zcard(key)

                # 添加当前请求
                await pipe.zadd(key, {str(current_time): current_time})

                # 设置过期时间
                await pipe.expire(key, window_seconds)

                results = await pipe.execute()

            request_count = results[1]

            if request_count >= max_requests:
                # 计算重试时间
                oldest = await self.redis.zrange(key, 0, 0, withscores=True)
                if oldest:
                    oldest_time = float(oldest[0][1])
                    retry_after = int(oldest_time + window_seconds - current_time) + 1
                    return False, 0, max(1, retry_after)

                return False, 0, 1

            remaining = max(0, max_requests - request_count - 1)
            return True, remaining, 0

        except Exception as e:
            # Redis 出错时，允许请求通过（降级策略）
            print(f"Redis rate limiter error: {e}")
            return True, max_requests, 0


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Rate Limit 中间件
    """

    def __init__(self, app, rate_limiter=None):
        super().__init__(app)

        if rate_limiter:
            self.rate_limiter = rate_limiter
        elif settings.REDIS_ENABLED:
            # 尝试使用 Redis
            try:
                import redis.asyncio as aioredis
                redis_client = aioredis.from_url(settings.redis_url)
                self.rate_limiter = RedisRateLimiter(redis_client)
            except Exception as e:
                print(f"Redis 连接失败，使用内存限流器: {e}")
                self.rate_limiter = InMemoryRateLimiter()
        else:
            self.rate_limiter = InMemoryRateLimiter()

        # 不需要限流的路径
        self.exempt_paths = {
            "/health",
            "/health/live",
            "/health/ready",
            "/docs",
            "/redoc",
            "/openapi.json",
            "/",
        }

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """处理请求"""

        # 检查是否跳过限流
        if request.url.path in self.exempt_paths:
            return await call_next(request)

        # 静态文件跳过
        if request.url.path.startswith("/static"):
            return await call_next(request)

        # 获取客户端 IP
        client_ip = self._get_client_ip(request)

        # 检查限流
        if settings.RATE_LIMIT_ENABLED:
            is_allowed, remaining, retry_after = await self._check_rate_limit(
                client_ip,
                request.url.path
            )

            if not is_allowed:
                raise RateLimitExceededError(retry_after=retry_after)

        # 继续处理请求
        response = await call_next(request)

        # 添加限流头
        if settings.RATE_LIMIT_ENABLED:
            response.headers["X-RateLimit-Limit"] = str(settings.RATE_LIMIT_PER_MINUTE)
            response.headers["X-RateLimit-Remaining"] = str(remaining)

        return response

    def _get_client_ip(self, request: Request) -> str:
        """获取客户端真实 IP"""
        # 检查代理头
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()

        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip

        # 直接连接
        if request.client:
            return request.client.host

        return "unknown"

    async def _check_rate_limit(self, ip: str, path: str) -> tuple:
        """检查限流"""
        if hasattr(self.rate_limiter, 'is_allowed'):
            # 异步调用
            import asyncio
            result = self.rate_limiter.is_allowed(
                ip,
                path,
                settings.RATE_LIMIT_PER_MINUTE
            )

            # 如果是协程，等待结果
            if asyncio.iscoroutine(result):
                return await result
            return result

        # 默认允许
        return True, settings.RATE_LIMIT_PER_MINUTE, 0


def setup_rate_limit(app):
    """
    设置 Rate Limit 中间件
    """
    app.add_middleware(RateLimitMiddleware)
