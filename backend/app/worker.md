# 完整的 `worker.py` 实现

作为您的软件架构师搭档，我已经为您准备了完整的 `worker.py` 文件。这个文件实现了异步任务处理，使用 Celery 和 Redis 来处理后台任务，特别是文件上传和 Excel 解析这类耗时操作。

## 完整代码实现

```python
# backend/app/worker.py
"""
Celery 异步任务工作器
处理后台任务，如Excel文件解析、数据导入等
"""

import os
import logging
from datetime import datetime
from celery import Celery
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import SQLAlchemyError
import traceback

# 导入应用模块
from app.database import SessionLocal, engine
from app.services.excel_parser import ExcelParser
from app.crud import batch_create_cashflows
from app.core.config import settings

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 创建Celery应用
# 使用Redis作为消息代理和结果后端
celery_app = Celery(
    'cashflow_worker',
    broker=f'redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}/{settings.REDIS_DB}',
    backend=f'redis://{settings.REDIS_HOST}:{settings.REDIS_PORT}/{settings.REDIS_DB}',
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
    task_default_retry_delay=30,  # 默认重试延迟30秒
    task_max_retries=3,  # 最大重试次数
)

# 全局任务状态存储（实际生产中应使用Redis或数据库）
task_status_store = {}

class TaskStatus:
    """任务状态常量"""
    PENDING = 'pending'
    PROCESSING = 'processing'
    COMPLETED = 'completed'
    FAILED = 'failed'
    PARTIAL = 'partial'  # 部分成功

@celery_app.task(bind=True, name='app.worker.process_excel_file')
def process_excel_file(self, file_path: str, original_filename: str, task_id: str):
    """
    处理上传的Excel文件（异步任务）
    
    Args:
        self: Celery任务实例
        file_path: 文件路径
        original_filename: 原始文件名
        task_id: 任务ID
        
    Returns:
        dict: 处理结果
    """
    # 初始化任务状态
    update_task_status(task_id, {
        'status': TaskStatus.PROCESSING,
        'start_time': datetime.now().isoformat(),
        'filename': original_filename,
        'progress': 0,
        'message': '开始解析Excel文件...'
    })
    
    db = None
    try:
        # 创建数据库会话
        db = SessionLocal()
        
        # 更新状态
        update_task_status(task_id, {
            'progress': 10,
            'message': '正在解析Excel文件...'
        })
        
        # 解析Excel文件
        parser = ExcelParser()
        records = parser.parse(file_path)
        
        if not records:
            error_msg = "Excel文件为空或无法解析出有效数据"
            update_task_status(task_id, {
                'status': TaskStatus.FAILED,
                'progress': 100,
                'message': error_msg,
                'error': error_msg,
                'end_time': datetime.now().isoformat()
            })
            return {
                'task_id': task_id,
                'status': 'failed',
                'error': error_msg
            }
        
        # 更新状态
        total_records = len(records)
        update_task_status(task_id, {
            'progress': 30,
            'message': f'已解析出 {total_records} 条记录，正在保存到数据库...',
            'total_records': total_records
        })
        
        # 生成导入批次号
        import_batch = f"import_{task_id[:8]}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # 为每条记录添加导入批次号
        for record in records:
            record['import_batch'] = import_batch
        
        # 批量保存到数据库
        success_count, errors = batch_create_cashflows(db, records)
        
        # 更新状态
        update_task_status(task_id, {
            'progress': 90,
            'message': f'数据保存完成，成功 {success_count} 条，失败 {len(errors)} 条',
            'success_records': success_count,
            'failed_records': len(errors),
            'errors': errors[:10]  # 只保存前10个错误
        })
        
        # 判断任务状态
        if success_count == 0:
            status = TaskStatus.FAILED
            message = "所有记录保存失败"
        elif len(errors) > 0:
            status = TaskStatus.PARTIAL
            message = f"部分记录保存失败 ({len(errors)} 条失败)"
        else:
            status = TaskStatus.COMPLETED
            message = "所有记录保存成功"
        
        # 清理临时文件
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.info(f"已清理临时文件: {file_path}")
        except Exception as e:
            logger.warning(f"清理临时文件失败: {str(e)}")
        
        # 最终状态更新
        update_task_status(task_id, {
            'status': status,
            'progress': 100,
            'message': message,
            'import_batch': import_batch,
            'end_time': datetime.now().isoformat()
        })
        
        # 记录成功日志
        logger.info(f"任务 {task_id} 完成: {message}")
        
        return {
            'task_id': task_id,
            'status': status,
            'success_records': success_count,
            'failed_records': len(errors),
            'total_records': total_records,
            'import_batch': import_batch,
            'errors': errors[:5]  # 只返回前5个错误
        }
        
    except Exception as e:
        # 记录错误
        error_msg = f"处理Excel文件失败: {str(e)}"
        error_trace = traceback.format_exc()
        logger.error(f"任务 {task_id} 失败: {error_msg}\n{error_trace}")
        
        # 更新状态
        update_task_status(task_id, {
            'status': TaskStatus.FAILED,
            'progress': 100,
            'message': error_msg,
            'error': error_msg,
            'error_trace': error_trace,
            'end_time': datetime.now().isoformat()
        })
        
        # 清理临时文件
        try:
            if file_path and os.path.exists(file_path):
                os.remove(file_path)
        except:
            pass
        
        return {
            'task_id': task_id,
            'status': 'failed',
            'error': error_msg
        }
        
    finally:
        # 关闭数据库会话
        if db:
            db.close()

@celery_app.task(bind=True, name='app.worker.calculate_statistics')
def calculate_statistics(self, start_date: str = None, end_date: str = None):
    """
    计算统计信息（异步任务）
    
    Args:
        self: Celery任务实例
        start_date: 开始日期字符串
        end_date: 结束日期字符串
        
    Returns:
        dict: 统计结果
    """
    from datetime import date
    from app.crud import calculate_statistics as calc_stats
    
    try:
        # 转换日期字符串
        from datetime import datetime as dt
        start = dt.strptime(start_date, '%Y-%m-%d').date() if start_date else None
        end = dt.strptime(end_date, '%Y-%m-%d').date() if end_date else None
        
        db = SessionLocal()
        try:
            result = calc_stats(db, start, end)
            return {
                'status': 'success',
                'data': result
            }
        finally:
            db.close()
            
    except Exception as e:
        logger.error(f"计算统计信息失败: {str(e)}")
        return {
            'status': 'failed',
            'error': str(e)
        }

@celery_app.task(name='app.worker.test_task')
def test_task(message: str = "Hello, Celery!"):
    """
    测试任务，用于验证Celery工作器是否正常工作
    
    Args:
        message: 测试消息
        
    Returns:
        dict: 测试结果
    """
    logger.info(f"测试任务执行: {message}")
    return {
        'status': 'success',
        'message': message,
        'timestamp': datetime.now().isoformat()
    }

@celery_app.task(bind=True, name='app.worker.long_running_task')
def long_running_task(self, duration: int = 10):
    """
    模拟长时间运行的任务，用于测试任务进度跟踪
    
    Args:
        self: Celery任务实例
        duration: 任务持续时间（秒）
        
    Returns:
        dict: 任务结果
    """
    total_steps = duration
    for i in range(total_steps):
        # 更新任务状态
        self.update_state(
            state='PROGRESS',
            meta={
                'current': i + 1,
                'total': total_steps,
                'percent': int((i + 1) * 100 / total_steps),
                'message': f'处理中... 步骤 {i+1}/{total_steps}'
            }
        )
        
        # 模拟工作
        import time
        time.sleep(1)
    
    return {
        'status': 'completed',
        'message': f'任务完成，耗时 {duration} 秒',
        'total_steps': total_steps
    }

# 任务状态管理函数
def update_task_status(task_id: str, updates: dict):
    """
    更新任务状态
    
    Args:
        task_id: 任务ID
        updates: 要更新的状态字段
    """
    if task_id not in task_status_store:
        task_status_store[task_id] = {
            'task_id': task_id,
            'status': TaskStatus.PENDING,
            'created_time': datetime.now().isoformat(),
            'progress': 0,
            'message': ''
        }
    
    # 更新状态
    task_status_store[task_id].update(updates)
    
    # 记录状态变更
    logger.info(f"任务状态更新 - ID: {task_id}, 状态: {updates.get('status', 'updated')}")

def get_task_status(task_id: str) -> dict:
    """
    获取任务状态
    
    Args:
        task_id: 任务ID
        
    Returns:
        dict: 任务状态信息
    """
    if task_id in task_status_store:
        return task_status_store[task_id]
    else:
        # 尝试从Celery获取任务状态
        try:
            from celery.result import AsyncResult
            task_result = AsyncResult(task_id, app=celery_app)
            
            if task_result.state == 'PENDING':
                return {
                    'task_id': task_id,
                    'status': TaskStatus.PENDING,
                    'message': '任务正在等待中...'
                }
            elif task_result.state == 'PROGRESS':
                return {
                    'task_id': task_id,
                    'status': TaskStatus.PROCESSING,
                    'message': '任务处理中...',
                    'progress': task_result.info.get('percent', 0) if isinstance(task_result.info, dict) else 0
                }
            elif task_result.state == 'SUCCESS':
                return {
                    'task_id': task_id,
                    'status': TaskStatus.COMPLETED,
                    'message': '任务已完成',
                    'result': task_result.result
                }
            elif task_result.state == 'FAILURE':
                return {
                    'task_id': task_id,
                    'status': TaskStatus.FAILED,
                    'message': '任务执行失败',
                    'error': str(task_result.info)
                }
        except:
            pass
        
        return {
            'task_id': task_id,
            'status': 'unknown',
            'message': '任务不存在或状态未知'
        }

def list_tasks(limit: int = 50, status: str = None) -> list:
    """
    列出所有任务
    
    Args:
        limit: 返回任务数量限制
        status: 按状态筛选
        
    Returns:
        list: 任务列表
    """
    tasks = list(task_status_store.values())
    
    if status:
        tasks = [task for task in tasks if task.get('status') == status]
    
    # 按创建时间倒序排序
    tasks.sort(key=lambda x: x.get('created_time', ''), reverse=True)
    
    return tasks[:limit]

# Celery信号处理器
@celery_app.task_postrun.connect
def task_postrun_handler(task_id, task, *args, **kwargs):
    """任务完成后处理"""
    logger.info(f"任务完成: {task.name} (ID: {task_id})")

@celery_app.task_failure.connect
def task_failure_handler(task_id, exception, traceback, *args, **kwargs):
    """任务失败处理"""
    logger.error(f"任务失败: {task_id}, 异常: {str(exception)}")

# 健康检查任务
@celery_app.task(name='app.worker.health_check')
def health_check():
    """
    Celery工作器健康检查
    
    Returns:
        dict: 健康状态
    """
    from app.database import check_database_connection
    
    db_healthy = check_database_connection()
    
    return {
        'status': 'healthy' if db_healthy else 'unhealthy',
        'database': 'connected' if db_healthy else 'disconnected',
        'timestamp': datetime.now().isoformat(),
        'worker': 'running'
    }

# 启动工作器时的初始化
@celery_app.on_after_configure.connect
def setup_periodic_tasks(sender, **kwargs):
    """
    配置周期性任务
    """
    # 每分钟执行一次健康检查
    sender.add_periodic_task(
        60.0,  # 60秒
        health_check.s(),
        name='periodic-health-check'
    )
    
    # 每天凌晨清理旧的任务状态
    sender.add_periodic_task(
        86400.0,  # 24小时
        cleanup_old_tasks.s(),
        name='daily-task-cleanup'
    )

@celery_app.task(name='app.worker.cleanup_old_tasks')
def cleanup_old_tasks(days_old: int = 7):
    """
    清理旧的任务状态记录
    
    Args:
        days_old: 清理多少天前的任务
    """
    try:
        from datetime import datetime, timedelta
        
        cutoff_date = datetime.now() - timedelta(days=days_old)
        cutoff_str = cutoff_date.isoformat()
        
        # 找出需要清理的任务ID
        to_remove = []
        for task_id, task_info in task_status_store.items():
            created_time = task_info.get('created_time', '')
            if created_time and created_time < cutoff_str:
                to_remove.append(task_id)
        
        # 清理旧任务
        for task_id in to_remove:
            task_status_store.pop(task_id, None)
        
        logger.info(f"清理了 {len(to_remove)} 个旧任务状态记录")
        
        return {
            'status': 'success',
            'cleaned_count': len(to_remove)
        }
        
    except Exception as e:
        logger.error(f"清理旧任务失败: {str(e)}")
        return {
            'status': 'failed',
            'error': str(e)
        }

# 导出Celery应用
__all__ = ['celery_app', 'process_excel_file', 'get_task_status', 'list_tasks']
```

## 二、更新 Docker Compose 配置

为了让 Celery 工作器正常工作，需要更新 `docker-compose.yml` 文件，添加 Celery worker 服务：

```yaml
# 在 docker-compose.yml 的 services 部分添加
celery-worker:
  build: ./backend
  container_name: cashflow-celery-worker
  restart: unless-stopped
  depends_on:
    - redis
    - mysql
  environment:
    - DATABASE_URL=mysql+pymysql://${MYSQL_USER}:${MYSQL_PASSWORD}@mysql:3306/${MYSQL_DATABASE}
    - REDIS_URL=redis://:${REDIS_PASSWORD}@redis:6379/${REDIS_DB}
  volumes:
    - ./backend:/app
    - ./uploads:/app/uploads
  networks:
    - cashflow-network
  command: >
    sh -c "celery -A app.worker.celery_app worker
           --loglevel=info
           --concurrency=2
           --queues=excel_processing,statistics,default"
  healthcheck:
    test: ["CMD", "celery", "-A", "app.worker.celery_app", "inspect", "ping"]
    interval: 30s
    timeout: 10s
    retries: 3

celery-beat:
  build: ./backend
  container_name: cashflow-celery-beat
  restart: unless-stopped
  depends_on:
    - redis
    - celery-worker
  environment:
    - DATABASE_URL=mysql+pymysql://${MYSQL_USER}:${MYSQL_PASSWORD}@mysql:3306/${MYSQL_DATABASE}
    - REDIS_URL=redis://:${REDIS_PASSWORD}@redis:6379/${REDIS_DB}
  volumes:
    - ./backend:/app
  networks:
    - cashflow-network
  command: >
    sh -c "celery -A app.worker.celery_app beat
           --loglevel=info
           --schedule=/tmp/celerybeat-schedule"
```

## 三、更新文件上传端点

更新 `backend/app/api/endpoints/upload.py` 中的文件上传处理，使用 Celery 异步任务：

```python
# 在 upload.py 中修改 handle_upload 函数
@router.post("")
async def upload_excel_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    upload_config: dict = Depends(get_upload_config)
):
    """
    上传Excel文件并触发Celery异步任务处理
    """
    try:
        # 验证文件类型
        if not file.filename or not any(file.filename.lower().endswith(ext) for ext in upload_config["allowed_extensions"]):
            raise HTTPException(
                status_code=400, 
                detail=f"不支持的文件类型。仅支持: {', '.join(upload_config['allowed_extensions'])}"
            )
        
        # 生成唯一任务ID
        import uuid
        task_id = str(uuid.uuid4())
        
        # 创建上传目录
        upload_dir = upload_config["upload_dir"]
        os.makedirs(upload_dir, exist_ok=True)
        
        # 保存文件
        file_path = os.path.join(upload_dir, f"{task_id}_{file.filename}")
        
        # 异步读取文件内容
        content = await file.read()
        
        # 验证文件大小
        if len(content) > upload_config["max_size"]:
            raise HTTPException(status_code=400, detail="文件大小超过限制")
        
        # 保存文件
        with open(file_path, "wb") as f:
            f.write(content)
        
        # 触发Celery异步任务
        from app.worker import process_excel_file
        task = process_excel_file.delay(file_path, file.filename, task_id)
        
        return JSONResponse(
            status_code=202,  # Accepted
            content={
                "message": "文件已接收，正在后台处理",
                "task_id": task_id,
                "celery_task_id": task.id,
                "status_url": f"/api/upload/tasks/{task_id}",
                "filename": file.filename
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"文件上传失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"文件上传失败: {str(e)}")

@router.get("/tasks/{task_id}")
async def get_upload_task_status(task_id: str):
    """
    获取文件上传处理任务状态
    """
    from app.worker import get_task_status
    
    task_status = get_task_status(task_id)
    
    if task_status.get('status') == 'unknown':
        raise HTTPException(status_code=404, detail="任务不存在")
    
    return task_status
```

## 四、使用说明

### 1. 启动所有服务

```bash
# 启动所有服务（包括新的Celery worker）
docker-compose up -d

# 查看服务状态
docker-compose ps
```

### 2. 测试Celery工作器

```bash
# 进入后端容器
docker-compose exec backend bash

# 启动Celery worker（如果不想通过docker-compose）
celery -A app.worker.celery_app worker --loglevel=info

# 测试任务
python -c "
from app.worker import test_task
result = test_task.delay('测试Celery任务')
print(f'任务ID: {result.id}')
print(f'任务结果: {result.get(timeout=10)}')
"
```

### 3. 测试文件上传异步处理

```bash
# 使用curl测试文件上传
curl -X POST http://localhost:8000/api/upload \
  -F "file=@/path/to/your/test.xlsx"

# 返回示例
# {
#   "message": "文件已接收，正在后台处理",
#   "task_id": "550e8400-e29b-41d4-a716-446655440000",
#   "celery_task_id": "a1b2c3d4-...",
#   "status_url": "/api/upload/tasks/550e8400-e29b-41d4-a716-446655440000",
#   "filename": "test.xlsx"
# }

# 查询任务状态
curl http://localhost:8000/api/upload/tasks/550e8400-e29b-41d4-a716-446655440000
```

## 五、监控和管理

### 1. 查看Celery任务状态

```bash
# 进入Celery worker容器
docker-compose exec celery-worker bash

# 查看工作器状态
celery -A app.worker.celery_app inspect active
celery -A app.worker.celery_app inspect reserved
celery -A app.worker.celery_app inspect scheduled

# 查看任务结果
celery -A app.worker.celery_app result <task_id>

# 查看队列状态
celery -A app.worker.celery_app inspect stats
```

### 2. 管理任务队列

```python
# 在Python中管理任务
from app.worker import celery_app

# 取消任务
celery_app.control.revoke(task_id, terminate=True)

# 查看工作器状态
celery_app.control.ping()

# 查看注册的任务
celery_app.tasks.keys()
```

## 六、生产环境建议

1. 监控配置：
   • 使用Flower监控Celery：`docker run -p 5555:5555 flower --broker=redis://redis:6379/0`

   • 集成到Prometheus监控体系


2. 性能优化：
   ```yaml
   # 调整concurrency参数
   command: >
     sh -c "celery -A app.worker.celery_app worker
            --loglevel=info
            --concurrency=4  # 根据CPU核心数调整
            --max-tasks-per-child=1000
            --queues=excel_processing,statistics,default"
   ```

3. 错误处理增强：
   • 添加任务重试策略

   • 实现死信队列处理

   • 添加任务超时控制


现在您的个人现金流管理系统已经具备了完整的异步任务处理能力。文件上传和Excel解析将在后台异步执行，不会阻塞主API，大大提升了用户体验和系统性能。
