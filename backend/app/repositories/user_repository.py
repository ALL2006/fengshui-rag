"""
用户数据访问层
Repository 模式封装数据库操作
"""
from typing import Optional
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db_user import UserDB, UserRole
from app.models.user import UserInDB
from app.core.logger import get_logger

logger = get_logger(__name__)


class UserRepository:
    """
    用户仓库

    封装用户相关的数据库操作
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_by_username(self, username: str) -> Optional[UserInDB]:
        """
        根据用户名获取用户

        Args:
            username: 用户名

        Returns:
            UserInDB 或 None
        """
        try:
            result = await self.db.execute(
                select(UserDB).where(UserDB.username == username)
            )
            user = result.scalar_one_or_none()

            if user:
                return self._to_pydantic(user)
            return None
        except Exception as e:
            logger.error(f"获取用户失败 (username={username}): {e}")
            return None

    async def get_by_id(self, user_id: str) -> Optional[UserInDB]:
        """
        根据用户ID获取用户

        Args:
            user_id: 用户ID

        Returns:
            UserInDB 或 None
        """
        try:
            result = await self.db.execute(
                select(UserDB).where(UserDB.id == user_id)
            )
            user = result.scalar_one_or_none()

            if user:
                return self._to_pydantic(user)
            return None
        except Exception as e:
            logger.error(f"获取用户失败 (user_id={user_id}): {e}")
            return None

    async def get_by_email(self, email: str) -> Optional[UserInDB]:
        """
        根据邮箱获取用户

        Args:
            email: 邮箱地址

        Returns:
            UserInDB 或 None
        """
        try:
            result = await self.db.execute(
                select(UserDB).where(UserDB.email == email)
            )
            user = result.scalar_one_or_none()

            if user:
                return self._to_pydantic(user)
            return None
        except Exception as e:
            logger.error(f"获取用户失败 (email={email}): {e}")
            return None

    async def create(self, user: UserInDB) -> UserInDB:
        """
        创建新用户

        Args:
            user: 用户数据

        Returns:
            创建的用户
        """
        try:
            db_user = UserDB(
                id=user.id,
                username=user.username,
                email=user.email,
                hashed_password=user.hashed_password,
                role=user.role,
                is_active=user.is_active,
                created_at=user.created_at,
                last_login=user.last_login
            )

            self.db.add(db_user)
            await self.db.commit()
            await self.db.refresh(db_user)

            logger.info(f"用户创建成功: {user.username}")
            return self._to_pydantic(db_user)
        except Exception as e:
            await self.db.rollback()
            logger.error(f"创建用户失败: {e}")
            raise

    async def update_last_login(self, user_id: str) -> bool:
        """
        更新最后登录时间

        Args:
            user_id: 用户ID

        Returns:
            是否成功
        """
        try:
            result = await self.db.execute(
                select(UserDB).where(UserDB.id == user_id)
            )
            user = result.scalar_one_or_none()

            if user:
                user.last_login = datetime.utcnow()
                await self.db.commit()
                return True
            return False
        except Exception as e:
            await self.db.rollback()
            logger.error(f"更新登录时间失败: {e}")
            return False

    async def update_password(self, user_id: str, hashed_password: str) -> bool:
        """
        更新用户密码

        Args:
            user_id: 用户ID
            hashed_password: 新的密码哈希

        Returns:
            是否成功
        """
        try:
            result = await self.db.execute(
                select(UserDB).where(UserDB.id == user_id)
            )
            user = result.scalar_one_or_none()

            if user:
                user.hashed_password = hashed_password
                await self.db.commit()
                return True
            return False
        except Exception as e:
            await self.db.rollback()
            logger.error(f"更新密码失败: {e}")
            return False

    async def deactivate(self, user_id: str) -> bool:
        """
        禁用用户

        Args:
            user_id: 用户ID

        Returns:
            是否成功
        """
        try:
            result = await self.db.execute(
                select(UserDB).where(UserDB.id == user_id)
            )
            user = result.scalar_one_or_none()

            if user:
                user.is_active = False
                await self.db.commit()
                return True
            return False
        except Exception as e:
            await self.db.rollback()
            logger.error(f"禁用用户失败: {e}")
            return False

    async def list_users(self, skip: int = 0, limit: int = 100) -> list[UserInDB]:
        """
        列出用户

        Args:
            skip: 跳过数量
            limit: 返回数量限制

        Returns:
            用户列表
        """
        try:
            result = await self.db.execute(
                select(UserDB).offset(skip).limit(limit)
            )
            users = result.scalars().all()
            return [self._to_pydantic(u) for u in users]
        except Exception as e:
            logger.error(f"列出用户失败: {e}")
            return []

    async def count_users(self) -> int:
        """
        统计用户数量

        Returns:
            用户总数
        """
        try:
            from sqlalchemy import func
            result = await self.db.execute(
                select(func.count(UserDB.id))
            )
            return result.scalar() or 0
        except Exception as e:
            logger.error(f"统计用户失败: {e}")
            return 0

    @staticmethod
    def _to_pydantic(user: UserDB) -> UserInDB:
        """
        将 SQLAlchemy 模型转换为 Pydantic 模型

        Args:
            user: 数据库用户模型

        Returns:
            Pydantic 用户模型
        """
        return UserInDB(
            id=user.id,
            username=user.username,
            email=user.email,
            hashed_password=user.hashed_password,
            role=user.role,
            is_active=user.is_active,
            created_at=user.created_at,
            last_login=user.last_login
        )
