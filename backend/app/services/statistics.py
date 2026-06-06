from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, and_
from datetime import date, timedelta
from dateutil.relativedelta import relativedelta

from app import log
from app.models import CashFlow
from app.schemas.transaction import TransactionType

logger = log.getLogger(__name__)

# ==================== 统计计算函数 ====================


def calculate_statistics(
    db: Session,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None
) -> Dict[str, Any]:
    """
    计算现金流统计信息

    Args:
        db: 数据库会话
        start_date: 开始日期
        end_date: 结束日期

    Returns:
        Dict[str, Any]: 统计信息字典
    """
    try:
        # 设置默认日期范围
        if not end_date:
            end_date = date.today()
        if not start_date:
            start_date = end_date - timedelta(days=30)

        # 构建基础过滤条件
        base_filters = [
            CashFlow.transaction_date >= start_date,
            CashFlow.transaction_date <= end_date
        ]

        # 计算总收入
        total_income = db.query(func.sum(CashFlow.amount)).filter(
            and_(*base_filters, CashFlow.transaction_type == TransactionType.INCOME)
        ).scalar() or 0.0

        # 计算总支出
        total_expense = db.query(func.sum(CashFlow.amount)).filter(
            and_(*base_filters, CashFlow.transaction_type ==
                 TransactionType.EXPENSE)
        ).scalar() or 0.0

        # 计算当前结余
        current_balance = float(total_income) - float(total_expense)

        # 计算交易总数
        transaction_count = db.query(func.count(CashFlow.id)).filter(
            and_(*base_filters)
        ).scalar() or 0

        # 计算日均数据
        days_count = (end_date - start_date).days + 1
        daily_avg_income = float(total_income) / \
            days_count if days_count > 0 else 0.0
        daily_avg_expense = float(total_expense) / \
            days_count if days_count > 0 else 0.0

        return {
            "total_income": float(total_income),
            "total_expense": float(total_expense),
            "current_balance": current_balance,
            "transaction_count": transaction_count,
            "daily_avg_income": round(daily_avg_income, 2),
            "daily_avg_expense": round(daily_avg_expense, 2),
            "period_start": start_date,
            "period_end": end_date,
            "period_days": days_count
        }
    except Exception as e:
        logger.error(f"计算统计信息失败: {str(e)}")
        raise


def calculate_monthly_trend(db: Session, months: int = 6) -> List[Dict[str, Any]]:
    """
    计算月度趋势数据

    Args:
        db: 数据库会话
        months: 要计算的月数

    Returns:
        List[Dict[str, Any]]: 月度趋势数据列表
    """
    try:
        result = []

        # 计算每个月的开始和结束日期
        today = date.today()

        for i in range(months):
            # 计算月份
            month_date = today.replace(day=1) - relativedelta(months=i)
            month_start = month_date.replace(day=1)

            if month_date.month == 12:
                month_end = month_date.replace(
                    year=month_date.year + 1, month=1, day=1) - timedelta(days=1)
            else:
                month_end = month_date.replace(
                    month=month_date.month + 1, day=1) - timedelta(days=1)

            # 计算该月的收入
            month_income = db.query(func.sum(CashFlow.amount)).filter(
                and_(
                    CashFlow.transaction_date >= month_start,
                    CashFlow.transaction_date <= month_end,
                    CashFlow.transaction_type == TransactionType.INCOME
                )
            ).scalar() or 0.0

            # 计算该月的支出
            month_expense = db.query(func.sum(CashFlow.amount)).filter(
                and_(
                    CashFlow.transaction_date >= month_start,
                    CashFlow.transaction_date <= month_end,
                    CashFlow.transaction_type == TransactionType.EXPENSE
                )
            ).scalar() or 0.0

            result.append({
                "year": month_date.year,
                "month": month_date.month,
                "month_name": f"{month_date.year}年{month_date.month}月",
                "income": float(month_income),
                "expense": float(month_expense),
                "balance": float(month_income) - float(month_expense)
            })

        # 按时间正序排列
        result.sort(key=lambda x: (x["year"], x["month"]))

        return result
    except Exception as e:
        logger.error(f"计算月度趋势数据失败: {str(e)}")
        raise


def calculate_category_breakdown(
    db: Session,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    transaction_type: TransactionType = TransactionType.EXPENSE
) -> List[Dict[str, Any]]:
    """
    计算分类统计详情

    Args:
        db: 数据库会话
        start_date: 开始日期
        end_date: 结束日期
        transaction_type: 交易类型，默认按支出统计（用于饼图）

    Returns:
        List[Dict[str, Any]]: 分类统计详情列表
    """
    try:
        # 设置默认日期范围
        if not end_date:
            end_date = date.today()
        if not start_date:
            start_date = end_date - timedelta(days=30)

        # 构建过滤条件
        filters = [
            CashFlow.transaction_date >= start_date,
            CashFlow.transaction_date <= end_date,
            CashFlow.transaction_type == transaction_type
        ]

        # 按类别分组统计
        query = db.query(
            CashFlow.category,
            func.sum(CashFlow.amount).label("total_amount"),
            func.count(CashFlow.id).label("transaction_count")
        ).filter(
            and_(*filters)
        ).group_by(
            CashFlow.category
        ).order_by(
            func.sum(CashFlow.amount).desc()
        )

        result = query.all()

        # 计算总金额（用于计算百分比）
        total_sum = sum(float(item.total_amount)
                        for item in result if item.total_amount)

        # 转换为字典格式
        breakdown = []
        for item in result:
            if item.category:  # 确保类别不为空
                amount = float(item.total_amount) if item.total_amount else 0.0
                percentage = (amount / total_sum *
                              100) if total_sum > 0 else 0.0

                breakdown.append({
                    "category": item.category,
                    "total_amount": amount,
                    "transaction_count": item.transaction_count,
                    "percentage": round(percentage, 2)
                })

        return breakdown
    except Exception as e:
        logger.error(f"计算分类统计详情失败: {str(e)}")
        raise

# ==================== 数据导入相关函数 ====================


def get_recent_imports(db: Session, limit: int = 10) -> List[Dict[str, Any]]:
    """
    获取最近的数据导入批次

    Args:
        db: 数据库会话
        limit: 返回批次数量

    Returns:
        List[Dict[str, Any]]: 导入批次列表
    """
    try:
        result = db.query(
            CashFlow.import_batch,
            func.min(CashFlow.created_at).label("first_import"),
            func.max(CashFlow.created_at).label("last_import"),
            func.count(CashFlow.id).label("transaction_count"),
            func.sum(CashFlow.amount).filter(CashFlow.transaction_type ==
                                             TransactionType.INCOME).label("total_income"),
            func.sum(CashFlow.amount).filter(CashFlow.transaction_type ==
                                             TransactionType.EXPENSE).label("total_expense")
        ).filter(
            CashFlow.import_batch.isnot(None)
        ).group_by(
            CashFlow.import_batch
        ).order_by(
            desc(func.max(CashFlow.created_at))
        ).limit(limit).all()

        imports = []
        for item in result:
            imports.append({
                "import_batch": item.import_batch,
                "first_import": item.first_import,
                "last_import": item.last_import,
                "transaction_count": item.transaction_count or 0,
                "total_income": float(item.total_income) if item.total_income else 0.0,
                "total_expense": float(item.total_expense) if item.total_expense else 0.0
            })

        return imports
    except Exception as e:
        logger.error(f"获取最近导入批次失败: {str(e)}")
        raise
