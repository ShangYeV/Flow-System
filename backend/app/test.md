

测试

log.py | database.py | models.py

```
# 1. 测试数据库连接
docker-compose exec backend python -c "from database import test_connection; print(test_connection())"

# 2. 测试日志系统
docker-compose exec backend python -c "import log as log; logger = log.getLogger('test'); logger.info('测试日志')"

# 3. 测试模型定义
docker-compose exec backend python -c "from database import init_db; init_db()"
```

检查数据库

```
# 1. 登录MySQL查看表
docker-compose exec mysql mysql -u shangye -p125675 cashflow_db -e "SHOW TABLES;"

# 2. 查看表结构
docker-compose exec mysql mysql -u shangye -p125675 cashflow_db -e "DESC cash_flow;"

# 3. 测试插入数据
docker-compose exec mysql mysql -u shangye -p125675 cashflow_db -e "
INSERT INTO cash_flow (transaction_date, transaction_type, amount, category, counterparty) 
VALUES ('2024-01-22', '收入', 1000.00, '测试', '测试商户');
SELECT * FROM cash_flow;
"
```

schemas

```
python test_schemas.py
```