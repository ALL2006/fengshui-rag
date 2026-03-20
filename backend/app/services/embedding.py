"""
嵌入服务 - 智谱 AI Embedding-3 API 封装
"""
import asyncio
from typing import List, Optional
from functools import lru_cache

import httpx
import numpy as np

from app.core.config import settings
from app.core.logger import get_logger

logger = get_logger(__name__)


class EmbeddingService:
    """智谱 AI Embedding-3 嵌入服务"""

    _instance: Optional["EmbeddingService"] = None

    def __new__(cls):
        """单例模式"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self.api_key = settings.ZHIPU_API_KEY
        self.model = settings.ZHIPU_EMBEDDING_MODEL  # embedding-3
        self.base_url = "https://open.bigmodel.cn/api/paas/v4"
        self._initialized = True

        logger.info(f"EmbeddingService 初始化 - API Key: {self.api_key[:20] if self.api_key else 'None'}...")
        if not self.api_key:
            logger.warning("智谱 AI API Key 未配置，嵌入服务将不可用")

    def is_loaded(self) -> bool:
        """检查服务是否可用"""
        return bool(self.api_key)

    async def embed_texts_async(self, texts: List[str]) -> List[List[float]]:
        """
        异步嵌入文本列表

        使用智谱 AI Embedding-3 API
        """
        if not self.api_key:
            raise ValueError("智谱 AI API Key 未配置")

        # 批量请求（智谱 API 支持批量）
        embeddings = await self._call_zhipu_api(texts)
        return embeddings

    async def _call_zhipu_api(self, texts: List[str]) -> List[List[float]]:
        """调用智谱 AI 嵌入 API"""
        url = f"{self.base_url}/embeddings"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "input": texts
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            try:
                response = await client.post(url, json=payload, headers=headers)
                response.raise_for_status()

                data = response.json()

                # 提取嵌入向量，按原始顺序排列
                embeddings_data = data.get("data", [])
                # 按 index 排序
                embeddings_data.sort(key=lambda x: x.get("index", 0))

                embeddings = [item["embedding"] for item in embeddings_data]
                logger.debug(f"成功获取 {len(embeddings)} 个嵌入向量")

                return embeddings

            except httpx.HTTPStatusError as e:
                logger.error(f"智谱 AI API 错误: {e.response.status_code} - {e.response.text}")
                raise RuntimeError(f"嵌入 API 调用失败: {e.response.status_code}")
            except Exception as e:
                logger.error(f"嵌入 API 调用异常: {e}")
                raise

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """
        同步嵌入文本列表

        注意：这是阻塞操作，在 async 函数中应使用 embed_texts_async
        """
        return asyncio.run(self.embed_texts_async(texts))

    async def embed_text_async(self, text: str) -> List[float]:
        """异步嵌入单个文本"""
        result = await self.embed_texts_async([text])
        return result[0]

    def embed_text(self, text: str) -> List[float]:
        """嵌入单个文本"""
        return self.embed_texts([text])[0]

    def compute_similarity(
        self,
        query_embedding: List[float],
        doc_embeddings: List[List[float]]
    ) -> List[float]:
        """计算余弦相似度"""
        query_vec = np.array(query_embedding)
        doc_vecs = np.array(doc_embeddings)

        # 归一化
        query_norm = query_vec / (np.linalg.norm(query_vec) + 1e-8)
        doc_norms = doc_vecs / (np.linalg.norm(doc_vecs, axis=1, keepdims=True) + 1e-8)

        # 余弦相似度
        similarities = np.dot(doc_norms, query_norm)
        return similarities.tolist()


# 单例实例
_embedding_service: Optional[EmbeddingService] = None


def get_embedding_service() -> EmbeddingService:
    """
    获取嵌入服务单例（用于依赖注入）
    """
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service
