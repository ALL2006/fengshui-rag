"""
查询改写服务 - 多种查询优化策略
"""
import asyncio
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

from openai import OpenAI

from app.core.config import settings
from app.core.logger import get_logger

logger = get_logger(__name__)


class RewriteStrategy(Enum):
    """查询改写策略"""
    EXPAND = "expand"           # 查询扩展
    DECOMPOSE = "decompose"     # 查询分解
    CLARIFY = "clarify"         # 查询澄清
    HYDE = "hyde"              # 假设文档嵌入（单独模块）
    MULTI_QUERY = "multi_query" # 多查询生成


@dataclass
class RewrittenQuery:
    """改写后的查询"""
    original: str
    rewritten: str
    strategy: RewriteStrategy
    sub_queries: List[str] = None  # 分解后的子查询
    confidence: float = 1.0


class QueryRewriter:
    """查询改写服务"""

    _instance: Optional["QueryRewriter"] = None

    def __new__(cls):
        """单例模式"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self.llm_client = OpenAI(
            api_key=settings.DEEPSEEK_API_KEY,
            base_url=settings.DEEPSEEK_API_BASE
        )
        self.model = settings.DEEPSEEK_MODEL
        self._initialized = True

    async def rewrite(
        self,
        query: str,
        strategy: RewriteStrategy = RewriteStrategy.EXPAND,
        history: List[Dict[str, str]] = None
    ) -> RewrittenQuery:
        """
        改写查询

        Args:
            query: 原始查询
            strategy: 改写策略
            history: 对话历史

        Returns:
            改写后的查询对象
        """
        if strategy == RewriteStrategy.EXPAND:
            return await self._expand_query(query, history)
        elif strategy == RewriteStrategy.DECOMPOSE:
            return await self._decompose_query(query)
        elif strategy == RewriteStrategy.CLARIFY:
            return await self._clarify_query(query, history)
        elif strategy == RewriteStrategy.MULTI_QUERY:
            return await self._generate_multi_queries(query)
        else:
            return RewrittenQuery(
                original=query,
                rewritten=query,
                strategy=strategy
            )

    async def _expand_query(self, query: str, history: List[Dict] = None) -> RewrittenQuery:
        """查询扩展 - 添加相关术语和上下文"""
        prompt = f"""你是一个专业的风水顾问。请对用户的查询进行扩展，添加相关的专业术语和上下文，使其更适合检索风水知识库。

原始查询: {query}

要求:
1. 保持原始查询的核心意图
2. 添加风水领域的相关术语
3. 扩展为更完整的描述
4. 不要改变用户的问题本质

请直接输出扩展后的查询，不要解释。"""

        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: self._call_llm(prompt)
        )

        expanded = response.strip()

        return RewrittenQuery(
            original=query,
            rewritten=expanded,
            strategy=RewriteStrategy.EXPAND,
            confidence=0.85
        )

    async def _decompose_query(self, query: str) -> RewrittenQuery:
        """查询分解 - 将复杂查询分解为子查询"""
        prompt = f"""你是一个专业的风水顾问。请分析用户的问题，如果是复杂问题，将其分解为几个简单的子问题。

原始查询: {query}

要求:
1. 如果问题本身简单，直接返回原问题
2. 如果问题复杂，分解为2-4个独立的子问题
3. 每个子问题应该是一个完整、可独立回答的问题
4. 子问题之间不要有重复

输出格式（JSON）:
{{
    "is_complex": true/false,
    "sub_queries": ["子问题1", "子问题2", ...]
}}

只输出JSON，不要其他内容。"""

        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: self._call_llm(prompt)
        )

        try:
            import json
            result = json.loads(response.strip())
            sub_queries = result.get("sub_queries", [query])

            return RewrittenQuery(
                original=query,
                rewritten=query,  # 保持原查询
                strategy=RewriteStrategy.DECOMPOSE,
                sub_queries=sub_queries if result.get("is_complex") else [query],
                confidence=0.9
            )
        except Exception as e:
            logger.warning(f"解析查询分解结果失败: {e}")
            return RewrittenQuery(
                original=query,
                rewritten=query,
                strategy=RewriteStrategy.DECOMPOSE,
                sub_queries=[query]
            )

    async def _clarify_query(self, query: str, history: List[Dict] = None) -> RewrittenQuery:
        """查询澄清 - 消除歧义"""
        history_text = ""
        if history:
            history_text = "对话历史:\n"
            for msg in history[-3:]:
                role = "用户" if msg.get('role') == 'user' else "助手"
                history_text += f"{role}: {msg.get('content', '')}\n"

        prompt = f"""你是一个专业的风水顾问。请分析用户的问题，消除歧义，使其更加清晰明确。

{history_text}
当前问题: {query}

要求:
1. 结合对话历史理解用户意图
2. 消除代词指代（如"它"、"这个"等）
3. 添加必要的上下文
4. 保持问题简洁

请直接输出澄清后的问题，不要解释。"""

        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: self._call_llm(prompt)
        )

        clarified = response.strip()

        return RewrittenQuery(
            original=query,
            rewritten=clarified,
            strategy=RewriteStrategy.CLARIFY,
            confidence=0.9
        )

    async def _generate_multi_queries(self, query: str) -> RewrittenQuery:
        """多查询生成 - 生成多个相关查询变体"""
        prompt = f"""你是一个专业的风水顾问。请根据用户的问题，生成3个不同的查询变体，用于检索风水知识库。

原始查询: {query}

要求:
1. 每个变体使用不同的表达方式
2. 涵盖问题的不同角度
3. 使用不同的关键词
4. 保持相同的核心意图

输出格式（每行一个查询变体）:
1. [第一个变体]
2. [第二个变体]
3. [第三个变体]

请按格式输出，不要其他内容。"""

        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: self._call_llm(prompt)
        )

        # 解析多查询
        lines = response.strip().split('\n')
        queries = []
        for line in lines:
            # 移除序号
            cleaned = line.strip()
            if cleaned and (cleaned[0].isdigit() or cleaned[0] in '-•'):
                # 移除开头的数字和标点
                parts = cleaned.split('.', 1)
                if len(parts) > 1:
                    cleaned = parts[1].strip()
                else:
                    parts = cleaned.split(' ', 1)
                    if len(parts) > 1:
                        cleaned = parts[1].strip()
            if cleaned and len(cleaned) > 3:
                queries.append(cleaned)

        if not queries:
            queries = [query]

        return RewrittenQuery(
            original=query,
            rewritten=queries[0] if queries else query,
            strategy=RewriteStrategy.MULTI_QUERY,
            sub_queries=queries,
            confidence=0.8
        )

    def _call_llm(self, prompt: str) -> str:
        """调用LLM"""
        try:
            response = self.llm_client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,  # 较低的温度保证稳定性
                max_tokens=500
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"LLM调用失败: {e}")
            raise

    async def batch_rewrite(
        self,
        queries: List[str],
        strategy: RewriteStrategy = RewriteStrategy.EXPAND
    ) -> List[RewrittenQuery]:
        """批量改写查询"""
        tasks = [self.rewrite(q, strategy) for q in queries]
        return await asyncio.gather(*tasks)


# 单例实例
_query_rewriter: Optional[QueryRewriter] = None


def get_query_rewriter() -> QueryRewriter:
    """获取查询改写器单例"""
    global _query_rewriter
    if _query_rewriter is None:
        _query_rewriter = QueryRewriter()
    return _query_rewriter
