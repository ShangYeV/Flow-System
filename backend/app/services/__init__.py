# 业务逻辑层
from .excel_parser import ExcelParser
from .statistics import (
    calculate_statistics,
    calculate_monthly_trend,
    calculate_category_breakdown,
    get_recent_imports

)

# ==================== 快捷函数导出 ====================

# 统计计算
calculate_statistics = calculate_statistics
calculate_monthly_trend = calculate_monthly_trend
calculate_category_breakdown = calculate_category_breakdown

# 数据导入
get_recent_imports = get_recent_imports

# 导出所有函数
__all__ = [
    "ExcelParser",
    # 统计计算
    "calculate_statistics",
    "calculate_monthly_trend",
    "calculate_category_breakdown",

    # 数据导入
    "get_recent_imports"
]
