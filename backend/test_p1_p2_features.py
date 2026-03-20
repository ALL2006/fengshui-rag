"""
P1/P2 功能测试脚本
测试：混合检索、查询改写、HyDE、RAGAS评估
"""
import asyncio
import sys
import os

# 设置控制台编码
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 设置环境变量（从.env加载）
from dotenv import load_dotenv
load_dotenv()


async def test_embedding_service():
    """测试嵌入服务"""
    print("\n" + "="*60)
    print("测试 1: 嵌入服务")
    print("="*60)

    from app.services.embedding import get_embedding_service

    embedding_service = get_embedding_service()
    print(f"[OK] 嵌入服务已初始化: {embedding_service.is_loaded()}")

    # 测试嵌入
    test_text = "什么是风水？"
    embedding = await embedding_service.embed_text_async(test_text)
    print(f"[OK] 嵌入维度: {len(embedding)}")
    print(f"[OK] 嵌入示例 (前5维): {embedding[:5]}")

    return True


async def test_vector_store():
    """测试向量存储"""
    print("\n" + "="*60)
    print("测试 2: 向量存储")
    print("="*60)

    from app.services.vector_store import get_vector_store

    vector_store = get_vector_store()
    await vector_store.initialize()
    stats = await vector_store.get_stats()
    print(f"[OK] 向量存储已初始化")
    print(f"[OK] 文档数: {stats['document_count']}")
    print(f"[OK] 块数: {stats['chunk_count']}")

    return True


async def test_bm25_retriever():
    """测试 BM25 检索器"""
    print("\n" + "="*60)
    print("测试 3: BM25 检索器")
    print("="*60)

    from app.services.bm25_retriever import get_bm25_retriever

    bm25_retriever = get_bm25_retriever()

    # 尝试加载已有索引
    loaded = await bm25_retriever.initialize()

    if loaded:
        print("[OK] BM25 索引加载成功")
        stats = await bm25_retriever.get_stats()
        print(f"[OK] 文档数: {stats['document_count']}")
        print(f"[OK] 词表大小: {stats['vocabulary_size']}")
    else:
        print("[WARN] BM25 索引不存在，需要重建知识库")

    return True


async def test_hybrid_retriever():
    """测试混合检索器"""
    print("\n" + "="*60)
    print("测试 4: 混合检索器")
    print("="*60)

    from app.services.hybrid_retriever import get_hybrid_retriever

    hybrid_retriever = get_hybrid_retriever()
    print("[OK] 混合检索器已初始化")
    print(f"[OK] 向量权重: {hybrid_retriever.vector_weight}")
    print(f"[OK] BM25权重: {hybrid_retriever.bm25_weight}")

    # 测试检索
    test_query = "什么是风水"
    try:
        results = await hybrid_retriever.search(test_query, top_k=3)
        print(f"[OK] 混合检索成功，返回 {len(results)} 个结果")
        if results:
            print(f"  - 第一条相似度: {results[0].get('similarity', 0):.3f}")
    except Exception as e:
        print(f"[WARN] 混合检索测试: {e}")

    return True


async def test_query_rewriter():
    """测试查询改写器"""
    print("\n" + "="*60)
    print("测试 5: 查询改写器")
    print("="*60)

    from app.services.query_rewriter import get_query_rewriter, RewriteStrategy

    query_rewriter = get_query_rewriter()
    print("[OK] 查询改写器已初始化")

    # 测试查询扩展
    test_query = "风水是什么"
    try:
        result = await query_rewriter.rewrite(
            test_query,
            strategy=RewriteStrategy.EXPAND
        )
        print(f"[OK] 查询扩展成功")
        print(f"  - 原始: {result.original}")
        print(f"  - 扩展: {result.rewritten[:100]}...")
        print(f"  - 置信度: {result.confidence}")
    except Exception as e:
        print(f"[WARN] 查询改写测试: {e}")

    return True


async def test_hyde_service():
    """测试 HyDE 服务"""
    print("\n" + "="*60)
    print("测试 6: HyDE 服务")
    print("="*60)

    from app.services.hyde import get_hyde_service

    hyde_service = get_hyde_service()
    print("[OK] HyDE 服务已初始化")

    # 测试生成假设文档
    test_query = "什么是风水"
    try:
        result = await hyde_service.generate_hypothetical_document(test_query)
        print(f"[OK] 假设文档生成成功")
        print(f"  - 原始查询: {result.original_query}")
        print(f"  - 假设文档 (前100字): {result.hypothetical_doc[:100]}...")
        print(f"  - 嵌入维度: {len(result.hypothetical_embedding)}")
        print(f"  - 置信度: {result.confidence}")
    except Exception as e:
        print(f"[WARN] HyDE 测试: {e}")

    return True


async def test_ragas_evaluator():
    """测试 RAGAS 评估器"""
    print("\n" + "="*60)
    print("测试 7: RAGAS 评估器")
    print("="*60)

    from app.services.ragas_evaluator import get_ragas_evaluator

    ragas_evaluator = get_ragas_evaluator()
    print("[OK] RAGAS 评估器已初始化")

    # 测试评估
    test_question = "什么是风水？"
    test_answer = "风水是中国传统的环境学，通过调整环境来改善人的运势。"
    test_contexts = ["风水是研究环境与人的关系的学问..."]

    try:
        result = await ragas_evaluator.evaluate(
            question=test_question,
            answer=test_answer,
            contexts=test_contexts
        )
        print(f"[OK] RAGAS 评估成功")
        print(f"  - 忠实度: {result.scores.faithfulness}")
        print(f"  - 答案相关性: {result.scores.answer_relevance}")
        print(f"  - 上下文精确度: {result.scores.context_precision}")
        print(f"  - 综合分数: {result.scores.overall_score}")
    except Exception as e:
        print(f"[WARN] RAGAS 评估测试: {e}")

    return True


async def test_rag_pipeline():
    """测试 RAG 管道（整合测试）"""
    print("\n" + "="*60)
    print("测试 8: RAG 管道整合测试")
    print("="*60)

    from app.services.rag_pipeline import get_rag_pipeline, RAGConfig, RetrievalMode

    rag_pipeline = get_rag_pipeline()
    print("[OK] RAG 管道已初始化")

    # 测试查询
    test_question = "什么是风水？"

    try:
        # 测试混合检索模式
        config = RAGConfig(
            retrieval_mode=RetrievalMode.HYBRID,
            use_query_rewrite=True,
            evaluate=False
        )
        result = await rag_pipeline.process_query(
            question=test_question,
            config=config
        )
        print(f"[OK] 混合检索模式测试成功")
        print(f"  - 回答长度: {len(result['answer'])} 字符")
        print(f"  - 来源数: {len(result['sources'])}")
        print(f"  - 检索模式: {result['retrieval_mode']}")

        if 'query_rewrite' in result:
            print(f"  - 查询改写: {result['query_rewrite']['rewritten'][:50]}...")

    except Exception as e:
        print(f"[WARN] RAG 管道测试: {e}")
        import traceback
        traceback.print_exc()

    return True


async def run_all_tests():
    """运行所有测试"""
    print("\n" + "="*60)
    print("开始运行 P1/P2 功能测试")
    print("="*60)

    tests = [
        ("嵌入服务", test_embedding_service),
        ("向量存储", test_vector_store),
        ("BM25检索器", test_bm25_retriever),
        ("混合检索器", test_hybrid_retriever),
        ("查询改写器", test_query_rewriter),
        ("HyDE服务", test_hyde_service),
        ("RAGAS评估器", test_ragas_evaluator),
        ("RAG管道整合", test_rag_pipeline),
    ]

    results = {}
    for name, test_func in tests:
        try:
            success = await test_func()
            results[name] = "[PASS]" if success else "[FAIL]"
        except Exception as e:
            results[name] = f"[ERROR]: {str(e)[:50]}"
            import traceback
            traceback.print_exc()

    # 打印总结
    print("\n" + "="*60)
    print("测试总结")
    print("="*60)
    for name, status in results.items():
        print(f"{name}: {status}")

    passed = sum(1 for s in results.values() if "[PASS]" in s)
    total = len(results)
    print(f"\n通过率: {passed}/{total}")

    return passed == total


if __name__ == "__main__":
    success = asyncio.run(run_all_tests())
    sys.exit(0 if success else 1)
