from typing import Dict
from pydantic import BaseModel, Field, ConfigDict

# ==================== 健康检查模型 ====================


class HealthCheckResponse(BaseModel):
    """健康检查响应模型"""
    status: str = Field(..., description="整体状态")
    timestamp: str = Field(..., description="时间戳")
    components: Dict[str, Dict[str, str]] = Field(..., description="组件状态")
    uptime: str = Field(..., description="运行时间")
    version: str = Field(..., description="版本号")
