# backend/app/worker.py
"""
Celery 异步任务工作器
处理后台任务，如Excel文件解析、数据导入等
"""

import os
from datetime import datetime
from celery import Celery
from celery.signals import after_task_publish, task_failure, task_success, task_retry
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import SQLAlchemyError
import traceback

# 导入应用模块
from app import log
from app.database import SessionLocal, engine
from app.services.excel_parser import ExcelParser
from app.crud import batch_create_cashflows
from app.core.config import settings

logger = log.getLogger(__name__)

# 创建Celery应用
# 使用Redis作为消息代理和结果后端
celery_app = Celery(
    'cashflow_worker',
    broker=f'redis://:{settings.REDIS_PASSWORD}@{settings.REDIS_HOST}:{settings.REDIS_PORT}/{settings.REDIS_DB}',
    backend=f'redis://:{settings.REDIS_PASSWORD}@{settings.REDIS_HOST}:{settings.REDIS_PORT}/{settings.REDIS_DB}',
    include=['app.worker']
)

# Celery配置
celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='Asia/Shanghai',
    enable_utc=True,

    # 任务配置
    task_track_started=True,  # 跟踪任务开始
    task_send_sent_event=True,  # 发送事件

    # 结果过期时间
    result_expires=3600,  # 1小时

    # 工作器配置
    worker_prefetch_multiplier=1,  # 每次预取任务数
    worker_max_tasks_per_child=1000,  # 每个worker子进程最大任务数

    # 任务路由配置
    task_routes={
        'app.worker.process_excel_file': {'queue': 'excel_processing'},
        'app.worker.calculate_statistics': {'queue': 'statistics'},
    },

    # 队列配置
    task_queues={
        'excel_processing': {
            'exchange': 'excel_processing',
            'routing_key': 'excel_processing',
        },
        'statistics': {
            'exchange': 'statistics',
            'routing_key': 'statistics',
        },
        'default': {
            'exchange': 'default',
            'routing_key': 'default',
        }
    },

    # 任务重试配置
    task_acks_late=True,  # 任务完成后才确认
    task_reject_on_worker_lost=True,  # worker丢失时重新排队
    task_default_retry_delay=60,  # 默认重试延迟（秒）
    task_max_retries=3,  # 最大重试次数

    # 添加以下配置以消除弃用警告，并确保启动时连接重试行为不变
    broker_connection_retry_on_startup=True,
)


# 任务状态存储
# 存储上传任务的状态和进度
task_status = {}


# ============================================================
# 异步任务函数
# ============================================================


@celery_app.task(
    bind=True,
    name='app.worker.process_excel_file',
    max_retries=3,
    default_retry_delay=60
)
def process_excel_file(self, task_id: str, file_path: str):
    """处理上传的Excel文件并导入数据

    Args:
        task_id: 任务ID
        file_path: 上传文件的路径
    """
    try:
        # 更新任务状态为处理中
        update_task_status(task_id, "processing", progress=0)

        logger.info(f"开始处理Excel文件: {file_path}")

        # 解析Excel文件
        update_task_status(task_id, "processing", progress=20, message="正在解析Excel文件...")
        parser = ExcelParser()
        records = parser.parse(file_path)

        if not records:
            error_msg = "未找到有效的交易记录"
            update_task_status(task_id, "failed", progress=100, message=error_msg)
            return {
                "success": False,
                "error": error_msg,
                "total": 0,
                "imported": 0
            }

        # 批量导入数据
        total = len(records)
        update_task_status(task_id, "processing", progress=50, message=f"正在导入{total}条记录...")

        # 创建数据库会话
        db = SessionLocal()
        try:
            imported = batch_create_cashflows(db, records)
            db.commit()
            logger.info(f"成功导入{imported}/{total}条记录")

            update_task_status(task_id, "completed", progress=100, message=f"成功导入{imported}条记录")
            return {
                "success": True,
                "total": total,
                "imported": imported
            }
        except Exception as e:
            db.rollback()
            logger.error(f"导入失败: {str(e)}")
            raise
        finally:
            db.close()

    except Exception as e:
        error_msg = f"处理失败: {str(e)}"
        logger.error(error_msg)
        update_task_status(task_id, "failed", progress=100, message=error_msg)
        raise


@celery_app.task(
    bind=True,
    name='app.worker.calculate_statistics',
    max_retries=3,
    default_retry_delay=60
)
def calculate_statistics(self, task_id: str, start_date: str = None, end_date: str = None):
    """计算指定时间范围的统计信息

    Args:
        task_id: 任务ID
        start_date: 开始日期（YYYY-MM-DD），可选
        end_date: 结束日期（YYYY-MM-DD），可选
    """
    try:
        update_task_status(task_id, "calculating", progress=0, message="开始计算统计数据...")

        logger.info(f"计算统计信息: start_date={start_date}, end_date={end_date}")

        # 创建数据库会话
        db = SessionLocal()
        try:
            update_task_status(task_id, "calculating", progress=50, message="正在查询数据...")

            # 构建查询
            from app.models import CashFlow
            from app.schemas.transaction import TransactionType
            from sqlalchemy import func

            query = db.query(
                func.date(CashFlow.transaction_date).label('date'),
                CashFlow.transaction_type,
                func.sum(CashFlow.amount).label('total_amount'),
                func.count(CashFlow.id).label('count')
            )

            if start_date:
                query = query.filter(CashFlow.transaction_date >= start_date)
            if end_date:
                query = query.filter(CashFlow.transaction_date <= end_date)

            results = query.group_by(
                func.date(CashFlow.transaction_date),
                CashFlow.transaction_type
            ).all()

            # 格式化结果
            statistics = []
            for row in results:
                statistics.append({
                    'date': str(row.date),
                    'type': row.transaction_type.value if hasattr(row.transaction_type, 'value') else row.transaction_type,
                    'total_amount': float(row.total_amount),
                    'count': row.count
                })

            update_task_status(task_id, "completed", progress=100, message="统计完成")
            return {
                "success": True,
                "statistics": statistics
            }

        except Exception as e:
            logger.error(f"统计计算失败: {str(e)}")
            raise
        finally:
            db.close()

    except Exception as e:
        error_msg = f"统计计算失败: {str(e)}"
        logger.error(error_msg)
        update_task_status(task_id, "failed", progress=100, message=error_msg)
        raise


# ============================================================
# 辅助函数
# ============================================================


def update_task_status(task_id: str, status: str, progress: int = 0, message: str = ""):
    """更新任务状态

    Args:
        task_id: 任务ID
        status: 任务状态
        progress: 进度百分比
        message: 状态消息
    """
    task_status[task_id] = {
        "task_id": task_id,
        "status": status,
        "progress": progress,
        "message": message,
        "updated_at": datetime.now().isoformat()
    }


def get_task_status(task_id: str) -> dict:
    """获取任务状态

    Args:
        task_id: 任务ID

    Returns:
        任务状态字典
    """
    return task_status.get(task_id, {
        "task_id": task_id,
        "status": "not_found",
        "progress": 0,
        "message": "任务不存在"
    })


# ============================================================
# Celery 信号处理
# ============================================================


@after_task_publish.connect
def task_sent_handler(sender=None, headers=None, body=None, **kwargs):
    """任务发布后的处理"""
    if headers:
        task_id = headers.get('id')
        if task_id:
            logger.info(f"任务已发布: {task_id}")
            # 初始化任务状态
            task_status[task_id] = {
                "task_id": task_id,
                "status": "pending",
                "progress": 0,
                "message": "任务已创建",
                "updated_at": datetime.now().isoformat()
            }


@task_success.connect
def task_success_handler(sender=None, result=None, **kwargs):
    """任务成功完成后的处理"""
    if sender and sender.request:
        task_id = sender.request.id
        if task_id:
            logger.info(f"任务成功完成: {task_id}")
            if task_id in task_status:
                task_status[task_id].update({
                    "status": "completed",
                    "progress": 100,
                    "message": "任务已完成",
                    "updated_at": datetime.now().isoformat()
                })


@task_failure.connect
def task_failure_handler(sender=None, task_id=None, exception=None, traceback_obj=None, **kwargs):
    """任务失败后的处理"""
    if task_id:
        error_msg = f"任务失败: {str(exception)}"
        logger.error(error_msg)
        logger.error(f"Traceback: {traceback.format_tb(traceback_obj)}")
        if task_id in task_status:
            task_status[task_id].update({
                "status": "failed",
                "progress": 100,
                "message": error_msg,
                "updated_at": datetime.now().isoformat()
            })


@task_retry.connect
def task_retry_handler(sender=None, reason=None, **kwargs):
    """任务重试时的处理"""
    if sender and sender.request:
        task_id = sender.request.id
        if task_id:
            logger.warning(f"任务重试: {task_id}, 原因: {reason}")
            if task_id in task_status:
                task_status[task_id].update({
                    "status": "retrying",
                    "message": f"重试中: {str(reason)}",
                    "updated_at": datetime.now().isoformat()
                })
