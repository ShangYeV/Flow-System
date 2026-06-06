from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app import log
from app.core.config import settings
from app.api.api import api_router
from app.database import init_db, check_database_connection, test_connection
from app import models  # 导入以创建表（开发用，生产应用Alembic迁移）

logger = log.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    应用生命周期管理
    """
    # 启动时执行
    logger.info(f"启动 {settings.APP_NAME} v{settings.APP_VERSION}")

    # 检查数据库连接
    if check_database_connection():
        logger.info("数据库连接正常")

        # 仅在开发环境初始化数据库表
        if settings.DEBUG:
            logger.info("开发环境：初始化数据库表")
            try:
                init_db()
            except Exception as e:
                logger.warning(f"数据库初始化失败（可能表已存在）: {e}")
    else:
        logger.error("数据库连接失败，请检查配置")

    yield  # 应用运行中

    # 关闭时执行
    logger.info("应用正在关闭...")

# 创建FastAPI应用实例
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
    lifespan=lifespan
)

# 配置CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 包含所有API路由
app.include_router(api_router, prefix="/api")


# 根路径端点
@app.get("/")
async def root():
    """
    根路径，返回应用基本信息
    """
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/docs",
        "database": test_connection()["status"]
    }

# 健康检查端点


@app.get("/health")
async def health_check():
    """
    健康检查端点
    用于监控和容器编排
    """
    db_status = check_database_connection()

    return {
        "status": "healthy" if db_status else "unhealthy",
        "database": "connected" if db_status else "disconnected",
        "timestamp": "2024-01-22T10:30:00Z"  # 实际应该用datetime.now().isoformat()
    }
