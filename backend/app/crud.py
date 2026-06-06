"""
数据库CRUD操作模块
提供对数据模型的增删改查操作
"""

from typing import List, Optional, Dict, Any, Tuple, Union
from sqlalchemy.orm import Session
from sqlalchemy import func, desc, and_
from sqlalchemy.sql.expression import ColumnElement
from sqlalchemy.sql.elements import BinaryExpression
from pydantic import BaseModel

from app import log
from app.models import CashFlow, createCashFlow
from app.schemas import TransactionCreate, TransactionUpdate, TransactionFilter

logger = log.getLogger(__name__)


def _build_filter_conditions(filter_obj: TransactionFilter) -> List[BinaryExpression]:
    """
    构建过滤条件列表

    Args:
        filter_obj: 过滤条件对象

    Returns:
        过滤条件列表
    """
    conditions = []

    # 日期范围过滤
    if filter_obj.start_date:
        conditions.append(CashFlow.transaction_date >= filter_obj.start_date)
    if filter_obj.end_date:
        conditions.append(CashFlow.transaction_date <= filter_obj.end_date)

    # 交易类型过滤
    if filter_obj.transaction_type:
        conditions.append(CashFlow.transaction_type ==
                          filter_obj.transaction_type)

    # 金额范围过滤
    if filter_obj.amount_min is not None:
        conditions.append(CashFlow.amount >= filter_obj.amount_min)
    if filter_obj.amount_max is not None:
        conditions.append(CashFlow.amount <= filter_obj.amount_max)

    # 其他字段过滤
    if filter_obj.category:
        conditions.append(CashFlow.category == filter_obj.category)

    # 使用安全的LIKE查询
    if filter_obj.counterparty:
        conditions.append(CashFlow.counterparty.contains(
            filter_obj.counterparty))

    return conditions

# ==================== 现金流交易CRUD操作 ====================


class TransactionCRUD:
    """现金流交易记录的CRUD操作类"""

    @staticmethod
    def get_transaction(db: Session, transaction_id: int) -> Optional[CashFlow]:
        """
        根据ID获取单个交易记录

        Args:
            db: 数据库会话
            transaction_id: 交易记录ID

        Returns:
            CashFlow: 交易记录对象，如果不存在则返回None
        """
        try:
            return db.query(CashFlow).filter(CashFlow.id == transaction_id).first()
        except Exception as e:
            logger.error(f"获取交易记录失败 (ID: {transaction_id}): {str(e)}")
            raise

    @staticmethod
    def get_transactions(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        filters: Optional[List[BinaryExpression]] = None,
        order_by: Optional[ColumnElement] = None
    ) -> List[CashFlow]:
        """
        获取交易记录列表

        Args:
            db: 数据库会话
            skip: 跳过记录数
            limit: 返回记录数
            filters: 过滤条件列表
            order_by: 排序条件

        Returns:
            List[CashFlow]: 交易记录列表
        """
        try:
            query = db.query(CashFlow)
            # 应用过滤条件 - SQLAlchemy 2.0 安全方式
            if filters:
                # 如果有多个条件，使用 and_
                if len(filters) > 1:
                    query = query.filter(and_(*filters))
                # 如果只有一个条件，直接使用
                elif len(filters) == 1:
                    query = query.filter(filters[0])
                # 如果为空列表，不添加任何条件

            # 应用排序
            if order_by is not None:
                query = query.order_by(order_by)
            else:
                # 默认按日期倒序、ID倒序排序
                query = query.order_by(
                    desc(CashFlow.transaction_date),
                    desc(CashFlow.id)
                )

            # 应用分页
            query = query.offset(skip).limit(limit)

            return query.all()
        except Exception as e:
            logger.error(f"获取交易记录列表失败: {str(e)}")
            raise

    @staticmethod
    def create_cashflow(db: Session, cashflow_in: Union[Dict[str, Any], BaseModel]) -> CashFlow:
        """
        创建新的现金流记录

        Args:
            db: 数据库会话
            cashflow_in: 交易记录数据

        Returns:
            CashFlow: 创建的交易记录对象
        """
        try:
            # 转换Pydantic模型为字典（如果传入的是模型）预留 正常上传数据是 DICT
            if isinstance(cashflow_in, BaseModel):
                cashflow_data = cashflow_in.model_dump(exclude_unset=True)
                db_cashflow = CashFlow(**cashflow_data)
            else:
                db_cashflow = createCashFlow(cashflow_in.copy())

            # 创建数据库对象

            # 添加到数据库
            db.add(db_cashflow)
            db.commit()
            db.refresh(db_cashflow)

            logger.info(
                f"创建交易记录成功: ID={db_cashflow.id}, 金额={db_cashflow.amount}")
            return db_cashflow
        except Exception as e:
            db.rollback()
            logger.error(f"创建交易记录失败: {cashflow_data}, 错误: {str(e)}")
            raise

    @staticmethod
    def batch_create_cashflows(
        db: Session,
        cashflows: List[Dict[str, Any]]
    ) -> Tuple[int, List[str]]:
        """
        批量创建现金流记录

        Args:
            db: 数据库会话
            cashflows: 交易记录数据列表

        Returns:
            Tuple[int, List[str]]: (成功数量, 错误信息列表)
        """
        success_count = 0
        errors = []

        try:
            for cashflow_data in cashflows:
                try:
                    db_cashflow = CashFlow(**cashflow_data)
                    db.add(db_cashflow)
                    success_count += 1
                except Exception as e:
                    errors.append(f"记录保存失败: {str(e)[:100]}")

            db.commit()
            logger.info(f"批量创建交易记录完成: 成功{success_count}条, 失败{len(errors)}条")
            return success_count, errors

        except Exception as e:
            db.rollback()
            logger.error(f"批量创建交易记录失败: {str(e)}")
            raise

    @staticmethod
    def update_transaction(
        db: Session,
        transaction_id: int,
        transaction_update: TransactionUpdate
    ) -> Optional[CashFlow]:
        """
        更新交易记录

        Args:
            db: 数据库会话
            transaction_id: 交易记录ID
            transaction_update: 更新数据

        Returns:
            CashFlow: 更新后的交易记录对象，如果不存在则返回None
        """
        try:
            # 获取现有记录
            db_transaction = db.query(CashFlow).filter(
                CashFlow.id == transaction_id
            ).first()
            if not db_transaction:
                logger.warning(f"交易记录不存在: ID={transaction_id}")
                return None

            # 获取更新数据（排除未设置的字段）
            update_data = transaction_update.model_dump(exclude_unset=True)

            # 更新字段
            for field, value in update_data.items():
                setattr(db_transaction, field, value)

            db.commit()
            db.refresh(db_transaction)

            logger.info(f"更新交易记录成功: ID={transaction_id}")
            return db_transaction
        except Exception as e:
            db.rollback()
            logger.error(f"更新交易记录失败 (ID: {transaction_id}): {str(e)}")
            raise

    @staticmethod
    def delete_transaction(db: Session, transaction_id: int) -> bool:
        """
        删除交易记录

        Args:
            db: 数据库会话
            transaction_id: 交易记录ID

        Returns:
            bool: 删除成功返回True，否则返回False
        """
        try:
            db_transaction = db.query(CashFlow).filter(
                CashFlow.id == transaction_id
            ).first()
            if not db_transaction:
                logger.warning(f"交易记录不存在: ID={transaction_id}")
                return False

            db.delete(db_transaction)
            db.commit()

            logger.info(f"删除交易记录成功: ID={transaction_id}")
            return True
        except Exception as e:
            db.rollback()
            logger.error(f"删除交易记录失败 (ID: {transaction_id}): {str(e)}")
            raise

    @staticmethod
    def count_transactions(
        db: Session,
        filters: Optional[List[BinaryExpression]] = None
    ) -> int:
        """
        统计交易记录数量

        Args:
            db: 数据库会话
            filters: 过滤条件列表

        Returns:
            int: 交易记录数量
        """
        try:
            query = db.query(func.count(CashFlow.id))

            # 安全处理过滤条件
            if filters:
                if len(filters) > 1:
                    query = query.filter(and_(*filters))
                elif len(filters) == 1:
                    query = query.filter(filters[0])

            result = query.scalar()
            return result if result is not None else 0
        except Exception as e:
            logger.error(f"统计交易记录数量失败: {str(e)}")
            raise

    @staticmethod
    def get_transactions_by_filter(
        db: Session,
        transaction_filter: TransactionFilter,
        skip: int = 0,
        limit: int = 100
    ) -> List[CashFlow]:
        """
        根据过滤条件获取交易记录

        Args:
            db: 数据库会话
            transaction_filter: 过滤条件
            skip: 跳过记录数
            limit: 返回记录数

        Returns:
            List[CashFlow]: 交易记录列表
        """
        try:
            # 使用辅助函数构建过滤条件
            filters = _build_filter_conditions(transaction_filter)

            return TransactionCRUD.get_transactions(
                db,
                skip=skip,
                limit=limit,
                filters=filters
            )
        except Exception as e:
            logger.error(f"根据过滤条件获取交易记录失败: {str(e)}")
            raise


# 交易记录CRUD操作
get_transaction = TransactionCRUD.get_transaction
get_transactions = TransactionCRUD.get_transactions
create_cashflow = TransactionCRUD.create_cashflow
batch_create_cashflows = TransactionCRUD.batch_create_cashflows
update_transaction = TransactionCRUD.update_transaction
delete_transaction = TransactionCRUD.delete_transaction
count_transactions = TransactionCRUD.count_transactions
get_transactions_by_filter = TransactionCRUD.get_transactions_by_filter


# 导出所有函数
__all__ = [
    "TransactionCRUD",
    # 交易记录CRUD操作
    "get_transaction",
    "get_transactions",
    "create_cashflow",
    "batch_create_cashflows",
    "update_transaction",
    "delete_transaction",
    "count_transactions",
    "get_transactions_by_filter",
]
