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

    # API 限制
    MAX_BATCH_SIZE = 20  # 每批最大文本数（保守估计）
    MAX_TEXT_LENGTH = 4000  # 单文本最大字符数（保守估计）
    REQUEST_DELAY = 0.5  # 请求间隔（秒）

    def _clean_text(self, text: str) -> str:
        """清理文本，移除可能导致 API 错误的字符"""
        import re

        if not text:
            return ""

        # 移除控制字符（保留换行和制表符）
        text = ''.join(char for char in text if ord(char) >= 32 or char in '\n\t')

        # 移除零宽字符
        text = re.sub(r'[\u200b-\u200f\u2028-\u202f\ufeff]', '', text)

        # 移除其他特殊 Unicode 字符
        text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', '', text)

        # 规范化空白字符
        text = re.sub(r'[ \t]+', ' ', text)
        text = re.sub(r'\n{3,}', '\n\n', text)

        # 移除可能导致问题的字符
        text = text.replace('\r', '')

        return text.strip()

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
        支持分批处理、文本清理和截断
        """
        import asyncio

        if not self.api_key:
            raise ValueError("智谱 AI API Key 未配置")

        # 清理并截断文本
        cleaned_texts = []
        for t in texts:
            cleaned = self._clean_text(t)
            if len(cleaned) > self.MAX_TEXT_LENGTH:
                cleaned = cleaned[:self.MAX_TEXT_LENGTH]
            # 确保文本不为空
            if not cleaned.strip():
                cleaned = " "  # 用空格占位
            cleaned_texts.append(cleaned)

        # 分批处理
        all_embeddings = []
        for i in range(0, len(cleaned_texts), self.MAX_BATCH_SIZE):
            batch = cleaned_texts[i:i + self.MAX_BATCH_SIZE]

            # 添加请求间隔，避免速率限制
            if i > 0:
                await asyncio.sleep(self.REQUEST_DELAY)

            try:
                batch_embeddings = await self._call_zhipu_api(batch)
                all_embeddings.extend(batch_embeddings)
            except Exception as e:
                # 批量失败时，逐个重试
                logger.warning(f"批量嵌入失败，尝试逐个处理: {e}")
                for text in batch:
                    try:
                        single_emb = await self._call_zhipu_api([text])
                        all_embeddings.extend(single_emb)
                        await asyncio.sleep(self.REQUEST_DELAY)
                    except Exception as e2:
                        # 单个也失败，用零向量占位
                        logger.error(f"单个文本嵌入失败: {e2}")
                        all_embeddings.append([0.0] * 2048)

        return all_embeddings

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
