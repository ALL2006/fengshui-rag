"""
用户数据库模型
SQLAlchemy ORM 模型
"""
from datetime import datetime
from typing import Optional
import enum

from sqlalchemy import String, Boolean, DateTime, Enum as SQLEnum, Text, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class UserRole(str, enum.Enum):
    """用户角色枚举"""
    ADMIN = "admin"
    USER = "user"
    GUEST = "guest"


class UserDB(Base):
    """
    用户数据库模型

    对应 users 表
    """
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(SQLEnum(UserRole), default=UserRole.USER, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    last_login: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    def __repr__(self) -> str:
        return f"<User(id={self.id}, username={self.username}, role={self.role})>"


class ChartType(str, enum.Enum):
    """排盘类型枚举"""
    BAZI = "bazi"
    LIUYAO = "liuyao"
    MEIHUA = "meihua"


class ChartHistoryDB(Base):
    """
    排盘历史数据库模型

    存储用户的排盘历史记录
    """
    __tablename__ = "chart_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), index=True, nullable=False)
    chart_type: Mapped[ChartType] = mapped_column(SQLEnum(ChartType), nullable=False)
    chart_data: Mapped[str] = mapped_column(Text, nullable=False)  # JSON 存储完整排盘数据
    name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # 姓名或问事
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self) -> str:
        return f"<ChartHistory(id={self.id}, user_id={self.user_id}, type={self.chart_type})>"


class FavoriteType(str, enum.Enum):
    """收藏类型枚举"""
    KNOWLEDGE = "knowledge"
    CASE = "case"
    CHART = "chart"


class UserFavoriteDB(Base):
    """
    用户收藏数据库模型

    存储用户的收藏记录
    """
    __tablename__ = "user_favorites"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), index=True, nullable=False)
    target_type: Mapped[FavoriteType] = mapped_column(SQLEnum(FavoriteType), nullable=False)
    target_id: Mapped[str] = mapped_column(String(100), nullable=False)  # 收藏目标的ID
    title: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)  # 收藏项标题（方便显示）
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self) -> str:
        return f"<UserFavorite(id={self.id}, user_id={self.user_id}, type={self.target_type})>"


class UserSettingsDB(Base):
    """
    用户设置数据库模型

    存储用户的个人设置
    """
    __tablename__ = "user_settings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), unique=True, index=True, nullable=False)
    theme: Mapped[str] = mapped_column(String(20), default="system", nullable=False)  # light/dark/system
    notifications_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    language: Mapped[str] = mapped_column(String(10), default="zh-CN", nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self) -> str:
        return f"<UserSettings(id={self.id}, user_id={self.user_id})>"
