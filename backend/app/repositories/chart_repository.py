"""
排盘历史数据访问层
Repository 模式封装数据库操作
"""
from typing import Optional, List
from datetime import datetime
import json

from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_user import ChartHistoryDB, ChartType
from app.core.logger import get_logger

logger = get_logger(__name__)


class ChartRepository:
    """
    排盘历史仓库

    封装排盘历史相关的数据库操作
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        chart_id: str,
        user_id: str,
        chart_type: ChartType,
        chart_data: dict,
        name: Optional[str] = None
    ) -> ChartHistoryDB:
        """
        创建排盘历史

        Args:
            chart_id: 排盘ID
            user_id: 用户ID
            chart_type: 排盘类型
            chart_data: 排盘数据（字典）
            name: 姓名或问事

        Returns:
            创建的排盘历史
        """
        try:
            db_chart = ChartHistoryDB(
                id=chart_id,
                user_id=user_id,
                chart_type=chart_type,
                chart_data=json.dumps(chart_data, ensure_ascii=False),
                name=name,
                created_at=datetime.utcnow()
            )

            self.db.add(db_chart)
            await self.db.commit()
            await self.db.refresh(db_chart)

            logger.info(f"排盘历史创建成功: {chart_id}")
            return db_chart
        except Exception as e:
            await self.db.rollback()
            logger.error(f"创建排盘历史失败: {e}")
            raise

    async def get_by_id(self, chart_id: str) -> Optional[ChartHistoryDB]:
        """
        根据ID获取排盘历史

        Args:
            chart_id: 排盘ID

        Returns:
            排盘历史或 None
        """
        try:
            result = await self.db.execute(
                select(ChartHistoryDB).where(ChartHistoryDB.id == chart_id)
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"获取排盘历史失败 (chart_id={chart_id}): {e}")
            return None

    async def get_by_user(
        self,
        user_id: str,
        chart_type: Optional[ChartType] = None,
        page: int = 1,
        page_size: int = 20
    ) -> List[ChartHistoryDB]:
        """
        获取用户的排盘历史

        Args:
            user_id: 用户ID
            chart_type: 排盘类型筛选（可选）
            page: 页码
            page_size: 每页数量

        Returns:
            排盘历史列表
        """
        try:
            query = select(ChartHistoryDB).where(ChartHistoryDB.user_id == user_id)

            if chart_type:
                query = query.where(ChartHistoryDB.chart_type == chart_type)

            query = query.order_by(desc(ChartHistoryDB.created_at))
            query = query.offset((page - 1) * page_size).limit(page_size)

            result = await self.db.execute(query)
            return list(result.scalars().all())
        except Exception as e:
            logger.error(f"获取用户排盘历史失败 (user_id={user_id}): {e}")
            return []

    async def count_by_user(
        self,
        user_id: str,
        chart_type: Optional[ChartType] = None
    ) -> int:
        """
        统计用户的排盘数量

        Args:
            user_id: 用户ID
            chart_type: 排盘类型筛选（可选）

        Returns:
            排盘数量
        """
        try:
            query = select(func.count(ChartHistoryDB.id)).where(
                ChartHistoryDB.user_id == user_id
            )

            if chart_type:
                query = query.where(ChartHistoryDB.chart_type == chart_type)

            result = await self.db.execute(query)
            return result.scalar() or 0
        except Exception as e:
            logger.error(f"统计用户排盘失败 (user_id={user_id}): {e}")
            return 0

    async def delete(self, chart_id: str, user_id: str) -> bool:
        """
        删除排盘历史

        Args:
            chart_id: 排盘ID
            user_id: 用户ID（验证所有权）

        Returns:
            是否成功
        """
        try:
            result = await self.db.execute(
                select(ChartHistoryDB).where(
                    ChartHistoryDB.id == chart_id,
                    ChartHistoryDB.user_id == user_id
                )
            )
            chart = result.scalar_one_or_none()

            if chart:
                await self.db.delete(chart)
                await self.db.commit()
                logger.info(f"排盘历史删除成功: {chart_id}")
                return True
            return False
        except Exception as e:
            await self.db.rollback()
            logger.error(f"删除排盘历史失败 (chart_id={chart_id}): {e}")
            return False

    async def count_all(self) -> int:
        """统计所有排盘数量"""
        try:
            result = await self.db.execute(
                select(func.count(ChartHistoryDB.id))
            )
            return result.scalar() or 0
        except Exception as e:
            logger.error(f"统计所有排盘失败: {e}")
            return 0

    async def count_today(self) -> int:
        """统计今日排盘数量"""
        try:
            from datetime import date
            today = date.today()
            result = await self.db.execute(
                select(func.count(ChartHistoryDB.id)).where(
                    func.date(ChartHistoryDB.created_at) == today
                )
            )
            return result.scalar() or 0
        except Exception as e:
            logger.error(f"统计今日排盘失败: {e}")
            return 0

    @staticmethod
    def to_dict(chart: ChartHistoryDB) -> dict:
        """
        将数据库模型转换为字典

        Args:
            chart: 数据库排盘历史模型

        Returns:
            字典
        """
        return {
            "id": chart.id,
            "user_id": chart.user_id,
            "chart_type": chart.chart_type.value,
            "chart_data": json.loads(chart.chart_data) if chart.chart_data else {},
            "name": chart.name,
            "created_at": chart.created_at.isoformat() if chart.created_at else None
        }
