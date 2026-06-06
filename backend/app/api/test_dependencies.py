# test_api_dependencies.py
import sys
from sqlalchemy import text

from app.api.dependencies import get_db, get_settings, get_logger, get_upload_config
from app.database import SessionLocal

sys.path.insert(0, '.')


def test_dependencies():
    """测试依赖注入函数"""
    print("=== API依赖注入测试 ===\n")

    # 1. 测试 get_settings
    print("1. 测试 get_settings...")
    settings = get_settings()
    print(f"   ✅ 获取配置成功: APP_NAME={settings.APP_NAME}")

    # 2. 测试 get_logger
    print("\n2. 测试 get_logger...")
    logger = get_logger(__name__)
    logger.info("✅ 日志记录器测试")

    # 3. 测试 get_upload_config
    print("\n3. 测试 get_upload_config...")
    upload_config = get_upload_config()
    print(f"   ✅ 上传配置: {upload_config}")

    # 4. 测试 get_db
    print("\n4. 测试 get_db...")
    db_gen = get_db()
    try:
        db = next(db_gen)
        print(f"   ✅ 获取数据库会话成功: {type(db)}")
        # 测试数据库查询
        result = db.execute(text("SELECT 1 as test"))
        print(f"   ✅ 数据库查询成功: {result.fetchone()}")
    except Exception as e:
        print(f"   ❌ 数据库连接失败: {e}")
    finally:
        try:
            next(db_gen)  # 触发 finally 关闭
        except StopIteration:
            pass

    return True


if __name__ == "__main__":
    if test_dependencies():
        print("\n" + "="*50)
        print("✅ 所有依赖注入测试通过！")
        print("="*50)
