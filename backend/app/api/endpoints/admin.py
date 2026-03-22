"""
管理后台 API 端点

提供管理员相关的接口：
- 用户管理
- 系统统计
"""
from typing import Optional
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.user import UserInDB, UserRole
from app.models.schemas import (
    AdminUserResponse,
    AdminUserListResponse,
    AdminStatsResponse,
)
from app.middleware.auth_middleware import require_admin
from app.repositories.user_repository import UserRepository
from app.repositories.chart_repository import ChartRepository
from app.repositories.favorite_repository import FavoriteRepository
from app.core.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


# ==================== 用户管理 ====================

@router.get("/users", response_model=AdminUserListResponse)
async def list_users(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    role: Optional[str] = Query(None, description="角色筛选: admin/user/guest"),
    is_active: Optional[bool] = Query(None, description="状态筛选"),
    search: Optional[str] = Query(None, description="搜索用户名或邮箱"),
    current_user: UserInDB = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    获取用户列表

    管理员接口，返回用户列表，支持分页和筛选
    """
    try:
        user_repo = UserRepository(db)
        chart_repo = ChartRepository(db)
        favorite_repo = FavoriteRepository(db)

        # 获取用户列表
        users = await user_repo.list_users(
            skip=(page - 1) * page_size,
            limit=page_size
        )

        # 筛选
        filtered_users = []
        for user in users:
            # 角色筛选
            if role and user.role.value != role:
                continue
            # 状态筛选
            if is_active is not None and user.is_active != is_active:
                continue
            # 搜索筛选
            if search:
                search_lower = search.lower()
                if (search_lower not in user.username.lower() and
                    (not user.email or search_lower not in user.email.lower())):
                    continue

            filtered_users.append(user)

        # 获取总数
        total = await user_repo.count_users()

        # 构建响应
        items = []
        for user in filtered_users:
            chart_count = await chart_repo.count_by_user(user.id)
            favorite_count = await favorite_repo.count_by_user(user.id)

            items.append(AdminUserResponse(
                id=user.id,
                username=user.username,
                email=user.email,
                role=user.role.value,
                is_active=user.is_active,
                created_at=user.created_at,
                last_login=user.last_login,
                chart_count=chart_count,
                favorite_count=favorite_count
            ))

        return AdminUserListResponse(
            total=total,
            page=page,
            page_size=page_size,
            items=items
        )
    except Exception as e:
        logger.error(f"获取用户列表失败: {e}")
        raise HTTPException(status_code=500, detail="获取用户列表失败")


@router.get("/users/{user_id}", response_model=AdminUserResponse)
async def get_user_detail(
    user_id: str,
    current_user: UserInDB = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    获取用户详情

    管理员接口，返回指定用户的详细信息
    """
    try:
        user_repo = UserRepository(db)
        chart_repo = ChartRepository(db)
        favorite_repo = FavoriteRepository(db)

        user = await user_repo.get_by_id(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="用户不存在")

        chart_count = await chart_repo.count_by_user(user.id)
        favorite_count = await favorite_repo.count_by_user(user.id)

        return AdminUserResponse(
            id=user.id,
            username=user.username,
            email=user.email,
            role=user.role.value,
            is_active=user.is_active,
            created_at=user.created_at,
            last_login=user.last_login,
            chart_count=chart_count,
            favorite_count=favorite_count
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取用户详情失败: {e}")
        raise HTTPException(status_code=500, detail="获取用户详情失败")


@router.post("/users/{user_id}/deactivate")
async def deactivate_user(
    user_id: str,
    current_user: UserInDB = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    禁用用户

    管理员接口，禁用指定用户
    """
    try:
        user_repo = UserRepository(db)

        # 不能禁用自己
        if user_id == current_user.id:
            raise HTTPException(status_code=400, detail="不能禁用自己")

        # 不能禁用其他管理员
        target_user = await user_repo.get_by_id(user_id)
        if not target_user:
            raise HTTPException(status_code=404, detail="用户不存在")

        if target_user.role == UserRole.ADMIN:
            raise HTTPException(status_code=403, detail="不能禁用其他管理员")

        success = await user_repo.deactivate(user_id)
        if not success:
            raise HTTPException(status_code=500, detail="禁用失败")

        logger.info(f"管理员 {current_user.username} 禁用了用户 {target_user.username}")

        return {"message": "用户已禁用", "success": True}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"禁用用户失败: {e}")
        raise HTTPException(status_code=500, detail="禁用用户失败")


@router.post("/users/{user_id}/activate")
async def activate_user(
    user_id: str,
    current_user: UserInDB = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    激活用户

    管理员接口，激活指定用户
    """
    try:
        user_repo = UserRepository(db)

        target_user = await user_repo.get_by_id(user_id)
        if not target_user:
            raise HTTPException(status_code=404, detail="用户不存在")

        # 更新用户状态
        target_user.is_active = True
        await db.commit()

        logger.info(f"管理员 {current_user.username} 激活了用户 {target_user.username}")

        return {"message": "用户已激活", "success": True}
    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"激活用户失败: {e}")
        raise HTTPException(status_code=500, detail="激活用户失败")


# ==================== 系统统计 ====================

@router.get("/stats", response_model=AdminStatsResponse)
async def get_system_stats(
    current_user: UserInDB = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    获取系统统计

    管理员接口，返回系统统计数据
    """
    try:
        user_repo = UserRepository(db)
        chart_repo = ChartRepository(db)
        favorite_repo = FavoriteRepository(db)

        # 统计数据
        total_users = await user_repo.count_users()
        total_charts = await chart_repo.count_all()
        total_favorites = await favorite_repo.count_all()

        # 活跃用户（有排盘或收藏的用户）
        # 简化：这里用有 last_login 的用户数量
        # TODO: 实现更精确的活跃用户统计

        # 今日统计
        charts_today = await chart_repo.count_today()

        # 今日新用户（简化处理）
        users_today = 0  # TODO: 实现今日新用户统计

        return AdminStatsResponse(
            total_users=total_users,
            active_users=total_users,  # 简化处理
            total_charts=total_charts,
            total_favorites=total_favorites,
            users_today=users_today,
            charts_today=charts_today
        )
    except Exception as e:
        logger.error(f"获取系统统计失败: {e}")
        raise HTTPException(status_code=500, detail="获取系统统计失败")


@router.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "ok", "service": "admin"}
