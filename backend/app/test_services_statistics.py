# test_statistics_fix.py
from database import get_db_context
from models import CashFlow, Base, TransactionType
from services.statistics import (
    calculate_statistics,
    calculate_category_breakdown,
    calculate_monthly_trend
)
import sys
from datetime import date, timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
sys.path.insert(0, '.')


def test_fixed_statistics():
    """测试修正后的统计函数"""
    print("=== 测试修正后的统计函数 ===\n")

    # 创建内存数据库
    engine = create_engine('sqlite:///:memory:')
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()

    try:
        # 插入测试数据
        test_transactions = [
            # 收入
            CashFlow(
                transaction_date=date(2024, 1, 15),
                transaction_type=TransactionType.INCOME,
                amount=1000.0,
                category="工资"
            ),
            CashFlow(
                transaction_date=date(2024, 1, 20),
                transaction_type=TransactionType.INCOME,
                amount=500.0,
                category="兼职"
            ),
            # 支出
            CashFlow(
                transaction_date=date(2024, 1, 16),
                transaction_type=TransactionType.EXPENSE,
                amount=300.0,
                category="餐饮"
            ),
            CashFlow(
                transaction_date=date(2024, 1, 18),
                transaction_type=TransactionType.EXPENSE,
                amount=200.0,
                category="交通"
            ),
        ]

        for t in test_transactions:
            db.add(t)
        db.commit()

        # 测试1：统计口径一致性
        print("1. 测试统计口径一致性...")
        stats = calculate_statistics(
            db,
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31)
        )

        print(f"   查询周期: {stats['period_start']} 到 {stats['period_end']}")
        print(f"   总收入: {stats['total_income']} (应为1500.0)")
        print(f"   总支出: {stats['total_expense']} (应为500.0)")
        print(f"   当前结余: {stats['current_balance']} (应为1000.0)")
        print(f"   交易总数: {stats['transaction_count']} (应为4)")

        # 验证
        assert stats['total_income'] == 1500.0, f"总收入计算错误: {stats['total_income']}"
        assert stats['total_expense'] == 500.0, f"总支出计算错误: {stats['total_expense']}"
        print("   ✅ 统计口径测试通过")

        # 测试2：分类统计默认按支出
        print("\n2. 测试分类统计默认按支出...")
        breakdown = calculate_category_breakdown(
            db,
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31)
        )

        print(f"   分类数量: {len(breakdown)} (应为2)")
        for item in breakdown:
            print(f"   - {item['category']}: {item['total_amount']}元")

        # 验证只包含支出分类
        categories = {item['category'] for item in breakdown}
        assert '餐饮' in categories, "应包含餐饮分类"
        assert '交通' in categories, "应包含交通分类"
        assert len(breakdown) == 2, f"分类数量错误: {len(breakdown)}"
        print("   ✅ 分类统计测试通过")

        # 测试3：可以指定按收入统计
        print("\n3. 测试按收入统计分类...")
        income_breakdown = calculate_category_breakdown(
            db,
            start_date=date(2024, 1, 1),
            end_date=date(2024, 1, 31),
            transaction_type=TransactionType.INCOME
        )

        print(f"   收入分类数量: {len(income_breakdown)} (应为2)")
        for item in income_breakdown:
            print(f"   - {item['category']}: {item['total_amount']}元")

        # 验证只包含收入分类
        income_categories = {item['category'] for item in income_breakdown}
        assert '工资' in income_categories, "应包含工资分类"
        assert '兼职' in income_categories, "应包含兼职分类"
        print("   ✅ 收入分类统计测试通过")

        return True

    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        db.close()


if __name__ == "__main__":
    if test_fixed_statistics():
        print("\n" + "="*50)
        print("✅ 所有统计函数测试通过！")
        print("="*50)
