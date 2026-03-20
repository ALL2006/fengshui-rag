"""
测试BGE-M3嵌入服务
"""
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 添加项目路径到sys.path
project_root = Path(__file__).parent
sys.path.append(str(project_root))

from app.services.embedding import EmbeddingService

def test_embedding():
    """测试嵌入服务"""
    print("测试BGE-M3嵌入服务...")

    # 初始化服务
    embedding_service = EmbeddingService()
    embedding_service.load_model()

    # 测试文本
    test_texts = [
        "什么是风水？",
        "风水学的核心概念是什么？",
        "如何选择住宅的风水位置？",
        "八宅风水的基本原理",
        "玄空飞星的计算方法"
    ]

    print("\n1. 测试单文本嵌入...")
    single_embedding = embedding_service.embed_text("风水是中国传统文化的重要组成部分")
    print(f"   - 嵌入维度: {len(single_embedding)}")
    print(f"   - 前5个值: {single_embedding[:5]}")

    print("\n2. 测试批量文本嵌入...")
    embeddings = embedding_service.embed_texts(test_texts)
    print(f"   - 文本数量: {len(embeddings)}")
    print(f"   - 每个嵌入维度: {len(embeddings[0])}")

    print("\n3. 测试相似度计算...")
    query = "如何改善家居风水"
    query_embedding = embedding_service.embed_text(query)
    similarities = embedding_service.compute_similarity(query_embedding, embeddings)

    print(f"   - 查询: {query}")
    print(f"   - 相似度得分:")
    for i, (text, sim) in enumerate(zip(test_texts, similarities)):
        print(f"     {i+1}. {text[:30]}...: {sim:.4f}")

    print("\n✅ BGE-M3模型测试成功！")
    return True

if __name__ == "__main__":
    try:
        test_embedding()
    except Exception as e:
        print(f"\n❌ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)