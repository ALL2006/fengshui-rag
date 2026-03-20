"""
混合检索服务 - 结合 BM25 稀疏检索和向量密集检索
"""
import asyncio
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
import numpy as np

from app.core.config import settings
from app.core.logger import get_logger
from app.services.vector_store import get_vector_store, VectorStore
from app.services.bm25_retriever import get_bm25_retriever, BM25Retriever
from app.services.embedding import get_embedding_service, EmbeddingService

logger = get_logger(__name__)


@dataclass
class HybridResult:
    """混合检索结果"""
    id: str
    document: str
    metadata: Dict[str, Any]
    vector_score: float
    bm25_score: float
    combined_score: float


class HybridRetriever:
    """混合检索器 - 结合BM25和向量检索"""

    _instance: Optional["HybridRetriever"] = None

    def __new__(cls):
        """单例模式"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self.vector_store: VectorStore = get_vector_store()
        self.bm25_retriever: BM25Retriever = get_bm25_retriever()
        self.embedding_service: EmbeddingService = get_embedding_service()

        # 混合检索权重配置
        self.vector_weight = 0.6  # 向量检索权重
        self.bm25_weight = 0.4    # BM25检索权重

        # RRF (Reciprocal Rank Fusion) 参数
        self.rrf_k = 60  # RRF常数

        self._initialized = True

    async def search(
        self,
        query: str,
        top_k: int = None,
        use_rerank: bool = True
    ) -> List[Dict[str, Any]]:
        """
        混合检索

        Args:
            query: 查询文本
            top_k: 返回结果数量
            use_rerank: 是否使用加权融合（否则使用RRF）

        Returns:
            混合检索结果列表
        """
        if top_k is None:
            top_k = settings.RAG_TOP_K

        # 并行执行BM25和向量检索
        results = await asyncio.gather(
            self._bm25_search(query, top_k * 2),  # 多取一些用于融合
            self._vector_search(query, top_k * 2),
            return_exceptions=True
        )

        bm25_results = results[0] if not isinstance(results[0], Exception) else []
        vector_results = results[1] if not isinstance(results[1], Exception) else []

        if not bm25_results and not vector_results:
            logger.warning("混合检索无结果")
            return []

        # 融合结果
        if use_rerank:
            merged = self._weighted_fusion(bm25_results, vector_results, top_k)
        else:
            merged = self._rrf_fusion(bm25_results, vector_results, top_k)

        return merged

    async def _bm25_search(self, query: str, top_k: int) -> List[Dict[str, Any]]:
        """BM25检索"""
        try:
            results = await self.bm25_retriever.search(query, top_k)
            # 归一化BM25分数
            if results:
                max_score = max(r.get("bm25_score", 0) for r in results)
                if max_score > 0:
                    for r in results:
                        r["normalized_bm25"] = r.get("bm25_score", 0) / max_score
                else:
                    for r in results:
                        r["normalized_bm25"] = 0
            return results
        except Exception as e:
            logger.error(f"BM25检索失败: {e}")
            return []

    async def _vector_search(self, query: str, top_k: int) -> List[Dict[str, Any]]:
        """向量检索"""
        try:
            query_embedding = await self.embedding_service.embed_text_async(query)
            results = await self.vector_store.search(query_embedding, top_k)
            # 归一化向量相似度
            if results:
                max_score = max(r.get("similarity", 0) for r in results)
                if max_score > 0:
                    for r in results:
                        r["normalized_vector"] = r.get("similarity", 0) / max_score
                else:
                    for r in results:
                        r["normalized_vector"] = 0
            return results
        except Exception as e:
            logger.error(f"向量检索失败: {e}")
            return []

    def _weighted_fusion(
        self,
        bm25_results: List[Dict[str, Any]],
        vector_results: List[Dict[str, Any]],
        top_k: int
    ) -> List[Dict[str, Any]]:
        """加权融合策略"""
        # 使用文档ID作为键合并结果
        merged_dict: Dict[str, Dict[str, Any]] = {}

        # 处理BM25结果
        for r in bm25_results:
            doc_id = r.get("id", r.get("document", "")[:50])
            merged_dict[doc_id] = {
                "id": doc_id,
                "document": r.get("document", ""),
                "metadata": r.get("metadata", {}),
                "bm25_score": r.get("bm25_score", 0),
                "normalized_bm25": r.get("normalized_bm25", 0),
                "vector_score": 0,
                "normalized_vector": 0
            }

        # 处理向量结果
        for r in vector_results:
            doc_id = r.get("id", r.get("document", "")[:50])
            if doc_id in merged_dict:
                merged_dict[doc_id]["vector_score"] = r.get("similarity", 0)
                merged_dict[doc_id]["normalized_vector"] = r.get("normalized_vector", 0)
            else:
                merged_dict[doc_id] = {
                    "id": doc_id,
                    "document": r.get("document", ""),
                    "metadata": r.get("metadata", {}),
                    "bm25_score": 0,
                    "normalized_bm25": 0,
                    "vector_score": r.get("similarity", 0),
                    "normalized_vector": r.get("normalized_vector", 0)
                }

        # 计算加权融合分数
        for doc_id, doc in merged_dict.items():
            doc["combined_score"] = (
                self.vector_weight * doc["normalized_vector"] +
                self.bm25_weight * doc["normalized_bm25"]
            )

        # 按融合分数排序
        sorted_results = sorted(
            merged_dict.values(),
            key=lambda x: x["combined_score"],
            reverse=True
        )[:top_k]

        # 格式化输出
        results = []
        for r in sorted_results:
            results.append({
                "id": r["id"],
                "document": r["document"],
                "metadata": r["metadata"],
                "similarity": r["combined_score"],
                "vector_score": r["vector_score"],
                "bm25_score": r["bm25_score"],
                "retrieval_method": "hybrid"
            })

        return results

    def _rrf_fusion(
        self,
        bm25_results: List[Dict[str, Any]],
        vector_results: List[Dict[str, Any]],
        top_k: int
    ) -> List[Dict[str, Any]]:
        """RRF (Reciprocal Rank Fusion) 融合策略"""
        merged_dict: Dict[str, Dict[str, Any]] = {}
        rrf_scores: Dict[str, float] = {}

        # 处理BM25结果
        for rank, r in enumerate(bm25_results, 1):
            doc_id = r.get("id", r.get("document", "")[:50])
            merged_dict[doc_id] = {
                "id": doc_id,
                "document": r.get("document", ""),
                "metadata": r.get("metadata", {}),
                "bm25_score": r.get("bm25_score", 0),
                "vector_score": 0
            }
            rrf_scores[doc_id] = rrf_scores.get(doc_id, 0) + 1 / (self.rrf_k + rank)

        # 处理向量结果
        for rank, r in enumerate(vector_results, 1):
            doc_id = r.get("id", r.get("document", "")[:50])
            if doc_id in merged_dict:
                merged_dict[doc_id]["vector_score"] = r.get("similarity", 0)
            else:
                merged_dict[doc_id] = {
                    "id": doc_id,
                    "document": r.get("document", ""),
                    "metadata": r.get("metadata", {}),
                    "bm25_score": 0,
                    "vector_score": r.get("similarity", 0)
                }
            rrf_scores[doc_id] = rrf_scores.get(doc_id, 0) + 1 / (self.rrf_k + rank)

        # 按RRF分数排序
        sorted_doc_ids = sorted(
            rrf_scores.keys(),
            key=lambda x: rrf_scores[x],
            reverse=True
        )[:top_k]

        # 格式化输出
        results = []
        for doc_id in sorted_doc_ids:
            r = merged_dict[doc_id]
            results.append({
                "id": r["id"],
                "document": r["document"],
                "metadata": r["metadata"],
                "similarity": rrf_scores[doc_id],
                "vector_score": r["vector_score"],
                "bm25_score": r["bm25_score"],
                "retrieval_method": "rrf"
            })

        return results

    async def build_bm25_index(self, chunks: List[Dict[str, Any]]) -> None:
        """构建BM25索引"""
        await self.bm25_retriever.build_index_from_chunks(chunks)

    async def is_ready(self) -> bool:
        """检查混合检索是否就绪"""
        vector_ready = True  # 向量存储总是可用的
        bm25_ready = self.bm25_retriever.is_ready()
        return vector_ready and bm25_ready

    def set_weights(self, vector_weight: float, bm25_weight: float) -> None:
        """设置融合权重"""
        if abs(vector_weight + bm25_weight - 1.0) > 0.001:
            raise ValueError("权重之和必须为1")
        self.vector_weight = vector_weight
        self.bm25_weight = bm25_weight
        logger.info(f"混合检索权重已更新: 向量={vector_weight}, BM25={bm25_weight}")


# 单例实例
_hybrid_retriever: Optional[HybridRetriever] = None


def get_hybrid_retriever() -> HybridRetriever:
    """获取混合检索器单例"""
    global _hybrid_retriever
    if _hybrid_retriever is None:
        _hybrid_retriever = HybridRetriever()
    return _hybrid_retriever
