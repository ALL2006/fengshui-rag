# -*- coding: utf-8 -*-
"""
知识库构建脚本 - 批量处理 cleaned/ 目录下的古籍

复用现有组件：
- SemanticChunker: 语义切分
- VectorStore: ChromaDB 存储
- EmbeddingService: 智谱 Embedding-3

用法：
    cd backend
    python scripts/build_knowledge_base.py
"""
import os
import sys
import asyncio
from pathlib import Path
from datetime import datetime

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.services.semantic_chunker import SemanticChunker, ChunkerConfig
from app.services.vector_store import get_vector_store
from app.services.embedding import get_embedding_service
from app.core.config import settings


# 配置
CLEANED_DIR = Path(settings.KNOWLEDGE_BASE_PATH).parent / "cleaned"
BATCH_SIZE = 50  # 每批处理的文档数


async def process_book(book_path: Path, chunker: SemanticChunker) -> list:
    """处理单本书籍"""
    print(f"  📖 处理: {book_path.name}")

    # 读取文件
    with open(book_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # 移除 YAML 元信息头（如果有）
    if content.startswith('---'):
        parts = content.split('---', 2)
        if len(parts) >= 3:
            content = parts[2].strip()

    if not content.strip():
        print(f"    ⚠️ 跳过（内容为空）")
        return []

    # 语义切分
    chunks = await chunker.chunk(content, source_file=book_path.name)

    print(f"    ✅ 生成 {len(chunks)} 个分块")
    return chunks


async def build_knowledge_base():
    """构建知识库"""
    print("=" * 60)
    print("古籍知识库构建")
    print("=" * 60)
    print(f"时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"数据目录: {CLEANED_DIR}")
    print()

    # 检查目录
    if not CLEANED_DIR.exists():
        print(f"❌ 目录不存在: {CLEANED_DIR}")
        return

    # 获取所有 MD 文件
    books = list(CLEANED_DIR.glob("*.md"))
    print(f"📚 发现 {len(books)} 本书籍")
    print()

    if not books:
        print("❌ 没有找到书籍文件")
        return

    # 初始化组件
    print("🔧 初始化组件...")
    vector_store = get_vector_store()
    await vector_store.initialize()

    # 获取当前文档数
    before_count = vector_store.collection.count()
    print(f"   当前向量库文档数: {before_count}")
    print()

    # 配置语义切分器
    chunker_config = ChunkerConfig(
        target_chunk_size=settings.SEMANTIC_CHUNK_SIZE,
        max_chunk_size=settings.SEMANTIC_CHUNK_SIZE * 2,
        min_chunk_size=settings.SEMANTIC_MIN_CHUNK_SIZE,
        semantic_threshold=settings.SEMANTIC_THRESHOLD,
        use_semantic_boundaries=True,
        enable_recursive=True
    )
    chunker = SemanticChunker(chunker_config)

    # 处理所有书籍
    all_chunks = []
    stats = {
        'total_books': len(books),
        'success': 0,
        'failed': 0,
        'total_chunks': 0
    }

    print("📖 开始处理书籍...")
    print("-" * 40)

    for i, book_path in enumerate(books, 1):
        print(f"[{i}/{len(books)}] ", end="")
        try:
            chunks = await process_book(book_path, chunker)
            all_chunks.extend(chunks)
            stats['success'] += 1
            stats['total_chunks'] += len(chunks)
        except Exception as e:
            print(f"    ❌ 失败: {e}")
            stats['failed'] += 1

    print("-" * 40)
    print()

    # 存入向量库
    if all_chunks:
        print(f"💾 存入向量库 ({len(all_chunks)} 个分块)...")
        added = await vector_store.add_documents(all_chunks)
        print(f"   ✅ 成功添加 {added} 个文档")
    else:
        print("⚠️ 没有生成任何分块")

    # 获取最终文档数
    after_count = vector_store.collection.count()
    added_count = after_count - before_count

    # 输出统计
    print()
    print("=" * 60)
    print("处理完成!")
    print("=" * 60)
    print(f"📊 统计:")
    print(f"   - 处理书籍: {stats['success']}/{stats['total_books']}")
    print(f"   - 失败: {stats['failed']}")
    print(f"   - 生成分块: {stats['total_chunks']}")
    print(f"   - 新增文档: {added_count}")
    print(f"   - 向量库总文档数: {after_count}")
    print("=" * 60)


async def clear_and_rebuild():
    """清空并重建知识库"""
    print("⚠️ 即将清空现有知识库并重建...")
    confirm = input("确认继续? (y/N): ")
    if confirm.lower() != 'y':
        print("已取消")
        return

    vector_store = get_vector_store()
    await vector_store.initialize()
    await vector_store.clear()

    await build_knowledge_base()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="构建古籍知识库")
    parser.add_argument('--rebuild', action='store_true', help='清空并重建知识库')
    args = parser.parse_args()

    if args.rebuild:
        asyncio.run(clear_and_rebuild())
    else:
        asyncio.run(build_knowledge_base())
