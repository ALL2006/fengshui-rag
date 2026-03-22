"""
后台任务管理器

用于管理异步任务，解决长时间操作导致的Nginx超时问题
"""
import asyncio
import uuid
from datetime import datetime
from typing import Dict, Optional, Callable, Any
from enum import Enum
from dataclasses import dataclass, field

from app.core.logger import get_logger

logger = get_logger(__name__)


class TaskStatus(str, Enum):
    """任务状态"""
    PENDING = "pending"      # 等待执行
    RUNNING = "running"      # 正在执行
    COMPLETED = "completed"  # 已完成
    FAILED = "failed"        # 执行失败


@dataclass
class TaskInfo:
    """任务信息"""
    task_id: str
    task_type: str
    status: TaskStatus = TaskStatus.PENDING
    progress: int = 0        # 0-100
    message: str = ""
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class TaskManager:
    """后台任务管理器"""

    def __init__(self):
        self._tasks: Dict[str, TaskInfo] = {}
        self._lock = asyncio.Lock()

    async def create_task(self, task_type: str) -> str:
        """创建新任务，返回任务ID"""
        task_id = str(uuid.uuid4())[:8]
        task_info = TaskInfo(
            task_id=task_id,
            task_type=task_type
        )

        async with self._lock:
            self._tasks[task_id] = task_info

        logger.info(f"Created task: {task_id} ({task_type})")
        return task_id

    async def get_task(self, task_id: str) -> Optional[TaskInfo]:
        """获取任务信息"""
        return self._tasks.get(task_id)

    async def update_task(
        self,
        task_id: str,
        status: Optional[TaskStatus] = None,
        progress: Optional[int] = None,
        message: Optional[str] = None,
        result: Optional[Dict[str, Any]] = None,
        error: Optional[str] = None
    ):
        """更新任务状态"""
        task = self._tasks.get(task_id)
        if not task:
            logger.warning(f"Task not found: {task_id}")
            return

        async with self._lock:
            if status:
                task.status = status
                if status == TaskStatus.RUNNING:
                    task.started_at = datetime.now()
                elif status in [TaskStatus.COMPLETED, TaskStatus.FAILED]:
                    task.completed_at = datetime.now()

            if progress is not None:
                task.progress = min(100, max(0, progress))

            if message:
                task.message = message

            if result:
                task.result = result

            if error:
                task.error = error

        logger.debug(f"Task {task_id} updated: status={task.status}, progress={task.progress}%")

    async def run_task(
        self,
        task_id: str,
        coro: Callable,
        *args,
        **kwargs
    ):
        """在后台运行任务"""
        try:
            await self.update_task(
                task_id,
                status=TaskStatus.RUNNING,
                message="任务开始执行"
            )

            result = await coro(*args, **kwargs)

            await self.update_task(
                task_id,
                status=TaskStatus.COMPLETED,
                progress=100,
                message="任务完成",
                result=result
            )

            logger.info(f"Task {task_id} completed successfully")

        except Exception as e:
            logger.error(f"Task {task_id} failed: {e}")
            await self.update_task(
                task_id,
                status=TaskStatus.FAILED,
                error=str(e),
                message=f"任务失败: {e}"
            )

    def start_background_task(
        self,
        task_id: str,
        coro: Callable,
        *args,
        **kwargs
    ):
        """启动后台任务（非阻塞）"""
        asyncio.create_task(self.run_task(task_id, coro, *args, **kwargs))

    async def list_tasks(self, task_type: Optional[str] = None) -> list:
        """列出所有任务"""
        tasks = list(self._tasks.values())
        if task_type:
            tasks = [t for t in tasks if t.task_type == task_type]
        return sorted(tasks, key=lambda t: t.created_at, reverse=True)

    async def cleanup_old_tasks(self, max_age_hours: int = 24):
        """清理旧任务"""
        now = datetime.now()
        to_remove = []

        for task_id, task in self._tasks.items():
            if task.completed_at:
                age = (now - task.completed_at).total_seconds() / 3600
                if age > max_age_hours:
                    to_remove.append(task_id)

        async with self._lock:
            for task_id in to_remove:
                del self._tasks[task_id]

        if to_remove:
            logger.info(f"Cleaned up {len(to_remove)} old tasks")


# 全局任务管理器实例
_task_manager: Optional[TaskManager] = None


def get_task_manager() -> TaskManager:
    """获取任务管理器实例"""
    global _task_manager
    if _task_manager is None:
        _task_manager = TaskManager()
    return _task_manager
