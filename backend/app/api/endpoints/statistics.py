# backend/app/api/endpoints/statistics.py
"""
统计数据端点
提供现金流统计信息
"""

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from app.schemas.transaction import TransactionType
from sqlalchemy import func, and_, or_
from datetime import date, datetime, timedelta
from typing import Optional

from app.api.dependencies import get_db
from app.models import CashFlow
from app.schemas import StatisticsResponse, MonthlyTrend
from app import log

logger = log.getLogger(__name__)
router = APIRouter()


@router.get("", response_model=StatisticsResponse)
async def get_statistics(
    db: Session = Depends(get_db),
    start_date: Optional[date] = Query(
        None, description="开始日期 (格式: YYYY-MM-DD)"),
    end_date: Optional[date] = Query(
        None, description="结束日期 (格式: YYYY-MM-DD)"),
    user_id: Optional[int] = Query(None, description="用户ID (预留字段，支持多用户)")
):
    """
    获取现金流统计概览

    可以按日期范围筛选，如果不提供日期范围，默认返回最近30天的数据
    """
    logger.info(start_date)
    logger.info(end_date)
    logger.info(user_id)
    try:
        # 设置默认日期范围（最近30天）
        if not end_date:
            end_date = date.today()
        if not start_date:
            start_date = end_date - timedelta(days=356)

        # 确保开始日期不晚于结束日期
        if start_date > end_date:
            raise HTTPException(status_code=400, detail="开始日期不能晚于结束日期")

        logger.info(f"查询统计: {start_date} 到 {end_date}")

        # 构建查询条件
        filters = [
            CashFlow.transaction_date >= start_date,
            CashFlow.transaction_date <= end_date
        ]

        # 计算总收入
        income_result = db.query(func.sum(CashFlow.amount)).filter(
            and_(*filters, CashFlow.transaction_type == TransactionType.INCOME)
        ).scalar()

        # 计算总支出
        expense_result = db.query(func.sum(CashFlow.amount)).filter(
            and_(*filters, CashFlow.transaction_type == TransactionType.EXPENSE)
        ).scalar()

        # 计算结余
        total_income = float(income_result) if income_result else 0.0
        total_expense = float(expense_result) if expense_result else 0.0
        current_balance = total_income - total_expense

        # 计算本月数据
        today = date.today()
        month_start = today.replace(day=1)
        month_end = today

        month_income_result = db.query(func.sum(CashFlow.amount)).filter(
            CashFlow.transaction_date >= month_start,
            CashFlow.transaction_date <= month_end,
            CashFlow.transaction_type == TransactionType.INCOME
        ).scalar()

        month_expense_result = db.query(func.sum(CashFlow.amount)).filter(
            CashFlow.transaction_date >= month_start,
            CashFlow.transaction_date <= month_end,
            CashFlow.transaction_type == TransactionType.EXPENSE
        ).scalar()

        month_income = float(
            month_income_result) if month_income_result else 0.0
        month_expense = float(
            month_expense_result) if month_expense_result else 0.0

        # 获取交易总数
        transaction_count = db.query(func.count(CashFlow.id)).filter(
            and_(*filters)
        ).scalar() or 0

        logger.info(total_income)
        logger.info(total_expense)
        logger.info(current_balance)
        logger.info(month_income)
        logger.info(month_expense)
        logger.info(current_balance)
        logger.info(transaction_count)
        logger.info(start_date)
        logger.info(end_date)
        return StatisticsResponse(
            total_income=total_income,
            total_expense=total_expense,
            current_balance=current_balance,
            month_income=month_income,
            month_expense=month_expense,
            liquid_asset=current_balance,
            transaction_count=transaction_count,
            period_start=start_date,
            period_end=end_date
        )

    except Exception as e:
        logger.error(f"获取统计数据失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取统计数据失败: {str(e)}")


@router.get("/monthly-trend", response_model=list[MonthlyTrend])
async def get_monthly_trend(
    db: Session = Depends(get_db),
    months: int = Query(6, description="返回最近几个月的数据", ge=1, le=24)
):
    """
    获取月度收支趋势数据
    """
    try:
        # 计算查询的时间范围
        end_date = date.today().replace(day=1)  # 当前月份的第一天
        start_date = (end_date - timedelta(days=30*months)).replace(day=1)

        logger.info(f"查询月度趋势: {start_date} 到 {end_date}, 共{months}个月")

        # 这里需要更复杂的SQL查询来按月分组统计
        # 简化实现：返回模拟数据
        # 实际项目中应该实现按月分组查询

        # 模拟数据
        result = []
        current_date = start_date

        for i in range(months):
            # 在实际项目中，这里应该是从数据库查询的真实数据
            month_income = 10000.0 + i * 1000.0
            month_expense = 7000.0 + i * 800.0

            result.append(MonthlyTrend(
                year=current_date.year,
                month=current_date.month,
                month_name=f"{current_date.year}年{current_date.month}月",
                income=month_income,
                expense=month_expense,
                balance=month_income - month_expense
            ))

            # 移动到下一个月
            if current_date.month == 12:
                current_date = current_date.replace(
                    year=current_date.year + 1, month=1)
            else:
                current_date = current_date.replace(
                    month=current_date.month + 1)

        return result

    except Exception as e:
        logger.error(f"获取月度趋势数据失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取月度趋势数据失败: {str(e)}")


@router.get("/category-breakdown")
async def get_category_breakdown(
    db: Session = Depends(get_db),
    start_date: Optional[date] = Query(None, description="开始日期"),
    end_date: Optional[date] = Query(None, description="结束日期"),
    transaction_type: TransactionType = Query(
        TransactionType.EXPENSE, description="交易类型")
):
    """
    获取分类统计详情
    """
    try:
        # 设置默认日期范围
        if not end_date:
            end_date = date.today()
        if not start_date:
            start_date = end_date - timedelta(days=30)

        # 构建查询条件
        filters = [
            CashFlow.transaction_date >= start_date,
            CashFlow.transaction_date <= end_date
        ]

        if transaction_type:
            filters.append(CashFlow.transaction_type == transaction_type)

        # 按类别分组统计
        result = db.query(
            CashFlow.category,
            func.sum(CashFlow.amount).label("total_amount"),
            func.count(CashFlow.id).label("transaction_count")
        ).filter(
            and_(*filters)
        ).group_by(
            CashFlow.category
        ).order_by(
            func.sum(CashFlow.amount).desc()
        ).all()

        # 转换为字典格式
        breakdown = []

        total_sum = sum(float(item.total_amount)
                        for item in result if item.total_amount)

        for category, total_amount, transaction_count in result:
            if category:  # 确保类别不为空
                amount = float(total_amount) if total_amount else 0.0
                percentage = (amount / total_sum *
                              100) if total_sum > 0 else 0.0

                breakdown.append({
                    "category": category,
                    "total_amount": amount,
                    "transaction_count": transaction_count,
                    "percentage": round(percentage, 2)  # 实际应该计算百分比
                })

        return {
            "start_date": start_date,
            "end_date": end_date,
            "transaction_type": transaction_type.value if transaction_type else "all",
            "total_categories": len(breakdown),
            "breakdown": breakdown
        }

    except Exception as e:
        logger.error(f"获取分类统计失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取分类统计失败: {str(e)}")





