"""
用户 API 端点

提供用户相关的接口：
- 个人信息管理
- 排盘历史
- 收藏管理
- 用户设置
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.user import UserInDB
from app.models.schemas import (
    UserProfileResponse,
    UserProfileUpdate,
    ChartHistoryResponse,
    ChartHistoryListResponse,
    UserFavoriteResponse,
    UserFavoriteListResponse,
    UserFavoriteCreate,
    UserSettingsResponse,
    UserSettingsUpdate,
)
from app.models.db_user import ChartType, FavoriteType
from app.middleware.auth_middleware import get_current_active_user
from app.repositories.user_repository import UserRepository
from app.repositories.chart_repository import ChartRepository
from app.repositories.favorite_repository import FavoriteRepository
from app.repositories.settings_repository import SettingsRepository
from app.core.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


# ==================== 用户信息 ====================

@router.get("/profile", response_model=UserProfileResponse)
async def get_profile(
    current_user: UserInDB = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    获取用户信息

    返回当前登录用户的详细信息，包括统计数据
    """
    try:
        # 获取统计数据
        chart_repo = ChartRepository(db)
        favorite_repo = FavoriteRepository(db)

        chart_count = await chart_repo.count_by_user(current_user.id)
        favorite_count = await favorite_repo.count_by_user(current_user.id)

        return UserProfileResponse(
            id=current_user.id,
            username=current_user.username,
            email=current_user.email,
            role=current_user.role.value,
            is_active=current_user.is_active,
            created_at=current_user.created_at,
            last_login=current_user.last_login,
            stats={
                "questions": 0,  # TODO: 实现问答统计
                "charts": chart_count,
                "favorites": favorite_count
            }
        )
    except Exception as e:
        logger.error(f"获取用户信息失败: {e}")
        raise HTTPException(status_code=500, detail="获取用户信息失败")


@router.put("/profile", response_model=UserProfileResponse)
async def update_profile(
    update_data: UserProfileUpdate,
    current_user: UserInDB = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    更新用户信息

    目前仅支持更新邮箱
    """
    try:
        user_repo = UserRepository(db)

        # 检查邮箱是否已被使用
        if update_data.email:
            existing_user = await user_repo.get_by_email(update_data.email)
            if existing_user and existing_user.id != current_user.id:
                raise HTTPException(status_code=400, detail="邮箱已被使用")

        # 更新用户信息
        # TODO: 实现用户信息更新
        return await get_profile(current_user, db)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新用户信息失败: {e}")
        raise HTTPException(status_code=500, detail="更新用户信息失败")


# ==================== 排盘历史 ====================

@router.get("/charts", response_model=ChartHistoryListResponse)
async def get_chart_history(
    chart_type: Optional[str] = Query(None, description="排盘类型筛选: bazi/liuyao/meihua"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    current_user: UserInDB = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    获取排盘历史

    返回当前用户的排盘历史记录，支持分页和类型筛选
    """
    try:
        chart_repo = ChartRepository(db)

        # 转换类型
        ct = None
        if chart_type:
            try:
                ct = ChartType(chart_type)
            except ValueError:
                raise HTTPException(status_code=400, detail="无效的排盘类型")

        # 获取数据
        charts = await chart_repo.get_by_user(
            user_id=current_user.id,
            chart_type=ct,
            page=page,
            page_size=page_size
        )

        total = await chart_repo.count_by_user(current_user.id, ct)

        items = [ChartHistoryResponse(
            id=chart.id,
            chart_type=chart.chart_type.value,
            chart_data=ChartRepository.to_dict(chart).get("chart_data", {}),
            name=chart.name,
            created_at=chart.created_at
        ) for chart in charts]

        return ChartHistoryListResponse(
            total=total,
            page=page,
            page_size=page_size,
            items=items
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取排盘历史失败: {e}")
        raise HTTPException(status_code=500, detail="获取排盘历史失败")


@router.delete("/charts/{chart_id}")
async def delete_chart_history(
    chart_id: str,
    current_user: UserInDB = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    删除排盘历史

    删除指定的排盘历史记录
    """
    try:
        chart_repo = ChartRepository(db)
        success = await chart_repo.delete(chart_id, current_user.id)

        if not success:
            raise HTTPException(status_code=404, detail="排盘记录不存在或无权删除")

        return {"message": "删除成功", "success": True}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除排盘历史失败: {e}")
        raise HTTPException(status_code=500, detail="删除排盘历史失败")


# ==================== 收藏管理 ====================

@router.get("/favorites", response_model=UserFavoriteListResponse)
async def get_favorites(
    target_type: Optional[str] = Query(None, description="收藏类型筛选: knowledge/case/chart"),
    current_user: UserInDB = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    获取收藏列表

    返回当前用户的收藏列表
    """
    try:
        favorite_repo = FavoriteRepository(db)

        # 转换类型
        tt = None
        if target_type:
            try:
                tt = FavoriteType(target_type)
            except ValueError:
                raise HTTPException(status_code=400, detail="无效的收藏类型")

        # 获取数据
        favorites = await favorite_repo.get_by_user(current_user.id, tt)
        total = await favorite_repo.count_by_user(current_user.id, tt)

        items = [UserFavoriteResponse(
            id=fav.id,
            target_type=fav.target_type.value,
            target_id=fav.target_id,
            title=fav.title,
            created_at=fav.created_at
        ) for fav in favorites]

        return UserFavoriteListResponse(total=total, items=items)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取收藏列表失败: {e}")
        raise HTTPException(status_code=500, detail="获取收藏列表失败")


@router.post("/favorites", response_model=UserFavoriteResponse)
async def add_favorite(
    data: UserFavoriteCreate,
    current_user: UserInDB = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    添加收藏

    将指定内容添加到收藏
    """
    try:
        favorite_repo = FavoriteRepository(db)

        # 转换类型
        try:
            tt = FavoriteType(data.target_type)
        except ValueError:
            raise HTTPException(status_code=400, detail="无效的收藏类型")

        # 检查是否已收藏
        existing = await favorite_repo.get_by_user_and_target(
            current_user.id, tt, data.target_id
        )
        if existing:
            raise HTTPException(status_code=400, detail="已收藏")

        # 创建收藏
        favorite = await favorite_repo.create(
            user_id=current_user.id,
            target_type=tt,
            target_id=data.target_id,
            title=data.title
        )

        return UserFavoriteResponse(
            id=favorite.id,
            target_type=favorite.target_type.value,
            target_id=favorite.target_id,
            title=favorite.title,
            created_at=favorite.created_at
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"添加收藏失败: {e}")
        raise HTTPException(status_code=500, detail="添加收藏失败")


@router.delete("/favorites/{favorite_id}")
async def remove_favorite(
    favorite_id: str,
    current_user: UserInDB = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    取消收藏

    删除指定的收藏
    """
    try:
        favorite_repo = FavoriteRepository(db)
        success = await favorite_repo.delete(favorite_id, current_user.id)

        if not success:
            raise HTTPException(status_code=404, detail="收藏不存在或无权删除")

        return {"message": "取消收藏成功", "success": True}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"取消收藏失败: {e}")
        raise HTTPException(status_code=500, detail="取消收藏失败")


# ==================== 用户设置 ====================

@router.get("/settings", response_model=UserSettingsResponse)
async def get_settings(
    current_user: UserInDB = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    获取用户设置

    返回当前用户的个人设置
    """
    try:
        settings_repo = SettingsRepository(db)
        settings = await settings_repo.get_or_create(current_user.id)

        return UserSettingsResponse(
            theme=settings.theme,
            notifications_enabled=settings.notifications_enabled,
            language=settings.language,
            updated_at=settings.updated_at
        )
    except Exception as e:
        logger.error(f"获取用户设置失败: {e}")
        raise HTTPException(status_code=500, detail="获取用户设置失败")


@router.put("/settings", response_model=UserSettingsResponse)
async def update_settings(
    update_data: UserSettingsUpdate,
    current_user: UserInDB = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    更新用户设置

    更新当前用户的个人设置
    """
    try:
        settings_repo = SettingsRepository(db)
        settings = await settings_repo.update(
            user_id=current_user.id,
            theme=update_data.theme,
            notifications_enabled=update_data.notifications_enabled,
            language=update_data.language
        )

        if not settings:
            raise HTTPException(status_code=500, detail="更新设置失败")

        return UserSettingsResponse(
            theme=settings.theme,
            notifications_enabled=settings.notifications_enabled,
            language=settings.language,
            updated_at=settings.updated_at
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新用户设置失败: {e}")
        raise HTTPException(status_code=500, detail="更新用户设置失败")
