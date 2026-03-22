"""
用户收藏数据访问层
Repository 模式封装数据库操作
"""
from typing import Optional, List
from datetime import datetime
import uuid

from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_user import UserFavoriteDB, FavoriteType
from app.core.logger import get_logger

logger = get_logger(__name__)


class FavoriteRepository:
    """
    用户收藏仓库

    封装用户收藏相关的数据库操作
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self,
        user_id: str,
        target_type: FavoriteType,
        target_id: str,
        title: Optional[str] = None
    ) -> UserFavoriteDB:
        """
        创建收藏

        Args:
            user_id: 用户ID
            target_type: 收藏类型
            target_id: 目标ID
            title: 收藏项标题

        Returns:
            创建的收藏
        """
        try:
            db_favorite = UserFavoriteDB(
                id=str(uuid.uuid4()),
                user_id=user_id,
                target_type=target_type,
                target_id=target_id,
                title=title,
                created_at=datetime.utcnow()
            )

            self.db.add(db_favorite)
            await self.db.commit()
            await self.db.refresh(db_favorite)

            logger.info(f"收藏创建成功: {db_favorite.id}")
            return db_favorite
        except Exception as e:
            await self.db.rollback()
            logger.error(f"创建收藏失败: {e}")
            raise

    async def get_by_id(self, favorite_id: str) -> Optional[UserFavoriteDB]:
        """
        根据ID获取收藏

        Args:
            favorite_id: 收藏ID

        Returns:
            收藏或 None
        """
        try:
            result = await self.db.execute(
                select(UserFavoriteDB).where(UserFavoriteDB.id == favorite_id)
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"获取收藏失败 (favorite_id={favorite_id}): {e}")
            return None

    async def get_by_user_and_target(
        self,
        user_id: str,
        target_type: FavoriteType,
        target_id: str
    ) -> Optional[UserFavoriteDB]:
        """
        根据用户和目标获取收藏

        Args:
            user_id: 用户ID
            target_type: 收藏类型
            target_id: 目标ID

        Returns:
            收藏或 None
        """
        try:
            result = await self.db.execute(
                select(UserFavoriteDB).where(
                    UserFavoriteDB.user_id == user_id,
                    UserFavoriteDB.target_type == target_type,
                    UserFavoriteDB.target_id == target_id
                )
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"获取收藏失败: {e}")
            return None

    async def get_by_user(
        self,
        user_id: str,
        target_type: Optional[FavoriteType] = None
    ) -> List[UserFavoriteDB]:
        """
        获取用户的收藏列表

        Args:
            user_id: 用户ID
            target_type: 收藏类型筛选（可选）

        Returns:
            收藏列表
        """
        try:
            query = select(UserFavoriteDB).where(UserFavoriteDB.user_id == user_id)

            if target_type:
                query = query.where(UserFavoriteDB.target_type == target_type)

            query = query.order_by(desc(UserFavoriteDB.created_at))

            result = await self.db.execute(query)
            return list(result.scalars().all())
        except Exception as e:
            logger.error(f"获取用户收藏失败 (user_id={user_id}): {e}")
            return []

    async def count_by_user(
        self,
        user_id: str,
        target_type: Optional[FavoriteType] = None
    ) -> int:
        """
        统计用户的收藏数量

        Args:
            user_id: 用户ID
            target_type: 收藏类型筛选（可选）

        Returns:
            收藏数量
        """
        try:
            query = select(func.count(UserFavoriteDB.id)).where(
                UserFavoriteDB.user_id == user_id
            )

            if target_type:
                query = query.where(UserFavoriteDB.target_type == target_type)

            result = await self.db.execute(query)
            return result.scalar() or 0
        except Exception as e:
            logger.error(f"统计用户收藏失败 (user_id={user_id}): {e}")
            return 0

    async def delete(self, favorite_id: str, user_id: str) -> bool:
        """
        删除收藏

        Args:
            favorite_id: 收藏ID
            user_id: 用户ID（验证所有权）

        Returns:
            是否成功
        """
        try:
            result = await self.db.execute(
                select(UserFavoriteDB).where(
                    UserFavoriteDB.id == favorite_id,
                    UserFavoriteDB.user_id == user_id
                )
            )
            favorite = result.scalar_one_or_none()

            if favorite:
                await self.db.delete(favorite)
                await self.db.commit()
                logger.info(f"收藏删除成功: {favorite_id}")
                return True
            return False
        except Exception as e:
            await self.db.rollback()
            logger.error(f"删除收藏失败 (favorite_id={favorite_id}): {e}")
            return False

    async def delete_by_target(
        self,
        user_id: str,
        target_type: FavoriteType,
        target_id: str
    ) -> bool:
        """
        根据目标删除收藏

        Args:
            user_id: 用户ID
            target_type: 收藏类型
            target_id: 目标ID

        Returns:
            是否成功
        """
        try:
            favorite = await self.get_by_user_and_target(user_id, target_type, target_id)

            if favorite:
                await self.db.delete(favorite)
                await self.db.commit()
                logger.info(f"收藏删除成功: target={target_id}")
                return True
            return False
        except Exception as e:
            await self.db.rollback()
            logger.error(f"删除收藏失败: {e}")
            return False

    async def is_favorited(
        self,
        user_id: str,
        target_type: FavoriteType,
        target_id: str
    ) -> bool:
        """
        检查是否已收藏

        Args:
            user_id: 用户ID
            target_type: 收藏类型
            target_id: 目标ID

        Returns:
            是否已收藏
        """
        favorite = await self.get_by_user_and_target(user_id, target_type, target_id)
        return favorite is not None

    async def count_all(self) -> int:
        """统计所有收藏数量"""
        try:
            result = await self.db.execute(
                select(func.count(UserFavoriteDB.id))
            )
            return result.scalar() or 0
        except Exception as e:
            logger.error(f"统计所有收藏失败: {e}")
            return 0

    @staticmethod
    def to_dict(favorite: UserFavoriteDB) -> dict:
        """
        将数据库模型转换为字典

        Args:
            favorite: 数据库收藏模型

        Returns:
            字典
        """
        return {
            "id": favorite.id,
            "user_id": favorite.user_id,
            "target_type": favorite.target_type.value,
            "target_id": favorite.target_id,
            "title": favorite.title,
            "created_at": favorite.created_at.isoformat() if favorite.created_at else None
        }
