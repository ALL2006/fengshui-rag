"""
用户设置数据访问层
Repository 模式封装数据库操作
"""
from typing import Optional
from datetime import datetime
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_user import UserSettingsDB
from app.core.logger import get_logger

logger = get_logger(__name__)


class SettingsRepository:
    """
    用户设置仓库

    封装用户设置相关的数据库操作
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_user(self, user_id: str) -> Optional[UserSettingsDB]:
        """
        根据用户ID获取设置

        Args:
            user_id: 用户ID

        Returns:
            用户设置或 None
        """
        try:
            result = await self.db.execute(
                select(UserSettingsDB).where(UserSettingsDB.user_id == user_id)
            )
            return result.scalar_one_or_none()
        except Exception as e:
            logger.error(f"获取用户设置失败 (user_id={user_id}): {e}")
            return None

    async def get_or_create(self, user_id: str) -> UserSettingsDB:
        """
        获取或创建用户设置

        如果设置不存在，创建默认设置

        Args:
            user_id: 用户ID

        Returns:
            用户设置
        """
        try:
            settings = await self.get_by_user(user_id)

            if not settings:
                settings = UserSettingsDB(
                    id=str(uuid.uuid4()),
                    user_id=user_id,
                    theme="system",
                    notifications_enabled=True,
                    language="zh-CN",
                    updated_at=datetime.utcnow()
                )
                self.db.add(settings)
                await self.db.commit()
                await self.db.refresh(settings)
                logger.info(f"用户设置创建成功: {user_id}")

            return settings
        except Exception as e:
            await self.db.rollback()
            logger.error(f"获取或创建用户设置失败 (user_id={user_id}): {e}")
            raise

    async def update(
        self,
        user_id: str,
        theme: Optional[str] = None,
        notifications_enabled: Optional[bool] = None,
        language: Optional[str] = None
    ) -> Optional[UserSettingsDB]:
        """
        更新用户设置

        Args:
            user_id: 用户ID
            theme: 主题
            notifications_enabled: 是否启用通知
            language: 语言

        Returns:
            更新后的设置或 None
        """
        try:
            settings = await self.get_or_create(user_id)

            if theme is not None:
                settings.theme = theme
            if notifications_enabled is not None:
                settings.notifications_enabled = notifications_enabled
            if language is not None:
                settings.language = language

            settings.updated_at = datetime.utcnow()

            await self.db.commit()
            await self.db.refresh(settings)

            logger.info(f"用户设置更新成功: {user_id}")
            return settings
        except Exception as e:
            await self.db.rollback()
            logger.error(f"更新用户设置失败 (user_id={user_id}): {e}")
            return None

    async def delete(self, user_id: str) -> bool:
        """
        删除用户设置

        Args:
            user_id: 用户ID

        Returns:
            是否成功
        """
        try:
            settings = await self.get_by_user(user_id)

            if settings:
                await self.db.delete(settings)
                await self.db.commit()
                logger.info(f"用户设置删除成功: {user_id}")
                return True
            return False
        except Exception as e:
            await self.db.rollback()
            logger.error(f"删除用户设置失败 (user_id={user_id}): {e}")
            return False

    @staticmethod
    def to_dict(settings: UserSettingsDB) -> dict:
        """
        将数据库模型转换为字典

        Args:
            settings: 数据库用户设置模型

        Returns:
            字典
        """
        return {
            "theme": settings.theme,
            "notifications_enabled": settings.notifications_enabled,
            "language": settings.language,
            "updated_at": settings.updated_at.isoformat() if settings.updated_at else None
        }
