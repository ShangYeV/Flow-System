# test_v2_compliance.py
import sys
from datetime import date, datetime
from typing import get_type_hints


def check_v2_compliance():
    """检查所有模型是否符合 Pydantic V2 规范"""

    print("=== Pydantic V2 兼容性检查 ===\n")

    # 测试 transaction 模块
    print("1. 检查 transaction.py")
    from schemas import (
        TransactionBase, TransactionResponse,
        TransactionUpdate, TransactionFilter
    )

    # 检查是否使用 model_config
    if hasattr(TransactionResponse, 'model_config'):
        print("   ✅ TransactionResponse 使用 model_config")
    else:
        print("   ❌ TransactionResponse 缺少 model_config")

    # 检查验证器类型提示
    import inspect
    validator = TransactionUpdate.validate_amount
    sig = inspect.signature(validator)
    if len(sig.parameters) >= 2:
        print("   ✅ 验证器有足够的参数")
    else:
        print("   ❌ 验证器参数不足")

    # 测试 statistics 模块
    print("\n2. 检查 statistics.py")
    from schemas import StatisticsResponse

    if hasattr(StatisticsResponse, 'model_config'):
        config = StatisticsResponse.model_config
        if 'json_schema_extra' in config:
            print("   ✅ 使用 json_schema_extra 配置")
        else:
            print("   ⚠️ 缺少 json_schema_extra 配置")
    else:
        print("   ❌ 缺少 model_config")

    # 测试序列化
    print("\n3. 测试 V2 序列化方法")
    try:
        stat = StatisticsResponse(
            total_income=1000.0,
            total_expense=500.0,
            current_balance=500.0,
            month_income=1000.0,
            month_expense=500.0,
            liquid_asset=500.0,
            transaction_count=10,
            period_start=date(2024, 1, 1),
            period_end=date(2024, 1, 31)
        )

        # 使用 V2 方法
        json_str = stat.model_dump_json()
        print(f"   ✅ 使用 model_dump_json() 成功: {json_str[:80]}...")

    except Exception as e:
        print(f"   ❌ 序列化失败: {e}")

    print("\n" + "="*50)
    print("检查完成！")
    print("="*50)


if __name__ == "__main__":
    check_v2_compliance()
