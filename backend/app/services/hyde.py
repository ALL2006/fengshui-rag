"""
HyDE (Hypothetical Document Embeddings) 服务
通过生成假设性回答来增强检索效果
"""
import asyncio
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

from openai import OpenAI

from app.core.config import settings
from app.core.logger import get_logger
from app.services.embedding import get_embedding_service, EmbeddingService

logger = get_logger(__name__)


@dataclass
class HyDEResult:
    """HyDE结果"""
    original_query: str
    hypothetical_doc: str
    hypothetical_embedding: List[float]
    confidence: float


class HyDEService:
    """HyDE (假设文档嵌入) 服务"""

    _instance: Optional["HyDEService"] = None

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
        self.embedding_service: EmbeddingService = get_embedding_service()
        self._initialized = True

        # 领域提示
        self.domain_prompt = """你是一位专业的风水大师，精通各类风水理论和实践。
请根据用户的问题，生成一个假设性的、理想的风水知识回答文档。
这个文档应该包含能够回答用户问题的专业知识。"""

    async def generate_hypothetical_document(
        self,
        query: str,
        style: str = "detailed"
    ) -> HyDEResult:
        """
        生成假设性文档

        Args:
            query: 用户查询
            style: 文档风格 (detailed/concise/academic)

        Returns:
            HyDE结果对象
        """
        # 构建提示
        style_instructions = {
            "detailed": "请生成一个详细、全面的回答，包含理论解释和实际应用。",
            "concise": "请生成一个简洁、精炼的回答，直击要点。",
            "academic": "请生成一个学术性的回答，引用相关理论和经典。"
        }

        prompt = f"""{self.domain_prompt}

{style_instructions.get(style, style_instructions['detailed'])}

用户问题: {query}

请直接生成假设性的风水知识文档，不要解释你的意图，不要添加"假设性文档"等说明。
文档应该像真实的知识库内容一样专业、准确。"""

        # 生成假设性文档
        loop = asyncio.get_event_loop()
        hypothetical_doc = await loop.run_in_executor(
            None,
            lambda: self._call_llm(prompt)
        )

        # 生成嵌入向量
        hypothetical_embedding = await self.embedding_service.embed_text_async(hypothetical_doc)

        return HyDEResult(
            original_query=query,
            hypothetical_doc=hypothetical_doc.strip(),
            hypothetical_embedding=hypothetical_embedding,
            confidence=0.75  # HyDE的置信度通常是中等的
        )

    async def generate_multiple_hypotheticals(
        self,
        query: str,
        n: int = 3
    ) -> List[HyDEResult]:
        """
        生成多个假设性文档（从不同角度）

        Args:
            query: 用户查询
            n: 生成数量

        Returns:
            HyDE结果列表
        """
        perspectives = [
            ("理论角度", "从风水理论基础的角度来回答"),
            ("实践角度", "从实际应用和操作的角度来回答"),
            ("经典角度", "引用风水经典和传统知识来回答")
        ]

        tasks = []
        for i in range(min(n, len(perspectives))):
            perspective_name, perspective_desc = perspectives[i]
            tasks.append(
                self._generate_from_perspective(query, perspective_name, perspective_desc)
            )

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # 过滤异常结果
        valid_results = [r for r in results if isinstance(r, HyDEResult)]

        return valid_results

    async def _generate_from_perspective(
        self,
        query: str,
        perspective_name: str,
        perspective_desc: str
    ) -> HyDEResult:
        """从特定角度生成假设性文档"""
        prompt = f"""{self.domain_prompt}

请{perspective_desc}。

用户问题: {query}

请直接生成假设性的风水知识文档，像真实的知识库内容一样专业、准确。"""

        loop = asyncio.get_event_loop()
        hypothetical_doc = await loop.run_in_executor(
            None,
            lambda: self._call_llm(prompt)
        )

        hypothetical_embedding = await self.embedding_service.embed_text_async(hypothetical_doc)

        return HyDEResult(
            original_query=query,
            hypothetical_doc=f"[{perspective_name}] {hypothetical_doc.strip()}",
            hypothetical_embedding=hypothetical_embedding,
            confidence=0.7
        )

    async def get_hyde_embedding(
        self,
        query: str,
        combine_strategy: str = "single"
    ) -> List[float]:
        """
        获取HyDE嵌入向量

        Args:
            query: 用户查询
            combine_strategy: 组合策略
                - "single": 单个假设文档
                - "average": 多个假设文档平均
                - "weighted": 加权组合

        Returns:
            嵌入向量
        """
        if combine_strategy == "single":
            result = await self.generate_hypothetical_document(query)
            return result.hypothetical_embedding

        elif combine_strategy in ["average", "weighted"]:
            results = await self.generate_multiple_hypotheticals(query, n=3)

            if not results:
                # 回退到单个假设
                single = await self.generate_hypothetical_document(query)
                return single.hypothetical_embedding

            # 计算平均嵌入
            import numpy as np
            embeddings = [r.hypothetical_embedding for r in results]

            if combine_strategy == "average":
                avg_embedding = np.mean(embeddings, axis=0)
            else:
                # 加权组合（根据置信度）
                weights = [r.confidence for r in results]
                weights = np.array(weights) / sum(weights)
                avg_embedding = np.average(embeddings, axis=0, weights=weights)

            return avg_embedding.tolist()

        else:
            # 默认使用单个假设
            result = await self.generate_hypothetical_document(query)
            return result.hypothetical_embedding

    def _call_llm(self, prompt: str) -> str:
        """调用LLM"""
        try:
            response = self.llm_client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=800
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"LLM调用失败: {e}")
            raise

    async def enhance_query(
        self,
        query: str,
        original_embedding: List[float] = None,
        alpha: float = 0.5
    ) -> List[float]:
        """
        增强查询嵌入

        将原始查询嵌入与HyDE嵌入结合

        Args:
            query: 原始查询
            original_embedding: 原始查询嵌入（可选，不提供则重新计算）
            alpha: HyDE嵌入的权重 (0-1)

        Returns:
            增强后的嵌入向量
        """
        import numpy as np

        # 获取HyDE嵌入
        hyde_embedding = await self.get_hyde_embedding(query, "single")

        # 如果没有提供原始嵌入，则计算
        if original_embedding is None:
            original_embedding = await self.embedding_service.embed_text_async(query)

        # 加权组合
        enhanced = alpha * np.array(hyde_embedding) + (1 - alpha) * np.array(original_embedding)

        # 归一化
        norm = np.linalg.norm(enhanced)
        if norm > 0:
            enhanced = enhanced / norm

        return enhanced.tolist()


# 单例实例
_hyde_service: Optional[HyDEService] = None


def get_hyde_service() -> HyDEService:
    """获取HyDE服务单例"""
    global _hyde_service
    if _hyde_service is None:
        _hyde_service = HyDEService()
    return _hyde_service
