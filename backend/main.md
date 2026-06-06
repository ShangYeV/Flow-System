作为您的软件架构师搭档，看到您已成功完成了前端主界面的制作，并且界面功能清晰、组件完整。现在，我们将无缝衔接到后端部分的开发。后端将负责提供数据API、处理Excel文件上传与解析、进行数据存储与计算，是整个系统的“大脑”。

以下是为您规划的后端开发详细步骤与架构实现方案。

### 第一步：规划后端API接口（前后端契约）

首先，我们需要明确前端需要哪些数据，从而设计后端的API。根据您的`Dashboard.vue`，我们定义以下核心接口：

1.  **数据统计接口** (`GET /api/statistics`)：返回总收入、总支出、结余、月度数据等，用于填充顶部的统计卡片。
2.  **交易记录列表接口** (`GET /api/transactions`)：支持分页、筛选（按日期、类型）的流水数据，用于填充表格。
3.  **图表数据接口** (`GET /api/charts/trend`) 和 (`GET /api/charts/category`)：分别生成月度趋势数据和支出分类数据，用于ECharts图表。
4.  **文件上传接口** (`POST /api/upload`)：接收前端上传的Excel文件，触发后台解析任务。
5.  **任务状态查询接口** (`GET /api/task/{task_id}`)：查询文件解析异步任务的处理状态和结果。

### 第二步：创建后端项目结构与核心文件

在您的项目根目录下，`backend`文件夹应已存在（由Docker Compose挂载）。现在在其中创建完整的项目结构。

```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI应用主入口
│   ├── database.py            # 数据库连接与引擎配置
│   ├── models.py              # SQLAlchemy数据模型定义（对应数据库表）
│   ├── schemas.py             # Pydantic模型定义（用于API请求/响应验证）
│   ├── crud.py                # 数据库增删改查（CRUD）操作函数
│   ├── api/                   # API路由模块
│   │   ├── __init__.py
│   │   ├── endpoints/         # 各个端点（路由）的实现
│   │   │   ├── __init__.py
│   │   │   ├── statistics.py
│   │   │   ├── transactions.py
│   │   │   ├── upload.py
│   │   │   └── charts.py
│   │   └── dependencies.py    # 依赖注入（如获取数据库会话）
│   ├── core/                  # 核心配置
│   │   ├── __init__.py
│   │   ├── config.py          # 从环境变量加载配置
│   │   └── security.py        # 安全相关（如密码哈希，第一版可简略）
│   ├── services/              # 业务逻辑层
│   │   ├── __init__.py
│   │   ├── excel_parser.py    # Excel解析核心逻辑
│   │   └── statistics.py      # 统计计算逻辑
│   └── worker.py              # Celery异步任务定义（用于后台解析Excel）
├── requirements.txt           # Python项目依赖
└── Dockerfile                 # 后端容器构建文件
```

### 第三步：编写核心代码文件

以下是几个最关键文件的初始内容，您可以直接创建并填充。

**1. 依赖文件 (`backend/requirements.txt`)**
```txt
# Web框架与服务器
fastapi==0.104.1
uvicorn[standard]==0.24.0

# 数据库
sqlalchemy==2.0.23
pymysql==1.1.0
alembic==1.12.1  # 用于数据库迁移（可选但推荐）

# 数据处理
pandas==2.1.3
openpyxl==3.1.2  # 用于读写.xlsx文件

# 异步任务
celery==5.3.4
redis==5.0.1

# 其他工具
python-multipart==0.0.6  # FastAPI文件上传必须
python-dotenv==1.0.0     # 环境变量管理
python-jose[cryptography]==3.3.0  # JWT令牌（如需认证）
passlib[bcrypt]==1.7.4   # 密码哈希
```

**2. 应用主入口 (`backend/app/main.py`)**
```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api.api import api_router
from app.database import engine
from app import models  # 导入以创建表（开发用，生产应用Alembic迁移）

# 创建数据库表（仅开发环境方便使用）
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="个人现金流管理系统API", version="1.0.0")

# 设置CORS，允许前端访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8080"],  # 前端开发服务器地址
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 包含所有API路由
app.include_router(api_router, prefix="/api")

@app.get("/")
async def root():
    return {"message": "个人现金流管理系统后端API服务运行中"}
```

**3. 数据库模型 (`backend/app/models.py`)**
```python
from sqlalchemy import Column, Integer, String, Date, Enum, DECIMAL, Text, TIMESTAMP
from sqlalchemy.sql import func
from app.database import Base
import enum

class TransactionType(str, enum.Enum):
    INCOME = "收入"
    EXPENSE = "支出"

class CashFlow(Base):
    """现金流流水表模型"""
    __tablename__ = "cash_flow"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    transaction_date = Column(Date, nullable=False, index=True, comment="交易日期")
    transaction_type = Column(Enum(TransactionType), nullable=False, comment="收入/支出")
    amount = Column(DECIMAL(10, 2), nullable=False, comment="金额")
    category = Column(String(50), index=True, comment="类别")
    counterparty = Column(String(100), comment="对方/商家")
    description = Column(Text, comment="备注")
    import_batch = Column(String(50), comment="导入批次号")
    created_at = Column(TIMESTAMP, server_default=func.now(), comment="创建时间")

    def __repr__(self):
        return f"<CashFlow(id={self.id}, date={self.transaction_date}, type={self.transaction_type}, amount={self.amount})>"
```

**4. 核心业务逻辑 - Excel解析 (`backend/app/services/excel_parser.py`)**
```python
import pandas as pd
from datetime import datetime
from typing import List, Dict, Any
import logging
from app.models import TransactionType

logger = logging.getLogger(__name__)

class ExcelParser:
    """解析上传的Excel现金流文件"""
    
    # 定义期望的Excel列名映射（可根据实际文件表头调整）
    COLUMN_MAPPING = {
        '日期': 'date',
        '交易时间': 'date',
        '类型': 'type',
        '收/支': 'type',
        '金额': 'amount',
        '分类': 'category',
        '对方': 'counterparty',
        '商品': 'counterparty',
        '备注': 'description',
    }
    
    @staticmethod
    def parse(file_path: str) -> List[Dict[str, Any]]:
        """
        解析Excel文件，返回标准化交易记录列表
        """
        try:
            # 使用pandas读取Excel，可根据需要调整engine
            df = pd.read_excel(file_path, engine='openpyxl')
            logger.info(f"成功读取Excel文件，形状: {df.shape}")
            
            # 标准化列名
            df.rename(columns=ExcelParser.COLUMN_MAPPING, inplace=True)
            
            transactions = []
            for _, row in df.iterrows():
                # 数据清洗与转换逻辑
                transaction = ExcelParser._parse_row(row)
                if transaction:
                    transactions.append(transaction)
            
            logger.info(f"解析完成，共{len(transactions)}条有效记录")
            return transactions
            
        except Exception as e:
            logger.error(f"解析Excel文件失败: {str(e)}")
            raise ValueError(f"文件解析错误: {str(e)}")
    
    @staticmethod
    def _parse_row(row: pd.Series) -> Dict[str, Any] | None:
        """解析单行数据"""
        try:
            # 处理日期
            if pd.isna(row.get('date')):
                return None
            date_val = row['date']
            if isinstance(date_val, pd.Timestamp):
                transaction_date = date_val.date()
            else:
                # 尝试其他格式解析
                transaction_date = datetime.strptime(str(date_val), '%Y-%m-%d').date()
            
            # 处理类型
            type_str = str(row.get('type', '')).strip()
            if '收' in type_str or '收入' in type_str or 'in' in type_str.lower():
                transaction_type = TransactionType.INCOME
            else:
                transaction_type = TransactionType.EXPENSE
            
            # 处理金额
            amount = float(row.get('amount', 0))
            if amount <= 0:
                return None
            
            return {
                'transaction_date': transaction_date,
                'transaction_type': transaction_type,
                'amount': amount,
                'category': str(row.get('category', '其他')).strip(),
                'counterparty': str(row.get('counterparty', '')).strip(),
                'description': str(row.get('description', '')).strip(),
            }
        except Exception as e:
            logger.warning(f"解析行数据失败，跳过: {row.to_dict()}, 错误: {e}")
            return None
```

**5. 文件上传与异步任务端点 (`backend/app/api/endpoints/upload.py`)**
```python
from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from typing import Optional
import os
import uuid
from app.services.excel_parser import ExcelParser
from app.services import statistics
from app.crud import transaction as crud_transaction
from app.api.dependencies import get_db
from sqlalchemy.orm import Session
from fastapi import Depends
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/upload")
async def upload_excel(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    上传Excel文件并触发后台解析任务。
    返回任务ID，前端可轮询任务状态。
    """
    # 1. 文件校验
    if not file.filename.endswith(('.xls', '.xlsx')):
        raise HTTPException(status_code=400, detail="仅支持.xls或.xlsx格式文件")
    
    # 2. 保存文件
    file_id = str(uuid.uuid4())
    file_path = os.path.join(UPLOAD_DIR, f"{file_id}_{file.filename}")
    
    with open(file_path, "wb") as buffer:
        content = await file.read()
        buffer.write(content)
    
    # 3. 在后台处理文件解析与入库
    background_tasks.add_task(process_excel_file, file_path, file_id, db)
    
    return JSONResponse(
        content={
            "message": "文件已接收，正在后台处理",
            "task_id": file_id,
            "filename": file.filename
        }
    )

def process_excel_file(file_path: str, batch_id: str, db: Session):
    """
    后台处理函数：解析Excel并存入数据库
    """
    try:
        # 1. 解析Excel
        parser = ExcelParser()
        transactions_data = parser.parse(file_path)
        
        if not transactions_data:
            logger.warning(f"文件 {file_path} 未解析出有效数据")
            return
        
        # 2. 批量存入数据库
        for data in transactions_data:
            data['import_batch'] = batch_id
            crud_transaction.create_cashflow(db=db, cashflow_in=data)
        
        logger.info(f"批次 {batch_id} 处理完成，导入 {len(transactions_data)} 条记录")
        
        # 3. 清理临时文件
        os.remove(file_path)
        
    except Exception as e:
        logger.error(f"处理文件 {file_path} 时出错: {str(e)}", exc_info=True)
        # 可在此处添加更详细的错误处理，如记录失败任务状态
```

**6. 数据统计端点 (`backend/app/api/endpoints/statistics.py`)**
```python
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.api.dependencies import get_db
from app.services import statistics as stats_service
from datetime import date, timedelta

router = APIRouter()

@router.get("/statistics")
async def get_statistics(
    db: Session = Depends(get_db),
    start_date: date = date.today().replace(day=1),  # 默认当月
    end_date: date = date.today()
):
    """
    获取现金流统计概览
    """
    stats = stats_service.calculate_statistics(db, start_date, end_date)
    
    return {
        "total_income": float(stats['total_income']) if stats['total_income'] else 0.0,
        "total_expense": float(stats['total_expense']) if stats['total_expense'] else 0.0,
        "current_balance": float(stats['current_balance']) if stats['current_balance'] else 0.0,
        "month_income": float(stats['month_income']) if stats['month_income'] else 0.0,
        "month_expense": float(stats['month_expense']) if stats['month_expense'] else 0.0,
        "liquid_asset": float(stats['liquid_asset']) if stats['liquid_asset'] else 0.0,
        "period": {
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat()
        }
    }
```

### 第四步：启动与测试后端服务

1.  **安装后端依赖**（在容器内）：
    ```bash
    docker-compose exec backend bash
    cd /app
    pip install -r requirements.txt
    ```
    或在宿主机`backend`目录下安装（依赖会通过卷挂载同步到容器）。

2.  **启动服务**：由于您的`docker-compose.yml`已配置，后端服务应随`docker-compose up -d`自动启动。访问 `http://localhost:8000/docs` 查看自动生成的交互式API文档（Swagger UI）。

3.  **初步测试**：在Swagger UI中或使用Postman，尝试调用 `GET /api/statistics` 等接口，验证服务是否正常运行。

### 第五步：前后端联调

1.  **修改前端API调用**：在`Dashboard.vue`中，将模拟数据替换为真实的API调用。例如，在`onMounted`中：
    ```javascript
    import axios from 'axios';
    const api = axios.create({ baseURL: 'http://localhost:8000' });
    
    // 获取统计数据
    const fetchStatistics = async () => {
        try {
            const response = await api.get('/api/statistics');
            const data = response.data;
            totalIncome.value = data.total_income;
            totalExpense.value = data.total_expense;
            // ... 更新其他响应式数据
        } catch (error) {
            console.error('获取统计失败:', error);
            ElMessage.error('加载数据失败');
        }
    };
    ```
    在`onMounted`中调用`fetchStatistics()`。

2.  **文件上传对接**：将`handleUpload`函数中的模拟上传，改为调用您刚实现的`POST /api/upload`接口。

### 后续开发重点
1.  **完善错误处理与用户反馈**。
2.  **实现更复杂的查询筛选**（按类别、时间范围）。
3.  **添加用户认证与多用户支持**（使用JWT）。
4.  **优化异步任务**，使用Celery+Redis实现真正的异步队列，并添加任务状态查询接口。
5.  **编写数据库迁移脚本**（使用Alembic），便于数据库结构变更。

现在，您的后端基础骨架已经搭建完成。请从实现最基本的`/api/statistics`和`/api/upload`接口开始，确保前后端能够通信，再逐步完善其他功能。如果在实现具体接口时遇到问题，我们可以随时深入讨论。