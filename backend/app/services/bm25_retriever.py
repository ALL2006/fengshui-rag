"""
BM25 检索服务 - 基于关键词的稀疏检索
"""
import os
import json
import pickle
import asyncio
from typing import List, Dict, Any, Optional
from pathlib import Path
from collections import defaultdict

import numpy as np
import jieba
import jieba.analyse

from app.core.config import settings
from app.core.logger import get_logger

logger = get_logger(__name__)


class BM25:
    """BM25 算法实现"""

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1  # 词频饱和参数
        self.b = b    # 文档长度归一化参数
        self.doc_freqs: Dict[str, int] = defaultdict(int)  # 文档频率
        self.doc_lens: List[int] = []  # 文档长度
        self.avgdl: float = 0  # 平均文档长度
        self.doc_term_freqs: List[Dict[str, int]] = []  # 每个文档的词频
        self.n_docs: int = 0  # 文档数量
        self.idf: Dict[str, float] = {}  # 逆文档频率
        self.documents: List[str] = []  # 原始文档
        self.doc_ids: List[str] = []  # 文档ID
        self.metadatas: List[Dict[str, Any]] = []  # 文档元数据

    def tokenize(self, text: str) -> List[str]:
        """中文分词"""
        # 使用jieba分词，过滤停用词和标点
        tokens = jieba.lcut(text)
        # 过滤单字符和纯数字
        tokens = [t for t in tokens if len(t) > 1 and not t.isdigit()]
        return tokens

    def fit(self, documents: List[str], doc_ids: List[str] = None, metadatas: List[Dict] = None):
        """构建BM25索引"""
        self.documents = documents
        self.doc_ids = doc_ids or [str(i) for i in range(len(documents))]
        self.metadatas = metadatas or [{} for _ in documents]
        self.n_docs = len(documents)

        # 计算每个文档的词频和长度
        for doc in documents:
            tokens = self.tokenize(doc)
            self.doc_lens.append(len(tokens))

            # 计算当前文档的词频
            term_freqs = defaultdict(int)
            for token in tokens:
                term_freqs[token] += 1
            self.doc_term_freqs.append(dict(term_freqs))

            # 更新文档频率
            for term in set(tokens):
                self.doc_freqs[term] += 1

        # 计算平均文档长度
        self.avgdl = sum(self.doc_lens) / self.n_docs if self.n_docs > 0 else 0

        # 计算IDF
        for term, df in self.doc_freqs.items():
            self.idf[term] = np.log((self.n_docs - df + 0.5) / (df + 0.5) + 1)

        logger.info(f"BM25索引构建完成: {self.n_docs}个文档, 词表大小: {len(self.idf)}")

    def get_scores(self, query: str) -> np.ndarray:
        """计算查询与所有文档的BM25分数"""
        query_tokens = self.tokenize(query)
        scores = np.zeros(self.n_docs)

        for token in query_tokens:
            if token not in self.idf:
                continue

            idf = self.idf[token]

            for i, doc_term_freq in enumerate(self.doc_term_freqs):
                if token not in doc_term_freq:
                    continue

                tf = doc_term_freq[token]
                dl = self.doc_lens[i]

                # BM25公式
                numerator = tf * (self.k1 + 1)
                denominator = tf + self.k1 * (1 - self.b + self.b * dl / self.avgdl)
                scores[i] += idf * numerator / denominator

        return scores

    def search(self, query: str, top_k: int = 10) -> List[Dict[str, Any]]:
        """搜索最相关的文档"""
        if self.n_docs == 0:
            return []

        scores = self.get_scores(query)

        # 获取top_k索引
        top_indices = np.argsort(scores)[::-1][:top_k]

        results = []
        for idx in top_indices:
            if scores[idx] > 0:  # 只返回有分数的结果
                results.append({
                    "id": self.doc_ids[idx],
                    "document": self.documents[idx],
                    "metadata": self.metadatas[idx],
                    "bm25_score": float(scores[idx])
                })

        return results

    def save(self, path: str):
        """保存BM25索引"""
        data = {
            "k1": self.k1,
            "b": self.b,
            "doc_freqs": dict(self.doc_freqs),
            "doc_lens": self.doc_lens,
            "avgdl": self.avgdl,
            "doc_term_freqs": self.doc_term_freqs,
            "n_docs": self.n_docs,
            "idf": self.idf,
            "documents": self.documents,
            "doc_ids": self.doc_ids,
            "metadatas": self.metadatas
        }

        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            pickle.dump(data, f)

        logger.info(f"BM25索引已保存到: {path}")

    def load(self, path: str) -> bool:
        """加载BM25索引"""
        if not os.path.exists(path):
            return False

        try:
            with open(path, 'rb') as f:
                data = pickle.load(f)

            self.k1 = data["k1"]
            self.b = data["b"]
            self.doc_freqs = defaultdict(int, data["doc_freqs"])
            self.doc_lens = data["doc_lens"]
            self.avgdl = data["avgdl"]
            self.doc_term_freqs = data["doc_term_freqs"]
            self.n_docs = data["n_docs"]
            self.idf = data["idf"]
            self.documents = data["documents"]
            self.doc_ids = data["doc_ids"]
            self.metadatas = data["metadatas"]

            logger.info(f"BM25索引已加载: {self.n_docs}个文档")
            return True

        except Exception as e:
            logger.error(f"加载BM25索引失败: {e}")
            return False


class BM25Retriever:
    """BM25检索服务"""

    _instance: Optional["BM25Retriever"] = None

    def __new__(cls):
        """单例模式"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self.bm25 = BM25(k1=1.5, b=0.75)
        self.index_path = os.path.join(settings.VECTOR_DB_PATH, "bm25_index.pkl")
        self._initialized = True

    async def build_index_from_chunks(self, chunks: List[Dict[str, Any]]) -> None:
        """从文档块构建BM25索引"""
        documents = [chunk.get("text", "") for chunk in chunks]
        doc_ids = [chunk.get("id", str(i)) for i, chunk in enumerate(chunks)]
        metadatas = [chunk.get("metadata", {}) for chunk in chunks]

        # 在线程池中执行构建（CPU密集型）
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(
            None,
            lambda: self.bm25.fit(documents, doc_ids, metadatas)
        )

        # 保存索引
        await loop.run_in_executor(
            None,
            lambda: self.bm25.save(self.index_path)
        )

    async def initialize(self) -> bool:
        """初始化：尝试加载已有索引"""
        loop = asyncio.get_event_loop()
        loaded = await loop.run_in_executor(
            None,
            lambda: self.bm25.load(self.index_path)
        )
        return loaded

    async def search(self, query: str, top_k: int = None) -> List[Dict[str, Any]]:
        """BM25搜索"""
        if top_k is None:
            top_k = settings.RAG_TOP_K

        if self.bm25.n_docs == 0:
            logger.warning("BM25索引为空，请先构建索引")
            return []

        loop = asyncio.get_event_loop()
        results = await loop.run_in_executor(
            None,
            lambda: self.bm25.search(query, top_k)
        )

        return results

    def is_ready(self) -> bool:
        """检查索引是否就绪"""
        return self.bm25.n_docs > 0

    async def get_stats(self) -> Dict[str, Any]:
        """获取BM25索引统计"""
        return {
            "document_count": self.bm25.n_docs,
            "vocabulary_size": len(self.bm25.idf),
            "avg_doc_length": round(self.bm25.avgdl, 2),
            "index_exists": os.path.exists(self.index_path)
        }


# 单例实例
_bm25_retriever: Optional[BM25Retriever] = None


def get_bm25_retriever() -> BM25Retriever:
    """获取BM25检索器单例"""
    global _bm25_retriever
    if _bm25_retriever is None:
        _bm25_retriever = BM25Retriever()
    return _bm25_retriever
