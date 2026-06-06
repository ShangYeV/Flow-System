# backend/app/api/endpoints/upload.py
"""
文件上传端点
处理Excel文件上传和解析
"""

from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import os
import uuid
import asyncio

from app import crud
from app import log
from app.api.dependencies import get_db, get_upload_config
from app.services.excel_parser import ExcelParser
from app.core.config import settings

logger = log.getLogger(__name__)
router = APIRouter()

# 存储上传任务状态（简单内存存储，生产环境应使用Redis）
upload_tasks = {}


@router.post("")
async def upload_excel_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    upload_config: dict = Depends(get_upload_config)
):
    """
    上传Excel文件并触发后台解析
    """
    try:
        # 验证文件类型
        if not file.filename or not any(file.filename.lower().endswith(ext) for ext in upload_config["allowed_extensions"]):
            raise HTTPException(
                status_code=400,
                detail=f"不支持的文件类型。仅支持: {', '.join(upload_config['allowed_extensions'])}"
            )

        # 生成唯一任务ID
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

        # 初始化任务状态
        upload_tasks[task_id] = {
            "status": "pending",
            "filename": file.filename,
            "start_time": datetime.now(),
            "total_records": 0,
            "success_records": 0,
            "failed_records": 0,
            "errors": []
        }

        # 在后台处理文件
        background_tasks.add_task(
            process_uploaded_file,
            task_id=task_id,
            file_path=file_path,
            original_filename=file.filename,
            db=db
        )

        return JSONResponse(
            status_code=202,  # Accepted
            content={
                "message": "文件已接收，正在后台处理",
                "task_id": task_id,
                "status_url": f"/api/upload/tasks/{task_id}",
                "filename": file.filename
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"文件上传失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"文件上传失败: {str(e)}")


async def process_uploaded_file(task_id: str, file_path: str, original_filename: str, db: Session):
    """
    后台处理上传的文件
    """
    try:
        # 更新任务状态为处理中
        upload_tasks[task_id]["status"] = "processing"
        upload_tasks[task_id]["update_time"] = datetime.now()

        logger.info(f"开始处理文件: {original_filename} (任务ID: {task_id})")

        # 解析Excel文件
        parser = ExcelParser()
        transactions, warnings = parser.parse(file_path)

        if not transactions:
            upload_tasks[task_id]["status"] = "failed"
            upload_tasks[task_id]["errors"].append("文件为空或无法解析出有效数据")
            upload_tasks[task_id]["update_time"] = datetime.now()
            return

        # 更新任务状态
        upload_tasks[task_id]["total_records"] = len(transactions)

        # 批量保存到数据库
        success_count = 0
        failed_count = 0
        import_batch = f"import_{task_id[:8]}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        for record in transactions:
            try:
                # 添加导入批次信息
                record["import_batch"] = import_batch

                # 保存到数据库
                crud.create_cashflow(db, record)
                success_count += 1

            except Exception as e:
                logger.warning(f"保存记录失败: {record}, 错误: {str(e)}")
                failed_count += 1
                upload_tasks[task_id]["errors"].append(
                    f"记录保存失败: {str(e)[:100]}")

        # 提交事务
        db.commit()

        # 更新任务状态
        upload_tasks[task_id]["status"] = "completed" if success_count > 0 else "partial"
        upload_tasks[task_id]["success_records"] = success_count
        upload_tasks[task_id]["failed_records"] = failed_count
        upload_tasks[task_id]["import_batch"] = import_batch
        upload_tasks[task_id]["update_time"] = datetime.now()
        upload_tasks[task_id]["completion_time"] = datetime.now()

        logger.info(f"文件处理完成: 成功{success_count}条, 失败{failed_count}条")

        # 清理临时文件
        try:
            os.remove(file_path)
            logger.info(f"临时文件已删除: {file_path}")
        except Exception as e:
            logger.warning(f"删除临时文件失败: {str(e)}")

    except Exception as e:
        logger.error(f"处理文件失败: {str(e)}")
        upload_tasks[task_id]["status"] = "failed"
        upload_tasks[task_id]["errors"].append(f"处理失败: {str(e)}")
        upload_tasks[task_id]["update_time"] = datetime.now()


@router.get("/tasks/{task_id}")
async def get_upload_task_status(task_id: str):
    """
    获取文件上传处理任务状态
    """
    if task_id not in upload_tasks:
        raise HTTPException(status_code=404, detail="任务不存在")

    task = upload_tasks[task_id]

    # 计算处理时长
    duration = None
    if "start_time" in task and "update_time" in task:
        duration = (task["update_time"] - task["start_time"]).total_seconds()

    return {
        "task_id": task_id,
        "status": task["status"],
        "filename": task.get("filename", ""),
        "start_time": task.get("start_time"),
        "update_time": task.get("update_time"),
        "completion_time": task.get("completion_time"),
        "duration_seconds": duration,
        "total_records": task.get("total_records", 0),
        "success_records": task.get("success_records", 0),
        "failed_records": task.get("failed_records", 0),
        "import_batch": task.get("import_batch"),
        "error_count": len(task.get("errors", [])),
        "errors": task.get("errors", [])[:10]  # 只返回前10个错误
    }


@router.get("/tasks")
async def list_upload_tasks(
    status: Optional[str] = None,
    limit: int = 20
):
    """
    列出所有文件上传任务
    """
    tasks = []

    for task_id, task_info in upload_tasks.items():
        if status and task_info.get("status") != status:
            continue

        tasks.append({
            "task_id": task_id,
            "status": task_info.get("status", "unknown"),
            "filename": task_info.get("filename", ""),
            "start_time": task_info.get("start_time"),
            "total_records": task_info.get("total_records", 0),
            "success_records": task_info.get("success_records", 0)
        })

    # 按开始时间倒序排序
    tasks.sort(key=lambda x: x.get("start_time") or datetime.min, reverse=True)

    return {
        "tasks": tasks[:limit],
        "total_tasks": len(tasks),
        "limit": limit
    }


@router.get("/template")
async def download_template():
    """
    下载Excel模板文件
    """
    # 在实际项目中，这里应该返回一个模板文件
    # 现在返回模板的结构说明
    return {
        "message": "模板文件",
        "format": "Excel (.xlsx)",
        "required_columns": [
            "日期 (格式: YYYY-MM-DD)",
            "类型 (收入/支出)",
            "金额 (数字)",
            "类别 (如: 餐饮、交通、工资等)",
            "对方/商家 (可选)",
            "备注 (可选)"
        ],
        "example": [
            {
                "日期": "2024-01-15",
                "类型": "收入",
                "金额": 15000.00,
                "类别": "工资",
                "对方/商家": "公司A",
                "备注": "一月工资"
            },
            {
                "日期": "2024-01-16",
                "类型": "支出",
                "金额": 85.50,
                "类别": "餐饮",
                "对方/商家": "餐厅B",
                "备注": "午餐"
            }
        ]
    }

