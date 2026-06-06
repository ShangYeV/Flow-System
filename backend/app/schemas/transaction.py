from typing import Optional, List
from datetime import date, datetime
from pydantic import BaseModel, Field, field_validator, field_serializer, ConfigDict, ValidationInfo
from enum import Enum
import json

# ==================== 枚举定义 ====================


class TransactionType(str, Enum):
    """交易类型枚举"""
    INCOME = "INCOME"
    EXPENSE = "EXPENSE"

    @classmethod
    def _missing_(cls, value):
        """兼容旧数据中的中文枚举值"""
        mapping = {
            "收入": cls.INCOME,
            "支出": cls.EXPENSE,
        }
        if value in mapping:
            return mapping[value]
        return super()._missing_(value)


# ==================== 现金流交易模型 ====================


class TransactionBase(BaseModel):
    """交易记录基础模型"""
    transaction_date: date = Field(..., description="交易日期")
    transaction_type: TransactionType = Field(..., description="交易类型")
    amount: float = Field(..., gt=0, description="金额，必须大于0")
    category: Optional[str] = Field("其他", description="类别")
    counterparty: Optional[str] = Field(None, description="对方/商家")
    description: Optional[str] = Field(None, description="备注")

    @field_validator('amount')
    def validate_amount(cls, v: Optional[float]) -> Optional[float]:
        """验证金额格式"""
        if v <= 0:
            raise ValueError('金额必须大于0')
        return round(v, 2)  # 保留两位小数

    @field_serializer('transaction_type')
    def serialize_transaction_type(self, value: TransactionType) -> str:
        """序列化时保持中文输出"""
        mapping = {
            TransactionType.INCOME: "收入",
            TransactionType.EXPENSE: "支出",
        }
        return mapping.get(value, value.value)


class TransactionCreate(TransactionBase):
    """创建交易记录请求模型"""
    import_batch: Optional[str] = Field(None, description="导入批次号")


class TransactionUpdate(BaseModel):
    """更新交易记录请求模型（所有字段可选）"""
    transaction_date: Optional[date] = Field(None, description="交易日期")
    transaction_type: Optional[TransactionType] = Field(
        None, description="交易类型")
    amount: Optional[float] = Field(None, gt=0, description="金额")
    category: Optional[str] = Field(None, description="类别")
    counterparty: Optional[str] = Field(None, description="对方/商家")
    description: Optional[str] = Field(None, description="备注")

    @field_validator('amount')
    def validate_amount(cls, v: Optional[float]) -> Optional[float]:
        if v is not None and v <= 0:
            raise ValueError('金额必须大于0')
        return v


class TransactionResponse(TransactionBase):
    """交易记录响应模型"""
    id: int = Field(..., description="记录ID")
    import_batch: Optional[str] = Field(None, description="导入批次号")
    created_at: datetime = Field(..., description="创建时间")

    model_config = ConfigDict(
        from_attributes=True,
        json_encoders={
            datetime: lambda v: v.strftime('%Y-%m-%d %H:%M:%S'),
            date: lambda v: v.strftime('%Y-%m-%d')
        }
    )


# ==================== 分页和列表响应模型 ====================


class PaginationParams(BaseModel):
    """分页参数模型"""
    skip: int = Field(0, ge=0, description="跳过记录数")
    limit: int = Field(100, ge=1, le=1000, description="返回记录数")


class TransactionListResponse(BaseModel):
    """交易记录列表响应模型"""
    transactions: List[TransactionResponse] = Field(..., description="交易记录列表")
    total: int = Field(..., description="总记录数")
    skip: int = Field(0, description="跳过的记录数")
    limit: int = Field(100, description="返回的记录数")

# ==================== 过滤查询模型 ====================


class TransactionFilter(BaseModel):
    """交易记录过滤器模型"""
    start_date: Optional[date] = Field(None, description="开始日期")
    end_date: Optional[date] = Field(None, description="结束日期")
    transaction_type: Optional[TransactionType] = Field(
        None, description="交易类型")
    category: Optional[str] = Field(None, description="类别")
    counterparty: Optional[str] = Field(None, description="对方/商家")
    amount_min: Optional[float] = Field(None, ge=0, description="最小金额")
    amount_max: Optional[float] = Field(None, ge=0, description="最大金额")

    @field_validator('end_date')
    def validate_date_range(cls, v: Optional[date], info: ValidationInfo) -> Optional[date]:
        """验证结束日期不早于开始日期"""
        if (start_date := info.data.get('start_date')) and v:
            if v < start_date:
                raise ValueError('结束日期不能早于开始日期')
        return v


