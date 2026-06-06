# backend/app/api/endpoints/health.py
"""
健康检查端点
用于监控和容器健康检查
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
import datetime

from app.database import check_database_connection
from app.api.dependencies import get_db

router = APIRouter()


@router.get("")
async def health_check(db: Session = Depends(get_db)):
    """
    系统健康检查端点

    返回数据库连接状态和应用运行状态
    """
    # 检查数据库连接
    db_status = check_database_connection()

    # 检查Redis连接（如果有配置）
    redis_status = True  # 暂时返回True，后续可以添加Redis健康检查

    # 总体状态
    overall_status = "healthy" if db_status and redis_status else "unhealthy"

    return {
        "status": overall_status,
        "timestamp": datetime.datetime.now().isoformat(),
        "components": {
            "database": {
                "status": "connected" if db_status else "disconnected",
                "message": "Database connection established" if db_status else "Database connection failed"
            },
            "redis": {
                "status": "connected" if redis_status else "disconnected",
                "message": "Redis connection established" if redis_status else "Redis connection failed"
            },
            "api": {
                "status": "running",
                "message": "API service is operational"
            }
        },
        "uptime": "0 days, 0:00:00",  # 实际应用中可以使用启动时间计算
        "version": "1.0.0"
    }


@router.get("/db")
async def database_health(db: Session = Depends(get_db)):
    """
    数据库专门健康检查端点
    """
    try:
        # 执行一个简单的查询来验证数据库连接
        result = db.execute(text("SELECT 1 as status"))
        db_status = result.scalar() == 1

        return {
            "database": "connected" if db_status else "disconnected",
            "timestamp": datetime.datetime.now().isoformat(),
            "message": "Database is reachable" if db_status else "Database connection failed"
        }
    except Exception as e:
        return {
            "database": "disconnected",
            "timestamp": datetime.datetime.now().isoformat(),
            "message": f"Database error: {str(e)}"
        }
