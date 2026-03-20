# RAG 系统优化方案 v3.0

> 本文档基于 2025-2026 年最新 RAG 最佳实践调研制定

---

## 一、当前系统状态

### 1.1 已完成

| 模块 | 状态 | 说明 |
|------|------|------|
| JWT 认证系统 | ✅ 完成 | 登录/注册/Token 刷新 |
| 智谱 AI 嵌入 | ✅ 完成 | Embedding-3 (2048维) |
| ChromaDB 向量库 | ✅ 完成 | 45文档/280块 |
| FastAPI 后端 | ✅ 完成 | 端口 8001 |
| DeepSeek LLM | ✅ 完成 | deepseek-chat |

### 1.2 待优化（按优先级）

| 优先级 | 模块 | 预期提升 |
|--------|------|----------|
| **P0** | 递归语义切分 | +15% 召回率 |
| **P0** | Rerank 重排序 | +20% 精度 |
| **P1** | 混合检索 (BM25+向量) | +10% 召回率 |
| **P1** | 查询改写 | +10% 准确率 |
| **P2** | HyDE 假设文档 | +5-10% |
| **P2** | RAGAS 评估体系 | 可量化改进 |

---

## 二、优化架构设计

```
┌─────────────────────────────────────────────────────────────────┐
│                    RAG 系统优化架构 v3.0                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  📥 离线阶段 - 知识库构建                                         │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ 1. 文档加载 → 2. 递归语义切分 → 3. 嵌入生成 → 4. 向量存储  │   │
│  │     ↓              ↓                ↓              ↓      │   │
│  │  多格式支持    LlamaIndex       智谱API       ChromaDB     │   │
│  │  docx/pdf      SemanticSplitter  Embedding-3  +BM25索引    │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
│  🔍 在线阶段 - 检索增强                                          │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ 用户查询                                                  │   │
│  │     ↓                                                    │   │
│  │ 1. 查询改写 ──→ 2. 多路召回 ──→ 3. 结果融合              │   │
│  │    ├─ HyDE生成假设文档     ├─ 向量检索      ├─ RRF融合   │   │
│  │    ├─ 查询扩展            ├─ BM25检索      └─ Top-20    │   │
│  │    └─ 子问题分解          └─ 关键词检索                   │   │
│  │                              ↓                           │   │
│  │                          4. Rerank重排序                 │   │
│  │                             BGE-Reranker                 │   │
│  │                              ↓                           │   │
│  │                          Top-5 精选                      │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
│  🤖 生成阶段                                                     │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ 精选文档 + 优化Prompt → DeepSeek Chat → 带引用的回答      │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
│  📊 评估阶段                                                     │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ RAGAS 指标: Faithfulness | Answer Relevancy | Context   │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 三、P0 优化详细方案

### 3.1 递归语义切分

**当前问题**：使用固定字符数切分，破坏语义完整性

**优化方案**：使用 LlamaIndex SemanticSplitterNodeParser

```python
# 安装依赖
pip install llama-index llama-index-core

# 实现代码
from llama_index.core.node_parser import SemanticSplitterNodeParser
from llama_index.embeddings.openai import OpenAIEmbedding

# 使用智谱 AI 嵌入
embed_model = OpenAIEmbedding(
    model="embedding-3",
    api_key="your-zhipu-api-key",
    api_base="https://open.bigmodel.cn/api/paas/v4"
)

splitter = SemanticSplitterNodeParser(
    buffer_size=1,  # 句子缓冲
    breakpoint_percentile_threshold=95,  # 断点阈值
    embed_model=embed_model
)

# 切分文档
nodes = splitter.get_nodes_from_documents(documents)
```

**推荐参数**：
| 参数 | 推荐值 | 说明 |
|------|--------|------|
| buffer_size | 1-3 | 句子缓冲数量 |
| breakpoint_percentile_threshold | 90-95 | 语义断点阈值 |
| 最大块大小 | 512 tokens | 超过则递归切分 |
| 最小块大小 | 100 tokens | 过小则合并 |

### 3.2 Rerank 重排序

**当前问题**：仅使用向量相似度排序，精度不足

**优化方案**：添加 BGE-Reranker 重排序层

```python
# 安装依赖
pip install sentence-transformers FlagEmbedding

# 实现代码
from FlagEmbedding import FlagReranker

# 初始化重排序器
reranker = FlagReranker(
    'BAAI/bge-reranker-base',
    use_fp16=True  # GPU 加速
)

# 重排序
def rerank_documents(query: str, documents: list, top_k: int = 5):
    pairs = [[query, doc['text']] for doc in documents]
    scores = reranker.compute_score(pairs, normalize=True)

    # 按分数排序
    ranked = sorted(zip(documents, scores), key=lambda x: x[1], reverse=True)
    return [doc for doc, score in ranked[:top_k]]
```

**模型选择**：
| 模型 | 大小 | 速度 | 中文效果 |
|------|------|------|----------|
| bge-reranker-base | ~400MB | 快 | ⭐⭐⭐⭐ |
| bge-reranker-large | ~1.3GB | 中 | ⭐⭐⭐⭐⭐ |
| bge-reranker-v2-m3 | ~600MB | 中 | ⭐⭐⭐⭐⭐ |

---

## 四、P1 优化详细方案

### 4.1 混合检索 (BM25 + 向量)

**原理**：结合关键词匹配和语义检索

```python
# 安装依赖
pip install rank-bm25 jieba

# BM25 检索器
from rank_bm25 import BM25Okapi
import jieba

class HybridRetriever:
    def __init__(self, documents: list, vector_store):
        self.vector_store = vector_store
        # 分词
        tokenized = [list(jieba.cut(doc)) for doc in documents]
        self.bm25 = BM25Okapi(tokenized)
        self.documents = documents

    def search(self, query: str, top_k: int = 20):
        # 1. BM25 检索
        bm25_scores = self.bm25.get_scores(list(jieba.cut(query)))

        # 2. 向量检索
        vector_results = self.vector_store.search(query, top_k=top_k)

        # 3. RRF 融合
        return self._rrf_fusion(bm25_scores, vector_results, top_k)

    def _rrf_fusion(self, bm25_scores, vector_results, k=60):
        """倒数排序融合 (Reciprocal Rank Fusion)"""
        scores = {}
        for i, (doc, score) in enumerate(vector_results):
            scores[doc['id']] = scores.get(doc['id'], 0) + 1/(k + i + 1)

        # 融合 BM25 排名
        ranked_bm25 = sorted(enumerate(bm25_scores), key=lambda x: x[1], reverse=True)
        for i, (idx, score) in enumerate(ranked_bm25[:20]):
            doc_id = self.documents[idx]['id']
            scores[doc_id] = scores.get(doc_id, 0) + 1/(k + i + 1)

        return sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_k]
```

### 4.2 查询改写

**原理**：使用 LLM 优化用户查询

```python
QUERY_REWRITE_PROMPT = """你是一个查询优化专家。
用户原始查询可能表达不清，请将其改写为更清晰、更适合检索的形式。

原始查询: {query}

请提供:
1. 改写后的查询（更清晰）
2. 3个相关关键词
3. 可能的同义表达

以JSON格式返回。
"""

async def rewrite_query(query: str, llm_client) -> dict:
    response = llm_client.chat.completions.create(
        model="deepseek-chat",
        messages=[{"role": "user", "content": QUERY_REWRITE_PROMPT.format(query=query)}]
    )
    return json.loads(response.choices[0].message.content)
```

---

## 五、P2 优化详细方案

### 5.1 HyDE (假设文档嵌入)

```python
HYDE_PROMPT = """请针对用户问题，生成一段可能包含答案的假设性文档内容。
不需要真正准确，只需要语义相关即可。

用户问题: {query}

假设文档:"""

async def hyde_retrieve(query: str, llm_client, vector_store):
    # 1. 生成假设文档
    hypo_doc = llm_client.chat.completions.create(
        model="deepseek-chat",
        messages=[{"role": "user", "content": HYDE_PROMPT.format(query=query)}]
    ).choices[0].message.content

    # 2. 用假设文档检索
    results = await vector_store.search(hypo_doc)
    return results
```

### 5.2 RAGAS 评估体系

```python
# 安装依赖
pip install ragas

from ragas import evaluate
from ragas.metrics import (
    faithfulness,
    answer_relevancy,
    context_precision,
    context_recall
)

# 评估
results = evaluate(
    dataset,
    metrics=[
        faithfulness,
        answer_relevancy,
        context_precision,
        context_recall
    ]
)
```

---

## 六、文件修改清单

### 需要修改的文件

| 文件路径 | 修改内容 |
|----------|----------|
| `backend/app/services/document_processor.py` | 添加递归语义切分 |
| `backend/app/services/retriever.py` | 新建：混合检索服务 |
| `backend/app/services/reranker.py` | 新建：重排序服务 |
| `backend/app/services/rag_pipeline.py` | 集成新检索流程 |
| `backend/app/services/query_optimizer.py` | 新建：查询优化服务 |
| `backend/requirements.txt` | 添加新依赖 |
| `backend/rebuild_knowledge.py` | 使用新切分策略重建 |

### 新增依赖

```txt
# requirements.txt 新增
llama-index-core>=0.10.0
llama-index-embeddings-openai>=0.1.0
FlagEmbedding>=1.2.0
rank-bm25>=0.2.2
jieba>=0.42.1
ragas>=0.1.0
```

---

## 七、预期效果

| 指标 | 当前 | 优化后 | 提升 |
|------|------|--------|------|
| 召回率 (Recall@10) | ~60% | ~85% | +25% |
| 精度 (Precision@5) | ~50% | ~75% | +25% |
| 答案相关性 | ~70% | ~90% | +20% |
| 响应时间 | 2-3s | 3-4s | -1s |

---

## 八、参考资料

1. [递归语义切分论文](https://aclanthology.org/2025.icnlsp-1.15.pdf)
2. [LlamaIndex 语义切分](https://zhuanlan.zhihu.com/p/679887303)
3. [BGE-Reranker](https://huggingface.co/BAAI/bge-reranker-base)
4. [混合检索最佳实践](https://blog.csdn.net/Python_0011/article/details/146035655)
5. [RAGAS 评估框架](https://docs.ragas.io/)
6. [HyDE 论文](https://arxiv.org/abs/2212.10496)
