# -*- coding: utf-8 -*-
"""
索引阶段 - 语义切分、向量化、存入 ChromaDB

功能：
- 读取 cleaned/ 目录的标准化文件
- 使用 SemanticChunker 进行语义切分
- 存入 ChromaDB 向量库
- 支持增量索引
"""
import sys
import asyncio
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

# 添加 backend 到路径
BACKEND_DIR = Path(__file__).parent.parent.parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# 加载 .env 文件
from dotenv import load_dotenv
env_file = BACKEND_DIR / ".env"
if env_file.exists():
    load_dotenv(env_file)

# 添加 scripts 到路径
sys.path.insert(0, str(Path(__file__).parent.parent))
from status_manager import StatusManager, BookStatus


class IndexerStage:
    """索引阶段处理器"""

    # API 限制常量
    MAX_TEXT_LENGTH = 6000      # 单个文本最大字符数（保守估计，约 2000 tokens）
    MAX_BATCH_SIZE = 50         # 每批最大文本数（智谱 API 限制 64）

    def __init__(self, cleaned_dir: Path, status_manager: StatusManager):
        self.cleaned_dir = Path(cleaned_dir)
        self.status_manager = status_manager
        self._components_initialized = False

        # 延迟加载的组件
        self._chunker = None
        self._vector_store = None
        self._embedding_service = None

    async def _ensure_components(self):
        """确保组件已初始化"""
        if self._components_initialized:
            return

        # 导入并初始化组件
        from app.services.semantic_chunker import SemanticChunker, ChunkerConfig
        from app.services.vector_store import get_vector_store
        from app.core.config import settings

        self._vector_store = get_vector_store()
        await self._vector_store.initialize()

        config = ChunkerConfig(
            target_chunk_size=settings.SEMANTIC_CHUNK_SIZE,
            max_chunk_size=settings.SEMANTIC_CHUNK_SIZE * 2,
            min_chunk_size=settings.SEMANTIC_MIN_CHUNK_SIZE,
            semantic_threshold=settings.SEMANTIC_THRESHOLD,
            use_semantic_boundaries=True,
            enable_recursive=True
        )
        self._chunker = SemanticChunker(config)

        self._components_initialized = True

    def _extract_text_from_cleaned(self, content: str) -> str:
        """从清洗后的文件中提取正文（移除 YAML 头）"""
        if content.startswith('---'):
            parts = content.split('---', 2)
            if len(parts) >= 3:
                return parts[2].strip()
        return content

    def _truncate_text(self, text: str, max_length: int = None) -> str:
        """截断超长文本"""
        max_length = max_length or self.MAX_TEXT_LENGTH
        if len(text) > max_length:
            return text[:max_length] + "..."
        return text

    async def process_book(self, book_path: Path, force: bool = False) -> tuple:
        """
        处理单本书籍

        Returns:
            (success, message, chunk_count)
        """
        await self._ensure_components()

        book_name = book_path.stem

        # 检查是否需要处理
        if not force and not self.status_manager.needs_indexing(book_name):
            return True, "跳过（已索引）", 0

        # 读取文件
        try:
            content = book_path.read_text(encoding='utf-8')
        except Exception as e:
            return False, f"读取失败: {e}", 0

        # 提取正文
        text = self._extract_text_from_cleaned(content)
        if not text.strip():
            return False, "内容为空", 0

        try:
            # 删除旧数据（避免重复）
            deleted = await self._vector_store.delete_by_source(book_path.name)

            # 语义切分（不自动计算嵌入，我们手动分批处理）
            from app.services.semantic_chunker import ChunkerConfig
            config = ChunkerConfig(
                target_chunk_size=512,
                max_chunk_size=self.MAX_TEXT_LENGTH,  # 限制最大块大小
                min_chunk_size=100,
                semantic_threshold=0.5,
                use_semantic_boundaries=True,
                enable_recursive=True
            )
            from app.services.semantic_chunker import SemanticChunker
            chunker = SemanticChunker(config)
            chunks = await chunker.chunk(text, source_file=book_path.name)

            if not chunks:
                return False, "切分失败", 0

            # 截断超长文本块
            truncated_count = 0
            for chunk in chunks:
                if len(chunk.text) > self.MAX_TEXT_LENGTH:
                    chunk.text = self._truncate_text(chunk.text)
                    truncated_count += 1

            # 手动分批计算嵌入
            from app.services.embedding import get_embedding_service
            embedding_service = get_embedding_service()

            all_embeddings = []
            for i in range(0, len(chunks), self.MAX_BATCH_SIZE):
                batch = chunks[i:i + self.MAX_BATCH_SIZE]
                batch_texts = [c.text for c in batch]
                try:
                    batch_embeddings = await embedding_service.embed_texts_async(batch_texts)
                    all_embeddings.extend(batch_embeddings)
                except Exception as e:
                    # 如果整批失败，尝试逐个处理
                    for text in batch_texts:
                        try:
                            emb = await embedding_service.embed_texts_async([text])
                            all_embeddings.extend(emb)
                        except:
                            # 单个也失败，用空向量占位
                            all_embeddings.append([0.0] * 2048)

            # 为每个 chunk 设置嵌入
            for chunk, embedding in zip(chunks, all_embeddings):
                chunk.embedding = embedding

            # 转换为存储格式
            chunk_dicts = [
                {
                    "text": chunk.text,
                    "source_file": chunk.source_file,
                    "embedding": chunk.embedding,
                    "metadata": {
                        **chunk.metadata,
                        "level": chunk.level.value,
                        "start_offset": chunk.start_offset,
                        "end_offset": chunk.end_offset,
                        "chunking_method": "semantic",
                        "truncated": len(chunk.text) >= self.MAX_TEXT_LENGTH
                    }
                }
                for chunk in chunks
            ]

            # 存入向量库
            added = await self._vector_store.add_documents(chunk_dicts)

            # 更新状态
            self.status_manager.mark_indexed(book_name, added)

            msg = f"已索引 ({added} 分块)"
            if truncated_count > 0:
                msg += f", {truncated_count} 个截断"
            return True, msg, added

        except Exception as e:
            return False, f"索引失败: {e}", 0

    async def run(self, force: bool = False) -> Dict[str, Any]:
        """
        运行索引阶段

        Args:
            force: 强制重新索引所有书籍

        Returns:
            处理统计
        """
        await self._ensure_components()

        print("\n" + "=" * 50)
        print("Phase 2: 索引阶段")
        print("=" * 50)

        # 获取当前向量库状态
        before_count = self._vector_store.collection.count()
        print(f"当前向量库文档数: {before_count}")

        # 扫描 cleaned 目录
        books = list(self.cleaned_dir.glob("*.md"))
        print(f"发现 {len(books)} 本书籍")

        stats = {
            'total': len(books),
            'processed': 0,
            'skipped': 0,
            'failed': 0,
            'total_chunks': 0
        }

        for i, book_path in enumerate(books, 1):
            print(f"[{i}/{len(books)}] {book_path.stem}...", end=" ")

            success, message, chunk_count = await self.process_book(book_path, force)

            if success:
                if "跳过" in message:
                    stats['skipped'] += 1
                    print(f"[SKIP] {message}")
                else:
                    stats['processed'] += 1
                    stats['total_chunks'] += chunk_count
                    print(f"[OK] {message}")
            else:
                stats['failed'] += 1
                print(f"[FAIL] {message}")
                self.status_manager.mark_failed(book_path.stem, message)

        # 获取最终状态
        after_count = self._vector_store.collection.count()

        print("\n索引完成:")
        print(f"  - 处理: {stats['processed']}")
        print(f"  - 跳过: {stats['skipped']}")
        print(f"  - 失败: {stats['failed']}")
        print(f"  - 新增分块: {stats['total_chunks']}")
        print(f"  - 向量库总文档: {after_count}")

        return stats

    async def clear_all(self):
        """清空向量库"""
        await self._ensure_components()
        await self._vector_store.clear()
        print("[OK] Vector store cleared")

    async def get_stats(self) -> Dict[str, Any]:
        """获取向量库统计"""
        await self._ensure_components()
        return await self._vector_store.get_stats()
