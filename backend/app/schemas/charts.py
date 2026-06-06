from typing import List
from datetime import date
from pydantic import BaseModel, Field, ConfigDict

# ==================== 图表数据模型 ====================


class ChartTrendData(BaseModel):
    """趋势图表数据模型"""
    period_labels: List[str] = Field(..., description="时间段标签")
    income_series: List[float] = Field(..., description="收入数据序列")
    expense_series: List[float] = Field(..., description="支出数据序列")
    start_date: date = Field(..., description="开始日期")
    end_date: date = Field(..., description="结束日期")
    group_by: str = Field(..., description="分组方式")


class ChartCategoryData(BaseModel):
    """分类图表数据模型"""
    categories: List[str] = Field(..., description="类别列表")
    amounts: List[float] = Field(..., description="金额列表")
    counts: List[int] = Field(..., description="交易数量列表")
    total_amount: float = Field(..., description="总金额")
    total_count: int = Field(..., description="总交易数")
    transaction_type: str = Field(..., description="交易类型")
    start_date: date = Field(..., description="开始日期")
    end_date: date = Field(..., description="结束日期")
