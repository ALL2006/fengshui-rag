"""
八字排盘 API 端点

提供八字排盘和分析功能
"""
from fastapi import APIRouter, Depends, HTTPException

from app.models.schemas import (
    BaziChartRequest,
    BaziChartResponse,
    BaziAnalyzeRequest,
    BaziAnalyzeResponse,
)
from app.models.user import UserInDB
from app.middleware.auth_middleware import get_current_active_user, get_optional_user
from app.services.bazi_service import get_bazi_service, BaziService

router = APIRouter()


@router.post("/chart", response_model=BaziChartResponse)
async def create_bazi_chart(
    request: BaziChartRequest,
    current_user: UserInDB = Depends(get_optional_user),
    service: BaziService = Depends(get_bazi_service)
):
    """
    创建八字命盘

    根据出生时间排出四柱八字，包括：
    - 四柱（年月日时）
    - 五行统计
    - 十神
    - 神煞
    - 大运
    - 流年

    Args:
        request: 出生信息
            - name: 姓名（可选）
            - gender: 性别 male/female
            - birth_type: 历法类型 solar/lunar
            - birth_year: 出生年
            - birth_month: 出生月
            - birth_day: 出生日
            - birth_hour: 出生时（0-23）
            - birth_minute: 出生分（0-59）

    Returns:
        完整的八字命盘数据
    """
    # 参数验证
    if request.birth_year < 1900 or request.birth_year > 2100:
        raise HTTPException(status_code=400, detail="出生年份应在1900-2100年之间")

    if request.birth_month < 1 or request.birth_month > 12:
        raise HTTPException(status_code=400, detail="出生月份应在1-12月之间")

    if request.birth_day < 1 or request.birth_day > 31:
        raise HTTPException(status_code=400, detail="出生日期应在1-31日之间")

    if request.birth_hour < 0 or request.birth_hour > 23:
        raise HTTPException(status_code=400, detail="出生时辰应在0-23时之间")

    if request.gender not in ['male', 'female']:
        raise HTTPException(status_code=400, detail="性别应为 male 或 female")

    if request.birth_type not in ['solar', 'lunar']:
        raise HTTPException(status_code=400, detail="历法类型应为 solar 或 lunar")

    try:
        result = service.create_chart(
            gender=request.gender,
            birth_year=request.birth_year,
            birth_month=request.birth_month,
            birth_day=request.birth_day,
            birth_hour=request.birth_hour,
            birth_minute=request.birth_minute,
            birth_type=request.birth_type,
            name=request.name,
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"排盘失败: {str(e)}")


@router.post("/analyze", response_model=BaziAnalyzeResponse)
async def analyze_bazi_chart(
    request: BaziAnalyzeRequest,
    current_user: UserInDB = Depends(get_current_active_user),
    service: BaziService = Depends(get_bazi_service)
):
    """
    分析八字命盘

    提供深度命理分析，包括：
    - 日主强弱
    - 格局分析
    - 用神喜忌
    - 性格特征
    - 事业方向
    - 感情婚姻
    - 健康提示

    需要认证。

    Args:
        request: 分析请求
            - chart_id: 已有命盘ID
            - birth_data: 或直接传入出生信息
            - analysis_type: 分析类型 full/basic/career/marriage

    Returns:
        命理分析报告
    """
    if not request.chart_id and not request.birth_data:
        raise HTTPException(status_code=400, detail="需要提供 chart_id 或 birth_data")

    try:
        # 如果提供了出生数据，先创建命盘
        chart_id = request.chart_id
        if not chart_id and request.birth_data:
            chart = service.create_chart(
                gender=request.birth_data.gender,
                birth_year=request.birth_data.birth_year,
                birth_month=request.birth_data.birth_month,
                birth_day=request.birth_data.birth_day,
                birth_hour=request.birth_data.birth_hour,
                birth_minute=request.birth_data.birth_minute,
                birth_type=request.birth_data.birth_type,
                name=request.birth_data.name,
            )
            chart_id = chart['chart_id']

        result = service.analyze_chart(chart_id, request.analysis_type)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


@router.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "ok", "service": "bazi"}
