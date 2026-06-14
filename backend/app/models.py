from sqlalchemy import Column, Integer, Numeric, String, Date, TIMESTAMP, CheckConstraint, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
from typing import Dict, Any
from enum import Enum
from datetime import date

Base = declarative_base()

class TransactionType(Enum):
    INCOME = '收入'
    EXPENSE = '支出'

class CashFlow(Base):
    """流水记录表"""
    __tablename__ = "cash_flow"
    __table_args__ = (
        CheckConstraint('amount > 0', name='check_amount_positive'),
    )

    id = Column(Integer, primary_key=True, autoincrement=True, comment="主键ID")
    transaction_date  = Column(Date, nullable=False, index=True, comment="交易日期")
    amount = Column(Numeric(12, 2), nullable=False, comment="交易金额")
    transaction_type = Column(String(10), nullable=False, comment="交易类型：收入/支出")
    category = Column(String(50), nullable=False, comment="交易类别")
    description = Column(String(500), nullable=True, comment="交易描述")
    counterparty = Column(String(100), nullable=True, comment="交易对方")
    import_batch = Column(String(50), nullable=True, index=True, comment="导入批次号")
    created_at = Column(TIMESTAMP, server_default=func.now(), comment="创建时间")

    def __repr__(self):
        return f"<CashFlow(id={self.id}, transaction_date={self.transaction_date}, amount={self.amount}, transaction_type={self.transaction_type})>"
    
def createCashFlow(data:Dict[str, Any])->CashFlow:
    flow = CashFlow()
    valid_fields = ['transaction_date', 'amount', 'transaction_type', 
                    'category', 'description', 'counterparty', 'import_batch']
    
    setattr(flow, 'import_batch', date.today())
    for key, value in data.items():
        if key in valid_fields:
            if key == 'transaction_type' and isinstance(value, TransactionType):
                setattr(flow, key, value.value)
            else:
                setattr(flow, key, value)
                
    return flow
