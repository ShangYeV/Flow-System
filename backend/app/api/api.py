# backend/app/api/api.py
"""
API 路由汇总模块
将所有API端点路由汇总到一个路由器中
"""

from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.responses import JSONResponse

from app.api.endpoints import statistics, transactions, upload, charts, health


app = FastAPI()


# 自定义异常
class APIException(HTTPException):
    def __init__(self, status_code: int, detail: str, error_code: str = None):
        super().__init__(status_code=status_code, detail=detail)
        self.error_code = error_code


# 全局异常处理器
@app.exception_handler(APIException)
async def api_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": True,
            "code": exc.error_code or f"HTTP_{exc.status_code}",
            "message": exc.detail
        }
    )


# 创建主API路由器
api_router = APIRouter()

# 包含各个模块的路由
# 每个模块可以有自己的前缀，方便组织

# 健康检查端点
api_router.include_router(
    health.router,
    prefix="/health",
    tags=["health"]
)

# 统计数据端点
api_router.include_router(
    statistics.router,
    prefix="/statistics",
    tags=["statistics"]
)

# 交易记录端点
api_router.include_router(
    transactions.router,
    prefix="/transactions",
    tags=["transactions"]
)

# 图表数据端点
api_router.include_router(
    charts.router,
    prefix="/charts",
    tags=["charts"]
)

# 文件上传端点
api_router.include_router(
    upload.router,
    prefix="/upload",
    tags=["upload"]
)

# 如果您有用户认证模块，可以这样添加
# api_router.include_router(
#     auth.router,
#     prefix="/auth",
#     tags=["authentication"]
# )

# 如果您有用户管理模块，可以这样添加
# api_router.include_router(
#     users.router,
#     prefix="/users",
#     tags=["users"]
# )

# 版本控制示例（如果需要多个API版本）
# v1_router = APIRouter()
# v1_router.include_router(statistics.router, prefix="/statistics")
# v1_router.include_router(transactions.router, prefix="/transactions")
# api_router.include_router(v1_router, prefix="/v1")

# 导出路由器
__all__ = ["api_router"]
