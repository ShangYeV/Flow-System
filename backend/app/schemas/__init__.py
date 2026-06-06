"""
Pydantic数据模型定义
用于API请求验证和响应序列化
"""
from .transaction import (
    TransactionType,
    TransactionBase,
    TransactionCreate,
    TransactionUpdate,
    TransactionResponse,
    PaginationParams,
    TransactionListResponse,
    TransactionFilter
)
from .statistics import (
    StatisticsResponse,
    MonthlyTrend
)
from .charts import (
    ChartTrendData,
    ChartCategoryData
)
from .upload import (
    UploadResponse,
    UploadTaskStatus,
    ImportBatch,
    ErrorResponse
)
from .health import (
    HealthCheckResponse
)


# ==================== 导出所有模型 ====================


__all__ = [
    # 枚举

    "TransactionType",

    # 交易模型
    "TransactionBase",
    "TransactionCreate",
    "TransactionUpdate",
    "TransactionResponse",

    # 分页模型
    "PaginationParams",
    "TransactionListResponse",

    # 统计模型
    "StatisticsResponse",
    "MonthlyTrend",

    # 图表模型
    "ChartTrendData",
    "ChartCategoryData",

    # 文件上传模型
    "UploadResponse",
    "UploadTaskStatus",

    # 健康检查模型
    "HealthCheckResponse",

    # 数据导入批次模型
    "ImportBatch",

    # 过滤查询模型
    "TransactionFilter",

    # 错误响应模型
    "ErrorResponse"
]
