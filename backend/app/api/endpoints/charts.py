# backend/app/api/endpoints/charts.py
"""
图表数据端点
为前端图表提供格式化数据
"""

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from app.schemas.transaction import TransactionType
from sqlalchemy import func, extract, and_
from datetime import date, datetime, timedelta
from typing import Optional, List

from app.api.dependencies import get_db
from app.models import CashFlow
from app import log

logger = log.getLogger(__name__)
router = APIRouter()


@router.get("/trend")
async def get_chart_trend_data(
    db: Session = Depends(get_db),
    start_date: Optional[date] = Query(None, description="开始日期"),
    end_date: Optional[date] = Query(None, description="结束日期"),
    group_by: str = Query("month", description="分组方式: day, week, month")
):
    """
    获取趋势图表数据
    可以按天、周、月分组
    """
    logger.info(start_date)
    logger.info(end_date)
    logger.info(group_by)
    try:
        # 设置默认日期范围
        if not end_date:
            end_date = date.today()
        if not start_date:
            if group_by == "day":
                start_date = end_date - timedelta(days=30)
            elif group_by == "week":
                start_date = end_date - timedelta(weeks=12)
            else:  # month
                start_date = end_date - timedelta(days=365*2)

        # 根据分组方式构建查询
        if group_by == "day":
            # 按天分组
            date_expr = func.date_format(CashFlow.transaction_date, "%Y-%m-%d")
            date_label = func.date_format(CashFlow.transaction_date, "%m/%d")
        elif group_by == "week":
            # 按周分组
            date_expr = func.date_format(CashFlow.transaction_date, "%Y-%U")
            date_label = func.concat(
                func.year(CashFlow.transaction_date), "年 第",
                func.week(CashFlow.transaction_date, 1), "周"
            )
        else:  # month
            # 按月分组
            date_expr = func.date_format(CashFlow.transaction_date, "%Y-%m")
            date_label = func.concat(
                func.year(CashFlow.transaction_date), "年",
                func.month(CashFlow.transaction_date), "月"
            )

        # 查询收入数据
        income_query = db.query(
            date_expr.label("period"),
            date_label.label("period_label"),
            func.sum(CashFlow.amount).label("total_amount")
        ).filter(
            and_(
                CashFlow.transaction_date >= start_date,
                CashFlow.transaction_date <= end_date,
                CashFlow.transaction_type == TransactionType.INCOME
            )
        ).group_by(
            date_expr, date_label
        ).order_by(
            date_expr
        )

        # 查询支出数据
        expense_query = db.query(
            date_expr.label("period"),
            date_label.label("period_label"),
            func.sum(CashFlow.amount).label("total_amount")
        ).filter(
            and_(
                CashFlow.transaction_date >= start_date,
                CashFlow.transaction_date <= end_date,
                CashFlow.transaction_type == TransactionType.EXPENSE
            )
        ).group_by(
            date_expr, date_label
        ).order_by(
            date_expr
        )

        income_data = income_query.all()
        expense_data = expense_query.all()

        # 转换为前端图表需要的格式
        periods = sorted(set(
            [item.period for item in income_data] + [item.period for item in expense_data]))

        income_series = []
        expense_series = []

        for period in periods:
            # 查找该期间的收入
            income_item = next(
                (item for item in income_data if item.period == period), None)
            income_series.append(
                float(income_item.total_amount) if income_item else 0.0)

            # 查找该期间的支出
            expense_item = next(
                (item for item in expense_data if item.period == period), None)
            expense_series.append(
                float(expense_item.total_amount) if expense_item else 0.0)

        # 获取标签
        period_labels = []
        for period in periods:
            # 从任意一个数据集中获取标签
            item = next(
                (item for item in income_data if item.period == period), None)
            if not item:
                item = next(
                    (item for item in expense_data if item.period == period), None)
            period_labels.append(item.period_label if item else period)

        logger.info(period_labels)
        logger.info(income_series)
        logger.info(expense_series)
        logger.info(start_date)
        logger.info(end_date)
        logger.info(group_by)

        return {
            "period_labels": period_labels,  # 时间标签数组
            "income_series": income_series,  # 收入数据数组
            "expense_series": expense_series,# 支出数据数组
            "start_date": start_date,
            "end_date": end_date,
            "group_by": group_by
        }

    except Exception as e:
        logger.error(f"获取趋势图表数据失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取趋势图表数据失败: {str(e)}")


@router.get("/category")
async def get_chart_category_data(
    db: Session = Depends(get_db),
    start_date: Optional[date] = Query(None, description="开始日期"),
    end_date: Optional[date] = Query(None, description="结束日期"),
    transaction_type: TransactionType = Query(
        TransactionType.EXPENSE, description="交易类型"),
    limit: int = Query(10, description="返回类别数量", le=20)
):
    """
    获取分类图表数据（用于饼图/柱状图）
    """
    logger.info(start_date)
    logger.info(end_date)
    logger.info(transaction_type)
    logger.info(limit)
    try:
        # 设置默认日期范围
        if not end_date:
            end_date = date.today()
        if not start_date:
            start_date = end_date - timedelta(days=365*2)

        # 按类别分组统计
        category_data = db.query(
            CashFlow.category,
            func.sum(CashFlow.amount).label("total_amount"),
            func.count(CashFlow.id).label("transaction_count")
        ).filter(
            and_(
                CashFlow.transaction_date >= start_date,
                CashFlow.transaction_date <= end_date,
                CashFlow.transaction_type == transaction_type
            )
        ).group_by(
            CashFlow.category
        ).order_by(
            func.sum(CashFlow.amount).desc()
        ).limit(limit).all()

        # 转换为前端图表需要的格式
        categories = []
        amounts = []
        counts = []

        for item in category_data:
            if item.category:  # 确保类别不为空
                categories.append(item.category)
                amounts.append(float(item.total_amount))
                counts.append(item.transaction_count)

        logger.info(categories)  # 类别名称数组
        logger.info(amounts)     # 各类别金额数组
        logger.info(counts)      # 各类别金额数组
        logger.info(sum(amounts) if amounts else 0.0)
        logger.info(sum(counts) if counts else 0)
        logger.info(transaction_type.value)
        logger.info(start_date)
        logger.info(end_date)

        return {
            "categories": categories,
            "amounts": amounts,
            "counts": counts,
            "total_amount": sum(amounts) if amounts else 0.0,
            "total_count": sum(counts) if counts else 0,
            "transaction_type": transaction_type.value,
            "start_date": start_date,
            "end_date": end_date
        }

    except Exception as e:
        logger.error(f"获取分类图表数据失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取分类图表数据失败: {str(e)}")


@router.get("/comparison")
async def get_comparison_data(
    db: Session = Depends(get_db),
    period1_start: date = Query(..., description="第一个期间开始日期"),
    period1_end: date = Query(..., description="第一个期间结束日期"),
    period2_start: date = Query(..., description="第二个期间开始日期"),
    period2_end: date = Query(..., description="第二个期间结束日期")
):
    """
    获取两个期间的对比数据
    """
    try:
        # 计算第一个期间的统计数据
        period1_income = db.query(func.sum(CashFlow.amount)).filter(
            and_(
                CashFlow.transaction_date >= period1_start,
                CashFlow.transaction_date <= period1_end,
                CashFlow.transaction_type == TransactionType.INCOME
            )
        ).scalar() or 0.0

        period1_expense = db.query(func.sum(CashFlow.amount)).filter(
            and_(
                CashFlow.transaction_date >= period1_start,
                CashFlow.transaction_date <= period1_end,
                CashFlow.transaction_type == TransactionType.EXPENSE
            )
        ).scalar() or 0.0

        # 计算第二个期间的统计数据
        period2_income = db.query(func.sum(CashFlow.amount)).filter(
            and_(
                CashFlow.transaction_date >= period2_start,
                CashFlow.transaction_date <= period2_end,
                CashFlow.transaction_type == TransactionType.INCOME
            )
        ).scalar() or 0.0

        period2_expense = db.query(func.sum(CashFlow.amount)).filter(
            and_(
                CashFlow.transaction_date >= period2_start,
                CashFlow.transaction_date <= period2_end,
                CashFlow.transaction_type == TransactionType.EXPENSE
            )
        ).scalar() or 0.0

        # 计算变化百分比
        income_change = 0.0
        if float(period1_income) > 0:
            income_change = (
                (float(period2_income) - float(period1_income)) / float(period1_income)) * 100

        expense_change = 0.0
        if float(period1_expense) > 0:
            expense_change = (
                (float(period2_expense) - float(period1_expense)) / float(period1_expense)) * 100

        return {
            "period1": {
                "start": period1_start,
                "end": period1_end,
                "income": float(period1_income),
                "expense": float(period1_expense),
                "balance": float(period1_income) - float(period1_expense)
            },
            "period2": {
                "start": period2_start,
                "end": period2_end,
                "income": float(period2_income),
                "expense": float(period2_expense),
                "balance": float(period2_income) - float(period2_expense)
            },
            "comparison": {
                "income_change": income_change,
                "expense_change": expense_change,
                "income_diff": float(period2_income) - float(period1_income),
                "expense_diff": float(period2_expense) - float(period1_expense)
            }
        }

    except Exception as e:
        logger.error(f"获取对比数据失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取对比数据失败: {str(e)}")


