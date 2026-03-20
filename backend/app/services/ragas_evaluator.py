"""
RAGAS 评估服务 - RAG系统质量评估
评估维度：Faithfulness(忠实度), Answer Relevance(答案相关性),
Context Precision(上下文精确度), Context Recall(上下文召回)
"""
import asyncio
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime
import json

from openai import OpenAI

from app.core.config import settings
from app.core.logger import get_logger

logger = get_logger(__name__)


@dataclass
class RAGASScore:
    """RAGAS评分结果"""
    faithfulness: float           # 忠实度 (0-1)
    answer_relevance: float       # 答案相关性 (0-1)
    context_precision: float      # 上下文精确度 (0-1)
    context_recall: float         # 上下文召回 (0-1)
    overall_score: float          # 综合分数 (0-1)
    details: Dict[str, Any] = None  # 详细信息


@dataclass
class EvaluationResult:
    """评估结果"""
    question: str
    answer: str
    contexts: List[str]
    ground_truth: str = None
    scores: RAGASScore = None
    timestamp: str = None


class RAGASEvaluator:
    """RAGAS评估器"""

    _instance: Optional["RAGASEvaluator"] = None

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

        # 评估历史记录
        self.evaluation_history: List[EvaluationResult] = []

    async def evaluate(
        self,
        question: str,
        answer: str,
        contexts: List[str],
        ground_truth: str = None
    ) -> EvaluationResult:
        """
        评估单次RAG响应

        Args:
            question: 用户问题
            answer: 生成的答案
            contexts: 检索到的上下文
            ground_truth: 真实答案（可选，用于计算recall）

        Returns:
            评估结果
        """
        # 并行计算各项指标
        faithfulness_task = self._evaluate_faithfulness(answer, contexts)
        answer_relevance_task = self._evaluate_answer_relevance(question, answer)
        context_precision_task = self._evaluate_context_precision(question, contexts)

        # Context Recall需要ground_truth
        context_recall_task = asyncio.create_task(
            self._evaluate_context_recall(question, contexts, ground_truth)
            if ground_truth else asyncio.sleep(0, result=0.5)  # 默认值
        )

        faithfulness, answer_relevance, context_precision, context_recall = await asyncio.gather(
            faithfulness_task,
            answer_relevance_task,
            context_precision_task,
            context_recall_task
        )

        # 计算综合分数（加权平均）
        overall = (
            faithfulness * 0.3 +
            answer_relevance * 0.3 +
            context_precision * 0.2 +
            context_recall * 0.2
        )

        scores = RAGASScore(
            faithfulness=round(faithfulness, 3),
            answer_relevance=round(answer_relevance, 3),
            context_precision=round(context_precision, 3),
            context_recall=round(context_recall, 3),
            overall_score=round(overall, 3),
            details={
                "weights": {
                    "faithfulness": 0.3,
                    "answer_relevance": 0.3,
                    "context_precision": 0.2,
                    "context_recall": 0.2
                }
            }
        )

        result = EvaluationResult(
            question=question,
            answer=answer,
            contexts=contexts,
            ground_truth=ground_truth,
            scores=scores,
            timestamp=datetime.utcnow().isoformat()
        )

        # 记录历史
        self.evaluation_history.append(result)

        return result

    async def _evaluate_faithfulness(
        self,
        answer: str,
        contexts: List[str]
    ) -> float:
        """
        评估忠实度：答案是否忠实于上下文

        返回 0-1 分数
        """
        if not contexts or not answer:
            return 0.0

        context_text = "\n---\n".join(contexts)

        prompt = f"""请评估生成的答案是否忠实于提供的上下文信息。

上下文信息:
{context_text}

生成的答案:
{answer}

评估标准:
1. 答案中的每个陈述是否都能从上下文中找到支持
2. 是否有编造或幻觉内容
3. 是否有与上下文矛盾的内容

请输出一个0到1之间的分数:
- 1.0: 完全忠实，所有陈述都有上下文支持
- 0.7-0.9: 基本忠实，有小部分推断
- 0.4-0.6: 部分忠实，有一些编造内容
- 0.0-0.3: 不忠实，大量编造或矛盾

只输出分数数字，不要解释。"""

        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: self._call_llm(prompt, temperature=0.1)
        )

        try:
            score = float(response.strip())
            return max(0.0, min(1.0, score))
        except ValueError:
            logger.warning(f"无法解析忠实度分数: {response}")
            return 0.5

    async def _evaluate_answer_relevance(
        self,
        question: str,
        answer: str
    ) -> float:
        """
        评估答案相关性：答案是否回答了问题

        返回 0-1 分数
        """
        if not answer or not question:
            return 0.0

        prompt = f"""请评估生成的答案与用户问题的相关性。

用户问题:
{question}

生成的答案:
{answer}

评估标准:
1. 答案是否直接回应了问题
2. 答案是否完整地回答了问题
3. 答案是否提供了有价值的信息

请输出一个0到1之间的分数:
- 1.0: 完全相关，完整回答了问题
- 0.7-0.9: 高度相关，基本回答了问题
- 0.4-0.6: 部分相关，只回答了部分问题
- 0.0-0.3: 不相关，没有回答问题

只输出分数数字，不要解释。"""

        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: self._call_llm(prompt, temperature=0.1)
        )

        try:
            score = float(response.strip())
            return max(0.0, min(1.0, score))
        except ValueError:
            logger.warning(f"无法解析答案相关性分数: {response}")
            return 0.5

    async def _evaluate_context_precision(
        self,
        question: str,
        contexts: List[str]
    ) -> float:
        """
        评估上下文精确度：检索的上下文是否与问题相关

        返回 0-1 分数
        """
        if not contexts or not question:
            return 0.0

        # 评估每个上下文的相关性
        relevance_scores = []
        for i, ctx in enumerate(contexts):
            prompt = f"""请评估这段上下文与用户问题的相关性。

用户问题:
{question}

上下文片段:
{ctx[:500]}...

请输出一个0到1之间的分数:
- 1.0: 高度相关，直接包含答案
- 0.5-0.9: 相关，包含有用信息
- 0.0-0.4: 不相关，没有有用信息

只输出分数数字。"""

            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda p=prompt: self._call_llm(p, temperature=0.1)
            )

            try:
                score = float(response.strip())
                relevance_scores.append(max(0.0, min(1.0, score)))
            except ValueError:
                relevance_scores.append(0.5)

        # 计算精确度：相关上下文的比例
        if not relevance_scores:
            return 0.0

        # 使用阈值判断是否相关
        relevant_count = sum(1 for s in relevance_scores if s >= 0.5)
        precision = relevant_count / len(relevance_scores)

        return precision

    async def _evaluate_context_recall(
        self,
        question: str,
        contexts: List[str],
        ground_truth: str
    ) -> float:
        """
        评估上下文召回：检索的上下文是否包含真实答案所需的所有信息

        需要 ground_truth（真实答案）
        返回 0-1 分数
        """
        if not ground_truth or not contexts:
            return 0.5  # 没有ground_truth时返回中性分数

        context_text = "\n---\n".join(contexts)

        prompt = f"""请评估检索的上下文是否包含回答真实答案所需的所有信息。

真实答案:
{ground_truth}

检索的上下文:
{context_text}

评估标准:
上下文是否包含了真实答案中的所有关键信息？

请输出一个0到1之间的分数:
- 1.0: 完全覆盖，所有关键信息都在上下文中
- 0.5-0.9: 部分覆盖，大部分信息在上下文中
- 0.0-0.4: 覆盖不足，缺少很多关键信息

只输出分数数字。"""

        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(
            None,
            lambda: self._call_llm(prompt, temperature=0.1)
        )

        try:
            score = float(response.strip())
            return max(0.0, min(1.0, score))
        except ValueError:
            logger.warning(f"无法解析上下文召回分数: {response}")
            return 0.5

    def _call_llm(self, prompt: str, temperature: float = 0.1) -> str:
        """调用LLM"""
        try:
            response = self.llm_client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=100
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"LLM调用失败: {e}")
            raise

    async def batch_evaluate(
        self,
        test_cases: List[Dict[str, Any]]
    ) -> List[EvaluationResult]:
        """
        批量评估

        Args:
            test_cases: 测试用例列表，每个包含 question, answer, contexts, ground_truth(可选)

        Returns:
            评估结果列表
        """
        tasks = [
            self.evaluate(
                question=tc["question"],
                answer=tc["answer"],
                contexts=tc["contexts"],
                ground_truth=tc.get("ground_truth")
            )
            for tc in test_cases
        ]

        return await asyncio.gather(*tasks)

    async def get_statistics(self) -> Dict[str, Any]:
        """获取评估统计信息"""
        if not self.evaluation_history:
            return {
                "total_evaluations": 0,
                "message": "暂无评估记录"
            }

        # 计算平均分数
        avg_faithfulness = sum(
            r.scores.faithfulness for r in self.evaluation_history
        ) / len(self.evaluation_history)

        avg_answer_relevance = sum(
            r.scores.answer_relevance for r in self.evaluation_history
        ) / len(self.evaluation_history)

        avg_context_precision = sum(
            r.scores.context_precision for r in self.evaluation_history
        ) / len(self.evaluation_history)

        avg_context_recall = sum(
            r.scores.context_recall for r in self.evaluation_history
        ) / len(self.evaluation_history)

        avg_overall = sum(
            r.scores.overall_score for r in self.evaluation_history
        ) / len(self.evaluation_history)

        return {
            "total_evaluations": len(self.evaluation_history),
            "average_scores": {
                "faithfulness": round(avg_faithfulness, 3),
                "answer_relevance": round(avg_answer_relevance, 3),
                "context_precision": round(avg_context_precision, 3),
                "context_recall": round(avg_context_recall, 3),
                "overall": round(avg_overall, 3)
            },
            "recent_evaluations": len([
                r for r in self.evaluation_history
                if (datetime.utcnow() - datetime.fromisoformat(r.timestamp)).days < 7
            ])
        }

    def clear_history(self) -> None:
        """清空评估历史"""
        self.evaluation_history.clear()
        logger.info("评估历史已清空")


# 单例实例
_ragas_evaluator: Optional[RAGASEvaluator] = None


def get_ragas_evaluator() -> RAGASEvaluator:
    """获取RAGAS评估器单例"""
    global _ragas_evaluator
    if _ragas_evaluator is None:
        _ragas_evaluator = RAGASEvaluator()
    return _ragas_evaluator
