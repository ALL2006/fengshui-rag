"""
Rerank 重排序服务
支持多种 Rerank 提供者：BGE（本地）、Cohere（API）
"""
import asyncio
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

from app.core.config import settings
from app.core.logger import get_logger

logger = get_logger(__name__)


@dataclass
class RerankResult:
    """重排序结果"""
    document: str
    score: float
    original_index: int
    metadata: Dict[str, Any] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "document": self.document,
            "score": self.score,
            "original_index": self.original_index,
            "metadata": self.metadata or {}
        }


class BaseReranker(ABC):
    """Reranker 基类"""

    @abstractmethod
    async def rerank(
        self,
        query: str,
        documents: List[Dict[str, Any]],
        top_n: int = 5
    ) -> List[RerankResult]:
        """
        对文档进行重排序

        Args:
            query: 查询文本
            documents: 文档列表，每个文档包含 'document' 和 'metadata' 等字段
            top_n: 返回的文档数量

        Returns:
            重排序后的结果列表
        """
        pass

    @staticmethod
    def _extract_texts(documents: List[Dict[str, Any]]) -> List[str]:
        """从文档中提取文本"""
        texts = []
        for doc in documents:
            if isinstance(doc, dict):
                text = doc.get('document', doc.get('text', doc.get('content', '')))
            elif isinstance(doc, str):
                text = doc
            else:
                text = str(doc)
            texts.append(text)
        return texts


class BGEReranker(BaseReranker):
    """
    BGE Reranker - 使用 BAAI/bge-reranker 模型

    本地运行的 Rerank 模型，无需外部 API
    """

    def __init__(self, model_name: str = "BAAI/bge-reranker-base"):
        self.model_name = model_name
        self._model = None
        self._initialized = False

    def _ensure_model(self):
        """延迟加载模型"""
        if self._initialized:
            return

        try:
            from sentence_transformers import CrossEncoder
            logger.info(f"加载 BGE Reranker 模型: {self.model_name}")
            self._model = CrossEncoder(self.model_name)
            self._initialized = True
            logger.info("BGE Reranker 模型加载完成")
        except ImportError:
            raise ImportError(
                "请安装 sentence-transformers: pip install sentence-transformers"
            )
        except Exception as e:
            logger.error(f"加载 BGE Reranker 模型失败: {e}")
            raise

    async def rerank(
        self,
        query: str,
        documents: List[Dict[str, Any]],
        top_n: int = 5
    ) -> List[RerankResult]:
        """使用 BGE 模型进行重排序"""
        if not documents:
            return []

        self._ensure_model()

        texts = self._extract_texts(documents)

        # 构建查询-文档对
        pairs = [[query, text] for text in texts]

        # 在线程池中运行（模型推理是同步的）
        loop = asyncio.get_event_loop()
        scores = await loop.run_in_executor(
            None,
            self._model.predict,
            pairs
        )

        # 创建结果列表
        results = [
            RerankResult(
                document=doc.get('document', doc.get('text', '')),
                score=float(score),
                original_index=i,
                metadata=doc.get('metadata', {})
            )
            for i, (doc, score) in enumerate(zip(documents, scores))
        ]

        # 按分数排序并取 top_n
        results.sort(key=lambda x: x.score, reverse=True)
        return results[:top_n]


class CohereReranker(BaseReranker):
    """
    Cohere Reranker - 使用 Cohere API

    需要 COHERE_API_KEY
    """

    def __init__(self, api_key: str = None, model: str = "rerank-multilingual-v3.0"):
        self.api_key = api_key or settings.COHERE_API_KEY
        self.model = model
        self.base_url = "https://api.cohere.ai/v1"

        if not self.api_key:
            raise ValueError("Cohere API key is required")

    async def rerank(
        self,
        query: str,
        documents: List[Dict[str, Any]],
        top_n: int = 5
    ) -> List[RerankResult]:
        """使用 Cohere API 进行重排序"""
        if not documents:
            return []

        texts = self._extract_texts(documents)

        # 调用 Cohere API
        import aiohttp

        async with aiohttp.ClientSession() as session:
            payload = {
                "model": self.model,
                "query": query,
                "documents": texts,
                "top_n": min(top_n, len(documents)),
                "return_documents": False
            }

            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }

            async with session.post(
                f"{self.base_url}/rerank",
                json=payload,
                headers=headers
            ) as response:
                if response.status != 200:
                    error_text = await response.text()
                    raise Exception(f"Cohere API error: {response.status} - {error_text}")

                data = await response.json()

        # 解析结果
        results = []
        for item in data.get("results", []):
            idx = item["index"]
            score = item["relevance_score"]
            doc = documents[idx]

            results.append(RerankResult(
                document=doc.get('document', doc.get('text', '')),
                score=score,
                original_index=idx,
                metadata=doc.get('metadata', {})
            ))

        return results


class IdentityReranker(BaseReranker):
    """
    恒等重排序器 - 不进行重排序，保持原始顺序

    用于降级或测试
    """

    async def rerank(
        self,
        query: str,
        documents: List[Dict[str, Any]],
        top_n: int = 5
    ) -> List[RerankResult]:
        """保持原始顺序"""
        results = [
            RerankResult(
                document=doc.get('document', doc.get('text', '')),
                score=doc.get('similarity', 1.0),
                original_index=i,
                metadata=doc.get('metadata', {})
            )
            for i, doc in enumerate(documents[:top_n])
        ]
        return results


class RerankerFactory:
    """Reranker 工厂"""

    @staticmethod
    def create(
        provider: str = None,
        model_name: str = None,
        api_key: str = None
    ) -> BaseReranker:
        """
        创建 Reranker 实例

        Args:
            provider: 提供者 (bge / cohere / identity)
            model_name: 模型名称
            api_key: API密钥（Cohere需要）

        Returns:
            Reranker 实例
        """
        provider = provider or settings.RERANK_PROVIDER

        if provider == "bge":
            return BGEReranker(model_name or "BAAI/bge-reranker-base")

        elif provider == "cohere":
            return CohereReranker(api_key=api_key, model=model_name or "rerank-multilingual-v3.0")

        elif provider == "identity":
            return IdentityReranker()

        else:
            logger.warning(f"未知的 Rerank 提供者: {provider}，使用恒等重排序器")
            return IdentityReranker()


# 全局实例
_reranker: Optional[BaseReranker] = None


def get_reranker() -> Optional[BaseReranker]:
    """
    获取 Reranker 单例

    Returns:
        Reranker 实例，如果未启用则返回 None
    """
    global _reranker

    if not settings.RERANK_ENABLED:
        return None

    if _reranker is None:
        try:
            _reranker = RerankerFactory.create()
            logger.info(f"Reranker 初始化完成: {settings.RERANK_PROVIDER}")
        except Exception as e:
            logger.error(f"Reranker 初始化失败: {e}")
            # 降级到恒等重排序器
            _reranker = IdentityReranker()

    return _reranker


async def rerank_documents(
    query: str,
    documents: List[Dict[str, Any]],
    top_n: int = None
) -> List[Dict[str, Any]]:
    """
    便捷函数：对文档进行重排序

    Args:
        query: 查询文本
        documents: 文档列表
        top_n: 返回数量

    Returns:
        重排序后的文档列表
    """
    reranker = get_reranker()

    if reranker is None:
        # Rerank 未启用，返回原始文档
        return documents[:top_n or len(documents)]

    top_n = top_n or settings.RERANK_TOP_N
    results = await reranker.rerank(query, documents, top_n)

    # 转换为兼容格式
    return [
        {
            "document": r.document,
            "similarity": r.score,
            "metadata": r.metadata,
            "rerank_score": r.score,
            "original_index": r.original_index
        }
        for r in results
    ]
