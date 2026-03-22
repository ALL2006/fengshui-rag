"""
向量存储服务 - ChromaDB 封装
"""
import os
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional

import chromadb
from chromadb.config import Settings

from app.core.config import settings


class VectorStore:
    """ChromaDB 向量存储"""

    _instance: Optional["VectorStore"] = None

    def __new__(cls):
        """单例模式"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self.client: Optional[chromadb.Client] = None
        self.collection: Optional[chromadb.Collection] = None
        self.collection_name = "fengshui_knowledge_v2"
        self._initialized = True

    async def initialize(self) -> None:
        """初始化 ChromaDB 客户端和集合"""
        if self.client is not None:
            return

        # 创建向量数据库目录
        os.makedirs(settings.VECTOR_DB_PATH, exist_ok=True)

        # 初始化 ChromaDB 客户端
        self.client = chromadb.PersistentClient(
            path=settings.VECTOR_DB_PATH,
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )

        # 获取或创建集合（使用 get_or_create 避免冲突）
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"description": "Feng Shui Knowledge Base"}
        )
        print(f"[OK] Vector store ready, documents: {self.collection.count()}")

    async def add_documents(self, chunks: List[Dict[str, Any]]) -> int:
        """
        添加文档块到向量存储

        Returns:
            添加的文档数量
        """
        await self.initialize()

        if not chunks:
            return 0

        # 准备数据
        ids = []
        documents = []
        embeddings = []
        metadatas = []

        for i, chunk in enumerate(chunks):
            # 生成唯一 ID（使用 UUID 避免冲突）
            chunk_id = str(uuid.uuid4())

            ids.append(chunk_id)
            documents.append(chunk['text'])
            embeddings.append(chunk['embedding'])

            # 准备元数据
            metadata = {
                "source_file": chunk.get('source_file', 'unknown'),
                "added_at": datetime.utcnow().isoformat(),
                **chunk.get('metadata', {})
            }
            metadatas.append(metadata)

        # 批量添加（每批 100 个）
        batch_size = 100
        added_count = 0

        for i in range(0, len(ids), batch_size):
            batch_ids = ids[i:i + batch_size]
            batch_docs = documents[i:i + batch_size]
            batch_embeddings = embeddings[i:i + batch_size]
            batch_metas = metadatas[i:i + batch_size]

            self.collection.add(
                ids=batch_ids,
                documents=batch_docs,
                embeddings=batch_embeddings,
                metadatas=batch_metas
            )
            added_count += len(batch_ids)

        return added_count

    async def search(
        self,
        query_embedding: List[float],
        n_results: int = None
    ) -> List[Dict[str, Any]]:
        """
        搜索相似文档
        """
        await self.initialize()

        if n_results is None:
            n_results = settings.RAG_TOP_K

        # 查询集合
        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            include=["documents", "metadatas", "distances"]
        )

        # 格式化结果
        formatted_results = []

        if not results['ids'] or not results['ids'][0]:
            return formatted_results

        for i in range(len(results['ids'][0])):
            formatted_results.append({
                "id": results['ids'][0][i],
                "document": results['documents'][0][i],
                "metadata": results['metadatas'][0][i],
                "distance": results['distances'][0][i],
                "similarity": 1 - results['distances'][0][i]
            })

        return formatted_results

    async def get_stats(self) -> Dict[str, Any]:
        """获取向量存储统计信息"""
        await self.initialize()

        count = self.collection.count()

        # 获取所有元数据
        all_metadata = self.collection.get(include=['metadatas'])['metadatas']

        # 统计唯一文档
        unique_files = set(
            meta.get('source_file', 'unknown')
            for meta in all_metadata
        )

        # 获取最后更新时间
        last_updated = datetime.utcnow().isoformat()
        if all_metadata:
            times = [
                meta.get('added_at', '')
                for meta in all_metadata
                if meta.get('added_at')
            ]
            if times:
                last_updated = max(times)

        return {
            "document_count": len(unique_files),
            "chunk_count": count,
            "last_updated": last_updated
        }

    async def clear(self) -> None:
        """清空向量存储"""
        await self.initialize()

        # 删除并重建集合
        try:
            self.client.delete_collection(name=self.collection_name)
        except Exception:
            pass

        self.collection = self.client.create_collection(
            name=self.collection_name,
            metadata={"description": "Feng Shui Knowledge Base"}
        )
        print("[OK] Vector store cleared")

    async def delete_by_source(self, source_file: str) -> int:
        """删除指定来源的所有文档"""
        await self.initialize()

        # 获取该来源的所有文档 ID
        results = self.collection.get(
            where={"source_file": source_file},
            include=[]
        )

        if results['ids']:
            self.collection.delete(ids=results['ids'])
            return len(results['ids'])

        return 0


# 单例实例
_vector_store: Optional[VectorStore] = None


def get_vector_store() -> VectorStore:
    """
    获取向量存储单例（用于依赖注入）
    """
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore()
    return _vector_store
