#!/usr/bin/env python3
"""
知识库重建脚本
使用智谱 AI Embedding-3 重新生成所有嵌入
"""
import os
import sys
import asyncio
from pathlib import Path

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from docx import Document
from app.core.config import settings
from app.services.embedding import get_embedding_service
from app.services.vector_store import get_vector_store
from app.services.bm25_retriever import get_bm25_retriever


def read_docx(file_path: str) -> str:
    """读取 docx 文件内容"""
    try:
        doc = Document(file_path)
        text_parts = []
        for para in doc.paragraphs:
            if para.text.strip():
                text_parts.append(para.text.strip())
        return "\n".join(text_parts)
    except Exception as e:
        print(f"  [ERROR] 读取失败: {e}")
        return ""


def split_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list:
    """将文本分割成块"""
    if not text:
        return []

    chunks = []
    start = 0
    text_len = len(text)

    while start < text_len:
        end = start + chunk_size
        chunk = text[start:end]

        # 尝试在句子边界分割
        if end < text_len:
            last_period = chunk.rfind('。')
            last_newline = chunk.rfind('\n')
            split_point = max(last_period, last_newline)
            if split_point > chunk_size // 2:
                chunk = text[start:start + split_point + 1]
                end = start + split_point + 1

        chunks.append(chunk.strip())
        start = end - overlap if end < text_len else text_len

    return [c for c in chunks if c]


async def process_file(file_path: str, embedding_service, vector_store, all_chunks: list) -> int:
    """处理单个文件"""
    file_name = os.path.basename(file_path)
    print(f"  处理: {file_name}")

    # 读取文件
    text = read_docx(file_path)
    if not text:
        return 0

    # 分块
    chunks = split_text(text, settings.RAG_CHUNK_SIZE, settings.RAG_CHUNK_OVERLAP)
    print(f"    分块数: {len(chunks)}")

    if not chunks:
        return 0

    # 生成嵌入
    try:
        embeddings = await embedding_service.embed_texts_async(chunks)
        print(f"    嵌入维度: {len(embeddings[0])}")
    except Exception as e:
        print(f"    [ERROR] 嵌入生成失败: {e}")
        return 0

    # 准备存储
    chunks_to_store = []
    for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
        chunks_to_store.append({
            'text': chunk,
            'embedding': embedding,
            'source_file': file_path,
            'metadata': {
                'chunk_index': i,
                'total_chunks': len(chunks)
            }
        })

    # 存储到向量库
    added = await vector_store.add_documents(chunks_to_store)

    # 收集用于 BM25 索引
    for chunk in chunks_to_store:
        all_chunks.append(chunk)

    print(f"    已存储: {added} 条")
    return added


async def rebuild_knowledge_base():
    """重建知识库"""
    print("=" * 60)
    print("知识库重建 - 使用智谱 AI Embedding-3")
    print("=" * 60)

    # 初始化服务
    print("\n[1/5] 初始化服务...")
    embedding_service = get_embedding_service()
    vector_store = get_vector_store()
    bm25_retriever = get_bm25_retriever()
    await vector_store.initialize()
    print(f"  嵌入模型: {settings.ZHIPU_EMBEDDING_MODEL}")
    print(f"  向量库: {settings.VECTOR_DB_PATH}")

    # 查找所有文档
    print("\n[2/5] 扫描知识库...")
    knowledge_path = Path(settings.KNOWLEDGE_BASE_PATH)
    docx_files = list(knowledge_path.rglob("*.docx"))
    print(f"  找到 {len(docx_files)} 个 docx 文件")

    if not docx_files:
        print("  [ERROR] 没有找到文档！")
        return

    # 收集所有 chunks 用于 BM25
    all_chunks = []

    # 处理每个文件
    print("\n[3/5] 处理文档...")
    total_chunks = 0
    for i, file_path in enumerate(docx_files, 1):
        print(f"\n  [{i}/{len(docx_files)}] {file_path.name}")
        added = await process_file(str(file_path), embedding_service, vector_store, all_chunks)
        total_chunks += added

    # 构建 BM25 索引
    print("\n[4/5] 构建 BM25 索引...")
    if all_chunks:
        await bm25_retriever.build_index_from_chunks(all_chunks)
        print(f"  BM25 索引构建完成: {len(all_chunks)} 条文档")

    # 完成
    print("\n[5/5] 完成!")
    print(f"  处理文件: {len(docx_files)}")
    print(f"  总块数: {total_chunks}")

    # 验证
    stats = await vector_store.get_stats()
    print(f"  向量库统计: {stats}")

    bm25_stats = await bm25_retriever.get_stats()
    print(f"  BM25 统计: {bm25_stats}")

    print("\n" + "=" * 60)
    print("知识库重建完成!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(rebuild_knowledge_base())
