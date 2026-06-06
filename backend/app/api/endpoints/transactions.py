# backend/app/api/endpoints/transactions.py
"""
交易记录端点
提供现金流交易记录的CRUD操作
"""

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from app.schemas.transaction import TransactionType
from sqlalchemy import desc, asc, and_, or_
from typing import Optional, List
from datetime import date, datetime

from app import crud
from app.api.dependencies import get_db
from app.models import CashFlow
from app.schemas import (
    TransactionCreate,
    TransactionResponse,
    TransactionUpdate,
    TransactionListResponse
)
from app import log

logger = log.getLogger(__name__)
router = APIRouter()


@router.get("", response_model=TransactionListResponse)
async def get_transactions(
    db: Session = Depends(get_db),
    skip: int = Query(0, description="跳过记录数（用于分页）"),
    limit: int = Query(100, description="返回记录数（用于分页）", le=1000),
    start_date: Optional[date] = Query(None, description="开始日期"),
    end_date: Optional[date] = Query(None, description="结束日期"),
    transaction_type: Optional[TransactionType] = Query(
        None, description="交易类型"),
    category: Optional[str] = Query(None, description="类别"),
    counterparty: Optional[str] = Query(None, description="对方/商家"),
    amount_min: Optional[float] = Query(None, description="最小金额"),
    amount_max: Optional[float] = Query(None, description="最大金额"),
    sort_by: str = Query("date", description="排序字段: date, amount, category"),
    sort_order: str = Query("desc", description="排序顺序: asc, desc")
):
    """
    获取交易记录列表
    支持分页、筛选和排序
    """
    try:
        # 构建查询过滤器
        filters = []
        
        if start_date:
            filters.append(CashFlow.transaction_date >= start_date)
        if end_date:
            filters.append(CashFlow.transaction_date <= end_date)
        if transaction_type:
            filters.append(CashFlow.transaction_type == transaction_type)
        if category:
            filters.append(CashFlow.category == category)
        if counterparty:
            filters.append(CashFlow.counterparty.like(f"%{counterparty}%"))
        if amount_min is not None:
            filters.append(CashFlow.amount >= amount_min)
        if amount_max is not None:
            filters.append(CashFlow.amount <= amount_max)

        # 构建排序
        sort_column = {
            "date": CashFlow.transaction_date,
            "amount": CashFlow.amount,
            "category": CashFlow.category
        }.get(sort_by, CashFlow.transaction_date)

        sort_func = desc if sort_order.lower() == "desc" else asc

        # 查询交易记录
        transactions = crud.get_transactions(
            db,
            filters=filters,
            skip=skip,
            limit=limit,
            order_by=sort_func(sort_column)
        )

        # 查询总数
        total = crud.count_transactions(db, filters=filters)

        logger.info(total)
        logger.info(transactions)

        return TransactionListResponse(
            transactions=[TransactionResponse.from_orm(
                t) for t in transactions],
            total=total,
            skip=skip,
            limit=limit
        )

    except Exception as e:
        logger.error(f"获取交易记录失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取交易记录失败: {str(e)}")


@router.get("/{transaction_id}", response_model=TransactionResponse)
async def get_transaction(
    transaction_id: int,
    db: Session = Depends(get_db)
):
    """
    获取单个交易记录详情
    """
    transaction = crud.get_transaction(db, transaction_id)
    if not transaction:
        raise HTTPException(status_code=404, detail="交易记录不存在")

    return TransactionResponse.from_orm(transaction)


@router.post("", response_model=TransactionResponse, status_code=201)
async def create_transaction(
    transaction: TransactionCreate,
    db: Session = Depends(get_db)
):
    """
    创建新的交易记录
    """
    try:
        return crud.create_cashflow(db, transaction)
    except Exception as e:
        logger.error(f"创建交易记录失败: {str(e)}")
        raise HTTPException(status_code=400, detail=f"创建交易记录失败: {str(e)}")


@router.put("/{transaction_id}", response_model=TransactionResponse)
async def update_transaction(
    transaction_id: int,
    transaction_update: TransactionUpdate,
    db: Session = Depends(get_db)
):
    """
    更新交易记录
    """
    try:
        transaction = crud.update_transaction(
            db, transaction_id, transaction_update
        )
        if not transaction:
            raise HTTPException(status_code=404, detail="交易记录不存在")

        return TransactionResponse.from_orm(transaction)
    except Exception as e:
        logger.error(f"更新交易记录失败: {str(e)}")
        raise HTTPException(status_code=400, detail=f"更新交易记录失败: {str(e)}")


@router.delete("/{transaction_id}")
async def delete_transaction(
    transaction_id: int,
    db: Session = Depends(get_db)
):
    """
    删除交易记录
    """
    try:
        success = crud.delete_transaction(db, transaction_id)
        if not success:
            raise HTTPException(status_code=404, detail="交易记录不存在")

        return {"message": "交易记录已删除", "transaction_id": transaction_id}
    except Exception as e:
        logger.error(f"删除交易记录失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"删除交易记录失败: {str(e)}")


@router.get("/recent/imports")
async def get_recent_imports(
    db: Session = Depends(get_db),
    limit: int = Query(10, description="返回最近导入批次数量")
):
    """
    获取最近的数据导入批次
    """
    try:
        # 查询不重复的导入批次
        import_batches = db.query(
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

        result = []
        for batch in import_batches:
            result.append({
                "import_batch": batch.import_batch,
                "first_import": batch.first_import,
                "last_import": batch.last_import,
                "transaction_count": batch.transaction_count or 0,
                "total_income": float(batch.total_income) if batch.total_income else 0.0,
                "total_expense": float(batch.total_expense) if batch.total_expense else 0.0
            })

        return {
            "imports": result,
            "total_imports": len(result)
        }

    except Exception as e:
        logger.error(f"获取导入记录失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取导入记录失败: {str(e)}")


