"""
Redis 缓存服务
"""
import json
import hashlib
from typing import Any, Dict, List, Optional
from datetime import timedelta

from app.core.config import settings


class CacheService:
    """
    Redis 缓存服务

    用于缓存：
    - RAG 查询结果
    - 向量检索结果
    - 用户会话
    """

    def __init__(self):
        self._redis = None
        self._enabled = settings.REDIS_ENABLED
        self._ttl = settings.REDIS_CACHE_TTL
        self._prefix = "rag:"

    async def _get_redis(self):
        """获取 Redis 连接（延迟初始化）"""
        if self._redis is None and self._enabled:
            try:
                import redis.asyncio as aioredis
                self._redis = aioredis.from_url(
                    settings.redis_url,
                    encoding="utf-8",
                    decode_responses=True
                )
                # 测试连接
                await self._redis.ping()
                print("✓ Redis 缓存连接成功")
            except Exception as e:
                print(f"✗ Redis 连接失败: {e}")
                self._enabled = False

        return self._redis

    def _generate_key(self, *args) -> str:
        """生成缓存键"""
        key_parts = [str(arg) for arg in args]
        key_string = ":".join(key_parts)
        return f"{self._prefix}{key_string}"

    def _hash_query(self, query: str) -> str:
        """生成查询哈希"""
        return hashlib.md5(query.encode()).hexdigest()

    async def get(self, key: str) -> Optional[Any]:
        """
        获取缓存值
        """
        if not self._enabled:
            return None

        try:
            redis = await self._get_redis()
            if redis is None:
                return None

            value = await redis.get(key)

            if value:
                return json.loads(value)

            return None

        except Exception as e:
            print(f"Cache get error: {e}")
            return None

    async def set(self, key: str, value: Any, ttl: int = None) -> bool:
        """
        设置缓存值
        """
        if not self._enabled:
            return False

        try:
            redis = await self._get_redis()
            if redis is None:
                return False

            ttl = ttl or self._ttl
            serialized = json.dumps(value, ensure_ascii=False)

            await redis.setex(key, ttl, serialized)
            return True

        except Exception as e:
            print(f"Cache set error: {e}")
            return False

    async def delete(self, key: str) -> bool:
        """删除缓存"""
        if not self._enabled:
            return False

        try:
            redis = await self._get_redis()
            if redis is None:
                return False

            await redis.delete(key)
            return True

        except Exception as e:
            print(f"Cache delete error: {e}")
            return False

    async def delete_pattern(self, pattern: str) -> int:
        """删除匹配模式的所有键"""
        if not self._enabled:
            return 0

        try:
            redis = await self._get_redis()
            if redis is None:
                return 0

            keys = []
            async for key in redis.scan_iter(match=pattern):
                keys.append(key)

            if keys:
                return await redis.delete(*keys)

            return 0

        except Exception as e:
            print(f"Cache delete pattern error: {e}")
            return 0

    # ==================== RAG 专用缓存方法 ====================

    async def get_rag_response(self, question: str, history_hash: str = "") -> Optional[Dict]:
        """
        获取 RAG 响应缓存
        """
        query_hash = self._hash_query(f"{question}:{history_hash}")
        key = self._generate_key("response", query_hash)
        return await self.get(key)

    async def set_rag_response(
        self,
        question: str,
        response: Dict,
        history_hash: str = "",
        ttl: int = None
    ) -> bool:
        """
        缓存 RAG 响应
        """
        query_hash = self._hash_query(f"{question}:{history_hash}")
        key = self._generate_key("response", query_hash)
        return await self.set(key, response, ttl)

    async def get_search_results(self, query_embedding: List[float]) -> Optional[List[Dict]]:
        """
        获取向量检索结果缓存
        """
        # 使用向量前 10 维生成哈希（避免键过长）
        embedding_sample = query_embedding[:10]
        embedding_hash = hashlib.md5(
            json.dumps(embedding_sample).encode()
        ).hexdigest()

        key = self._generate_key("search", embedding_hash)
        return await self.get(key)

    async def set_search_results(
        self,
        query_embedding: List[float],
        results: List[Dict],
        ttl: int = None
    ) -> bool:
        """
        缓存向量检索结果
        """
        embedding_sample = query_embedding[:10]
        embedding_hash = hashlib.md5(
            json.dumps(embedding_sample).encode()
        ).hexdigest()

        key = self._generate_key("search", embedding_hash)
        return await self.set(key, results, ttl)

    async def invalidate_knowledge_cache(self) -> int:
        """
        清除知识库相关缓存

        在更新知识库后调用
        """
        # 清除所有搜索和响应缓存
        deleted = 0
        deleted += await self.delete_pattern(f"{self._prefix}search:*")
        deleted += await self.delete_pattern(f"{self._prefix}response:*")
        return deleted

    async def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计"""
        if not self._enabled:
            return {"enabled": False}

        try:
            redis = await self._get_redis()
            if redis is None:
                return {"enabled": False, "connected": False}

            info = await redis.info("memory")

            # 统计 RAG 相关键数量
            rag_keys = 0
            async for _ in redis.scan_iter(match=f"{self._prefix}*"):
                rag_keys += 1

            return {
                "enabled": True,
                "connected": True,
                "used_memory": info.get("used_memory_human", "unknown"),
                "rag_keys_count": rag_keys
            }

        except Exception as e:
            return {"enabled": True, "connected": False, "error": str(e)}


# 单例实例
_cache_service: Optional[CacheService] = None


def get_cache_service() -> CacheService:
    """
    获取缓存服务单例（用于依赖注入）
    """
    global _cache_service
    if _cache_service is None:
        _cache_service = CacheService()
    return _cache_service
