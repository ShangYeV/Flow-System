from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict

# ==================== 数据导入批次模型 ====================


class ImportBatch(BaseModel):
    """数据导入批次模型"""
    import_batch: str = Field(..., description="导入批次号")
    first_import: datetime = Field(..., description="首次导入时间")
    last_import: datetime = Field(..., description="最后导入时间")
    transaction_count: int = Field(..., description="交易数量")
    total_income: float = Field(..., description="总收入")
    total_expense: float = Field(..., description="总支出")

# ==================== 文件上传模型 ====================


class UploadResponse(BaseModel):
    """文件上传响应模型"""
    message: str = Field(..., description="消息")
    task_id: str = Field(..., description="任务ID")
    status_url: str = Field(..., description="状态查询URL")
    filename: str = Field(..., description="文件名")


class UploadTaskStatus(BaseModel):
    """上传任务状态模型"""
    task_id: str = Field(..., description="任务ID")
    status: str = Field(..., description="状态")
    filename: str = Field(..., description="文件名")
    start_time: Optional[datetime] = Field(None, description="开始时间")
    update_time: Optional[datetime] = Field(None, description="更新时间")
    completion_time: Optional[datetime] = Field(None, description="完成时间")
    duration_seconds: Optional[float] = Field(None, description="处理时长(秒)")
    total_records: int = Field(0, description="总记录数")
    success_records: int = Field(0, description="成功记录数")
    failed_records: int = Field(0, description="失败记录数")
    import_batch: Optional[str] = Field(None, description="导入批次号")
    error_count: int = Field(0, description="错误数量")
    errors: List[str] = Field([], description="错误列表")

# ==================== 错误响应模型 ====================


class ErrorResponse(BaseModel):
    """错误响应模型"""
    detail: str = Field(..., description="错误详情")
    error_code: Optional[str] = Field(None, description="错误代码")
    timestamp: str = Field(..., description="时间戳")
