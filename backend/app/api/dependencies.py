# backend/app/api/dependencies.py
"""
API端点依赖注入模块
提供各种依赖函数
"""

from typing import Generator
from sqlalchemy.orm import Session

from app.database import SessionLocal, get_db as get_db_session
from app.core.config import settings
from app import log

logger = log.getLogger(__name__)

# 数据库会话依赖（重新导出，便于统一管理）


def get_db() -> Generator[Session, None, None]:
    """
    获取数据库会话依赖
    用于FastAPI端点依赖注入
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# 配置依赖


def get_settings():
    """
    获取应用配置依赖
    """
    return settings

# 日志记录器依赖


def get_logger(name: str = __name__):
    """
    获取日志记录器依赖

    Args:
        name: 日志记录器名称

    Returns:
        logging.Logger: 配置好的日志记录器
    """
    return log.getLogger(name)

# 文件上传配置依赖


def get_upload_config():
    """
    获取文件上传配置依赖
    """
    return {
        "upload_dir": settings.UPLOAD_DIR,
        "max_size": settings.MAX_UPLOAD_SIZE,
        "allowed_extensions": getattr(settings, "ALLOWED_EXTENSIONS", ['.xlsx', '.xls', '.csv'])
    }
