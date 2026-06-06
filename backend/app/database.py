# backend/app/database.py
"""
数据库连接与配置模块
提供SQLAlchemy引擎、会话工厂和基类定义
"""

import os
import time
from typing import Generator, Optional
from sqlalchemy import create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool
from contextlib import contextmanager

from app import log

# 配置日志
logger = log.getLogger(__name__)

# 从环境变量获取数据库配置，提供默认值
DB_HOST = os.getenv("DB_HOST", "mysql")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_NAME = os.getenv("DB_NAME", "cashflow_db")
DB_USER = os.getenv("DB_USER", "shangye")
DB_PASSWORD = os.getenv("DB_PASSWORD", "125675")

# 构建数据库连接URL
# 格式: mysql+pymysql://用户名:密码@主机:端口/数据库名
SQLALCHEMY_DATABASE_URL = f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# 数据库连接池配置
POOL_CONFIG = {
    "pool_size": int(os.getenv("DB_POOL_SIZE", "5")),  # 连接池大小
    "max_overflow": int(os.getenv("DB_MAX_OVERFLOW", "10")),  # 最大溢出连接数
    "pool_timeout": int(os.getenv("DB_POOL_TIMEOUT", "30")),  # 获取连接超时时间(秒)
    "pool_recycle": int(os.getenv("DB_POOL_RECYCLE", "3600")),  # 连接回收时间(秒)
    # 连接前ping检查
    "pool_pre_ping": os.getenv("DB_POOL_PRE_PING", "True").lower() == "true",
    # 是否输出SQL日志(调试用)
    "echo": os.getenv("DB_ECHO_SQL", "False").lower() == "true",
    "echo_pool": os.getenv("DB_ECHO_POOL", "False").lower() == "true",
}


def create_engine_with_retry(max_retries: int = 5, retry_delay: int = 5):
    """
    创建数据库引擎，支持重试机制

    Args:
        max_retries: 最大重试次数
        retry_delay: 重试延迟（秒）

    Returns:
        sqlalchemy.engine.Engine: 数据库引擎
    """
    for attempt in range(max_retries):
        try:
            engine = create_engine(
                SQLALCHEMY_DATABASE_URL,
                **POOL_CONFIG
            )

            # 测试连接
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))

            logger.info(f"数据库连接成功 (尝试 {attempt + 1}/{max_retries})")
            return engine

        except Exception as e:
            if attempt < max_retries - 1:
                logger.warning(
                    f"数据库连接失败 (尝试 {attempt + 1}/{max_retries}): {str(e)}，{retry_delay}秒后重试...")
                time.sleep(retry_delay)
            else:
                logger.error(f"数据库连接失败，已达到最大重试次数: {str(e)}")
                raise


# 创建数据库引擎（带重试）
engine = create_engine_with_retry()

# 创建会话工厂
# autocommit=False: 不使用自动提交，通过commit()控制
# autoflush=False: 不自动flush，手动控制
# bind=engine: 绑定到上面创建的引擎
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)

# 创建声明性基类
# 所有数据模型都将继承自这个Base类
Base = declarative_base()


def check_database_connection() -> bool:
    """
    检查数据库连接是否正常

    Returns:
        bool: 连接成功返回True，失败返回False
    """
    try:
        # 尝试建立连接
        with engine.connect() as connection:
            # 执行一个简单的查询
            result = connection.execute(text("SELECT 1"))
            if result.scalar() == 1:
                logger.info("数据库连接测试成功")
                return True
    except Exception as e:
        logger.error(f"数据库连接测试失败: {str(e)}")
    return False


def get_db() -> Generator[Session, None, None]:
    """
    获取数据库会话的依赖函数
    在FastAPI的端点中通过Depends(get_db)使用

    Yields:
        Session: SQLAlchemy数据库会话

    Example:
        @router.get("/items")
        def read_items(db: Session = Depends(get_db)):
            return db.query(Item).all()
    """
    db: Optional[Session] = None
    try:
        db = SessionLocal()
        logger.debug("数据库会话创建成功")
        yield db
    except Exception as e:
        logger.error(f"创建数据库会话失败: {str(e)}")
        raise
    finally:
        if db:
            db.close()
            logger.debug("数据库会话已关闭")


@contextmanager
def get_db_context() -> Generator[Session, None, None]:
    """
    上下文管理器方式的数据库会话获取
    适合在非FastAPI端点的地方使用

    Yields:
        Session: SQLAlchemy数据库会话

    Example:
        with get_db_context() as db:
            db.add(item)
            db.commit()
    """
    db = SessionLocal()
    try:
        yield db
        db.commit()
        logger.debug("数据库事务已提交")
    except Exception as e:
        db.rollback()
        logger.error(f"数据库操作失败，已回滚: {str(e)}")
        raise
    finally:
        db.close()


def init_db() -> None:
    """
    初始化数据库
    创建所有定义的数据表（仅开发环境使用）

    注意：生产环境应使用Alembic迁移工具
    """
    try:
        import models

        # 创建所有表
        Base.metadata.create_all(bind=engine)
        logger.info("数据库表创建成功")

        # 可选的初始数据插入
        # insert_initial_data()

    except Exception as e:
        logger.error(f"数据库初始化失败: {str(e)}")
        raise


def test_connection() -> dict:
    """
    测试数据库连接并返回连接信息（不包含密码）

    Returns:
        dict: 包含连接状态和配置信息的字典
    """
    status = check_database_connection()

    return {
        "status": "connected" if status else "disconnected",
        "database": DB_NAME,
        "host": DB_HOST,
        "port": DB_PORT,
        "user": DB_USER,
        "pool_size": POOL_CONFIG["pool_size"],
        "max_overflow": POOL_CONFIG["max_overflow"],
        "url": SQLALCHEMY_DATABASE_URL.replace(DB_PASSWORD, "***")  # 隐藏密码
    }


def log_connection_info() -> None:
    """记录数据库连接信息到日志"""
    logger.info(f"数据库配置:")
    logger.info(f"  主机: {DB_HOST}:{DB_PORT}")
    logger.info(f"  数据库: {DB_NAME}")
    logger.info(f"  用户: {DB_USER}")
    logger.info(f"  连接池大小: {POOL_CONFIG['pool_size']}")
    logger.info(f"  SQL日志: {'启用' if POOL_CONFIG['echo'] else '禁用'}")


# 在模块加载时记录连接信息
log_connection_info()

# 导出公共接口
__all__ = [
    "engine",
    "SessionLocal",
    "Base",
    "get_db",
    "get_db_context",
    "init_db",
    "check_database_connection",
    "test_connection"
]
