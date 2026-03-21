"""
RAG 管道服务 - 增强版
整合：混合检索、查询改写、HyDE、RAGAS评估
"""
import os
import asyncio
from typing import List, Dict, Any, AsyncGenerator, Optional
from enum import Enum
from dataclasses import dataclass

from openai import OpenAI

from app.core.config import settings
from app.core.exceptions import LLMError, EmbeddingError, VectorStoreError
from app.core.logger import get_logger
from app.services.embedding import get_embedding_service, EmbeddingService
from app.services.vector_store import get_vector_store, VectorStore
from app.services.bm25_retriever import get_bm25_retriever, BM25Retriever
from app.services.hybrid_retriever import get_hybrid_retriever, HybridRetriever
from app.services.query_rewriter import get_query_rewriter, QueryRewriter, RewriteStrategy
from app.services.hyde import get_hyde_service, HyDEService
from app.services.ragas_evaluator import get_ragas_evaluator, RAGASEvaluator
from app.services.reranker import get_reranker, rerank_documents

logger = get_logger(__name__)


class RetrievalMode(Enum):
    """检索模式"""
    VECTOR_ONLY = "vector_only"      # 仅向量检索
    BM25_ONLY = "bm25_only"          # 仅BM25检索
    HYBRID = "hybrid"                # 混合检索（默认）
    HYDE = "hyde"                    # HyDE增强检索


@dataclass
class RAGConfig:
    """RAG配置"""
    retrieval_mode: RetrievalMode = RetrievalMode.HYBRID
    use_query_rewrite: bool = True
    rewrite_strategy: RewriteStrategy = RewriteStrategy.EXPAND
    use_hyde: bool = False
    hyde_alpha: float = 0.5
    evaluate: bool = False
    top_k: int = None
    # Rerank 配置
    use_rerank: bool = None  # None 表示使用全局配置
    rerank_top_n: int = None  # None 表示使用全局配置


class RAGPipeline:
    """RAG (检索增强生成) 管道 - 增强版"""

    _instance: Optional["RAGPipeline"] = None

    def __new__(cls):
        """单例模式"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        # 基础服务
        self.embedding_service = get_embedding_service()
        self.vector_store = get_vector_store()

        # 增强服务
        self.bm25_retriever = get_bm25_retriever()
        self.hybrid_retriever = get_hybrid_retriever()
        self.query_rewriter = get_query_rewriter()
        self.hyde_service = get_hyde_service()
        self.ragas_evaluator = get_ragas_evaluator()
        self.reranker = get_reranker()  # Reranker 服务

        # LLM客户端
        self.llm_client = OpenAI(
            api_key=settings.DEEPSEEK_API_KEY,
            base_url=settings.DEEPSEEK_API_BASE
        )
        self.model = settings.DEEPSEEK_MODEL

        # 默认配置
        self.default_config = RAGConfig(
            retrieval_mode=RetrievalMode.HYBRID,
            use_query_rewrite=True,
            rewrite_strategy=RewriteStrategy.EXPAND,
            use_hyde=False,
            evaluate=False,
            use_rerank=settings.RERANK_ENABLED,
            rerank_top_n=settings.RERANK_TOP_N
        )

        self._initialized = True
        logger.info("RAG Pipeline 增强版初始化完成")

    async def process_query(
        self,
        question: str,
        history: List[Dict[str, str]] = None,
        config: RAGConfig = None
    ) -> Dict[str, Any]:
        """
        处理用户查询 - 增强版

        Args:
            question: 用户问题
            history: 对话历史
            config: RAG配置

        Returns:
            包含回答和来源的字典
        """
        config = config or self.default_config
        top_k = config.top_k or settings.RAG_TOP_K

        # 1. 查询改写（可选）
        processed_query = question
        rewrite_info = None
        if config.use_query_rewrite:
            try:
                rewrite_result = await self.query_rewriter.rewrite(
                    question,
                    strategy=config.rewrite_strategy,
                    history=history
                )
                processed_query = rewrite_result.rewritten
                rewrite_info = {
                    "original": question,
                    "rewritten": processed_query,
                    "strategy": config.rewrite_strategy.value,
                    "sub_queries": rewrite_result.sub_queries
                }
                logger.info(f"查询改写: {question} -> {processed_query}")
            except Exception as e:
                logger.warning(f"查询改写失败，使用原始查询: {e}")
                processed_query = question

        # 2. 检索相关文档
        search_results = await self._retrieve(
            query=processed_query,
            mode=config.retrieval_mode,
            top_k=top_k,
            use_hyde=config.use_hyde,
            hyde_alpha=config.hyde_alpha,
            use_rerank=config.use_rerank,
            rerank_top_n=config.rerank_top_n
        )

        # 3. 构建上下文
        context = self._build_context(search_results)

        # 4. 生成响应
        try:
            response = await self._generate_response(
                question=question,
                context=context,
                history=history or []
            )
        except Exception as e:
            raise LLMError(f"生成响应失败: {str(e)}")

        # 5. 格式化来源
        sources = self._format_sources(search_results)

        # 6. RAGAS评估（可选）
        evaluation_result = None
        if config.evaluate:
            try:
                contexts = [r.get('document', '') for r in search_results]
                eval_result = await self.ragas_evaluator.evaluate(
                    question=question,
                    answer=response,
                    contexts=contexts
                )
                evaluation_result = {
                    "faithfulness": eval_result.scores.faithfulness,
                    "answer_relevance": eval_result.scores.answer_relevance,
                    "context_precision": eval_result.scores.context_precision,
                    "overall_score": eval_result.scores.overall_score
                }
            except Exception as e:
                logger.warning(f"RAGAS评估失败: {e}")

        # 构建结果
        result = {
            "success": True,
            "answer": response,
            "sources": sources,
            "context_used": bool(context),
            "retrieval_mode": config.retrieval_mode.value
        }

        # 添加可选信息
        if rewrite_info:
            result["query_rewrite"] = rewrite_info
        if evaluation_result:
            result["evaluation"] = evaluation_result

        return result

    async def _retrieve(
        self,
        query: str,
        mode: RetrievalMode,
        top_k: int,
        use_hyde: bool = False,
        hyde_alpha: float = 0.5,
        use_rerank: bool = None,
        rerank_top_n: int = None
    ) -> List[Dict[str, Any]]:
        """检索相关文档"""
        try:
            if mode == RetrievalMode.HYBRID:
                # 混合检索
                results = await self.hybrid_retriever.search(query, top_k)

            elif mode == RetrievalMode.BM25_ONLY:
                # 仅BM25检索
                results = await self.bm25_retriever.search(query, top_k)

            elif mode == RetrievalMode.HYDE:
                # HyDE增强检索
                hyde_embedding = await self.hyde_service.get_hyde_embedding(query)
                results = await self.vector_store.search(hyde_embedding, top_k)

            elif mode == RetrievalMode.VECTOR_ONLY:
                # 仅向量检索
                query_embedding = await self.embedding_service.embed_text_async(query)
                results = await self.vector_store.search(query_embedding, top_k)

            else:
                # 默认：混合检索
                results = await self.hybrid_retriever.search(query, top_k)

            logger.info(f"检索完成: 模式={mode.value}, 结果数={len(results)}")

            # Rerank 重排序
            should_rerank = use_rerank if use_rerank is not None else settings.RERANK_ENABLED
            if should_rerank and self.reranker and results:
                rerank_n = rerank_top_n or settings.RERANK_TOP_N
                # 检索更多文档用于重排序
                if len(results) > rerank_n:
                    results = await rerank_documents(query, results, rerank_n)
                    logger.info(f"Rerank 完成: 结果数={len(results)}")

            return results

        except Exception as e:
            logger.error(f"检索失败: {e}")
            # 回退到向量检索
            try:
                query_embedding = await self.embedding_service.embed_text_async(query)
                return await self.vector_store.search(query_embedding, top_k)
            except Exception as e2:
                raise VectorStoreError(f"检索文档失败: {str(e2)}")

    async def process_query_stream(
        self,
        question: str,
        history: List[Dict[str, str]] = None,
        config: RAGConfig = None
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """流式处理查询"""
        config = config or self.default_config

        # 1. 查询改写
        processed_query = question
        if config.use_query_rewrite:
            try:
                rewrite_result = await self.query_rewriter.rewrite(
                    question,
                    strategy=config.rewrite_strategy,
                    history=history
                )
                processed_query = rewrite_result.rewritten
                yield {
                    "type": "query_rewrite",
                    "content": {"original": question, "rewritten": processed_query},
                    "sources": None,
                    "finished": False
                }
            except Exception as e:
                logger.warning(f"查询改写失败: {e}")

        # 2. 检索
        try:
            search_results = await self._retrieve(
                query=processed_query,
                mode=config.retrieval_mode,
                top_k=config.top_k or settings.RAG_TOP_K,
                use_hyde=config.use_hyde,
                hyde_alpha=config.hyde_alpha,
                use_rerank=config.use_rerank,
                rerank_top_n=config.rerank_top_n
            )
        except Exception as e:
            yield {
                "type": "error",
                "content": f"检索失败: {str(e)}",
                "sources": None,
                "finished": True
            }
            return

        # 3. 构建上下文和提示
        context = self._build_context(search_results)
        prompt = self._build_prompt(question, context, history or [])

        # 4. 流式生成响应
        try:
            response = self.llm_client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                stream=True,
                temperature=0.7,
                max_tokens=2000
            )

            for chunk in response:
                if chunk.choices[0].delta.content:
                    content = chunk.choices[0].delta.content
                    yield {
                        "type": "content",
                        "content": content,
                        "sources": None,
                        "finished": False
                    }

            # 5. 发送来源信息
            sources = self._format_sources(search_results)
            yield {
                "type": "sources",
                "content": None,
                "sources": sources,
                "finished": True
            }

        except Exception as e:
            yield {
                "type": "error",
                "content": f"响应生成失败: {str(e)}",
                "sources": None,
                "finished": True
            }

    def _build_context(self, search_results: List[Dict[str, Any]]) -> str:
        """从搜索结果构建上下文"""
        context_parts = []

        for i, result in enumerate(search_results, 1):
            doc = result.get('document', '')
            metadata = result.get('metadata', {})
            source = metadata.get('source_file', '未知来源')
            similarity = result.get('similarity', 0)

            # 只包含高相关度文档
            if similarity > settings.RAG_SIMILARITY_THRESHOLD:
                context_parts.append(
                    f"[来源 {i}]: {doc}\n"
                    f"(来源文件: {os.path.basename(source)}, 相似度: {similarity:.2f})\n"
                )

        return "\n".join(context_parts)

    def _build_prompt(
        self,
        question: str,
        context: str,
        history: List[Dict[str, str]]
    ) -> str:
        """构建 LLM 提示"""
        history_text = ""
        if history:
            history_text = "\n对话历史:\n"
            for msg in history[-5:]:
                role = "用户" if msg.get('role') == 'user' else "助手"
                history_text += f"{role}: {msg.get('content', '')}\n"
            history_text += "\n"

        system_prompt = """你是一位专业的风水大师，拥有深厚的风水理论知识和实践经验。

你的任务是基于提供的风水知识资料，准确回答用户的问题。

回答要求：
1. 专业准确：基于风水理论，使用专业术语
2. 清晰易懂：对复杂概念进行解释
3. 实用性强：提供实用的建议和方法
4. 引用来源：明确指出知识的来源

如果问题超出知识范围，请诚实地说明，并尽可能提供相关的风水知识。"""

        if context:
            prompt = f"""{system_prompt}

{history_text}相关知识：
{context}

用户问题：{question}

请基于以上风水知识，专业地回答用户的问题。回答要准确、清晰、实用。"""
        else:
            prompt = f"""{system_prompt}

{history_text}用户问题：{question}

请基于您的风水知识，专业地回答用户的问题。回答要准确、清晰、实用。"""

        return prompt

    async def _generate_response(
        self,
        question: str,
        context: str,
        history: List[Dict[str, str]]
    ) -> str:
        """生成响应（非流式）"""
        prompt = self._build_prompt(question, context, history)

        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            self._call_llm,
            prompt
        )

        return response

    def _call_llm(self, prompt: str) -> str:
        """同步调用 LLM"""
        response = self.llm_client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=2000
        )
        return response.choices[0].message.content

    def _format_sources(self, search_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """格式化来源信息"""
        sources = []

        for result in search_results:
            metadata = result.get('metadata', {})
            file_path = metadata.get('source_file', '未知')
            file_name = os.path.basename(file_path)
            section = metadata.get('section_title', file_name)

            source_info = {
                "title": section,
                "file": file_name,
                "similarity": round(result.get('similarity', 0), 3)
            }

            # 添加BM25分数（如果有）
            if 'bm25_score' in result:
                source_info["bm25_score"] = round(result.get('bm25_score', 0), 3)

            sources.append(source_info)

        return sources

    # ==================== 高级功能 ====================

    async def multi_query_search(
        self,
        question: str,
        n_queries: int = 3,
        top_k: int = None
    ) -> Dict[str, Any]:
        """
        多查询检索：生成多个查询变体并合并结果

        Args:
            question: 原始问题
            n_queries: 查询变体数量
            top_k: 每个查询返回的结果数

        Returns:
            合并后的结果
        """
        top_k = top_k or settings.RAG_TOP_K

        # 生成多个查询
        rewrite_result = await self.query_rewriter.rewrite(
            question,
            strategy=RewriteStrategy.MULTI_QUERY
        )

        queries = rewrite_result.sub_queries or [question]
        queries = queries[:n_queries]  # 限制数量

        # 并行检索
        all_results = await asyncio.gather(
            *[self._retrieve(q, RetrievalMode.HYBRID, top_k) for q in queries]
        )

        # 合并和去重
        merged = {}
        for results in all_results:
            for r in results:
                doc_id = r.get('id', r.get('document', '')[:50])
                if doc_id not in merged or r.get('similarity', 0) > merged[doc_id].get('similarity', 0):
                    merged[doc_id] = r

        # 排序
        sorted_results = sorted(
            merged.values(),
            key=lambda x: x.get('similarity', 0),
            reverse=True
        )[:top_k]

        return {
            "queries_used": queries,
            "results": sorted_results,
            "total_unique": len(sorted_results)
        }

    async def decompose_and_search(
        self,
        question: str,
        top_k: int = None
    ) -> Dict[str, Any]:
        """
        分解复杂查询并分别检索

        Args:
            question: 复杂问题
            top_k: 每个子问题的结果数

        Returns:
            分解检索结果
        """
        top_k = top_k or settings.RAG_TOP_K

        # 分解查询
        rewrite_result = await self.query_rewriter.rewrite(
            question,
            strategy=RewriteStrategy.DECOMPOSE
        )

        sub_queries = rewrite_result.sub_queries or [question]

        # 分别检索
        sub_results = {}
        for i, sub_q in enumerate(sub_queries):
            results = await self._retrieve(sub_q, RetrievalMode.HYBRID, top_k)
            sub_results[f"sub_query_{i+1}"] = {
                "query": sub_q,
                "results": results[:3]  # 每个子问题取前3个
            }

        # 合并所有上下文
        all_contexts = []
        for sr in sub_results.values():
            for r in sr["results"]:
                if r.get('document') not in all_contexts:
                    all_contexts.append(r.get('document'))

        return {
            "original_query": question,
            "sub_queries": sub_queries,
            "sub_results": sub_results,
            "merged_contexts": all_contexts[:top_k * 2]
        }

    async def get_system_stats(self) -> Dict[str, Any]:
        """获取系统统计信息"""
        stats = {
            "vector_store": await self.vector_store.get_stats(),
            "bm25": await self.bm25_retriever.get_stats(),
            "ragas": await self.ragas_evaluator.get_statistics(),
            "config": {
                "default_retrieval_mode": self.default_config.retrieval_mode.value,
                "use_query_rewrite": self.default_config.use_query_rewrite,
                "use_hyde": self.default_config.use_hyde
            }
        }
        return stats


# 单例实例
_rag_pipeline: Optional[RAGPipeline] = None


def get_rag_pipeline() -> RAGPipeline:
    """获取 RAG 管道单例"""
    global _rag_pipeline
    if _rag_pipeline is None:
        _rag_pipeline = RAGPipeline()
    return _rag_pipeline
