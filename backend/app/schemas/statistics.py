from datetime import date
from pydantic import BaseModel, Field, ConfigDict

# ==================== 统计模型 ====================


class StatisticsResponse(BaseModel):
    """统计信息响应模型"""
    total_income: float = Field(..., description="总收入")
    total_expense: float = Field(..., description="总支出")
    current_balance: float = Field(..., description="当前结余")
    month_income: float = Field(..., description="本月收入")
    month_expense: float = Field(..., description="本月支出")
    liquid_asset: float = Field(..., description="流动资产")
    transaction_count: int = Field(..., description="交易总数")
    period_start: date = Field(..., description="统计开始日期")
    period_end: date = Field(..., description="统计结束日期")

    model_config = ConfigDict(
        json_encoders={
            date: lambda v: v.strftime('%Y-%m-%d')
        },
        json_schema_extra={
            "example": {
                "total_income": 38520.50,
                "total_expense": 28475.30,
                "current_balance": 10045.20,
                "month_income": 15000.00,
                "month_expense": 8500.00,
                "liquid_asset": 10045.20,
                "transaction_count": 156,
                "period_start": "2024-01-01",
                "period_end": "2024-01-31"
            }
        }
    )


class MonthlyTrend(BaseModel):
    """月度趋势数据模型"""
    year: int = Field(..., description="年份")
    month: int = Field(..., description="月份")
    month_name: str = Field(..., description="月份名称")
    income: float = Field(..., description="收入")
    expense: float = Field(..., description="支出")
    balance: float = Field(..., description="结余")

