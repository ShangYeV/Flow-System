测试命令

```
python -c "
import sys
print('Python路径:', sys.path)

try:
    from app.log import getLogger
    print('✅ log模块导入成功')
    
    from app.core.config import settings
    print('✅ core.config模块导入成功')
    
    from app.api.api import api_router
    print('✅ api_router导入成功')
    
    print('✅ 所有模块导入成功，应用可以启动')
except Exception as e:
    print(f'❌ 导入失败: {e}')
    import traceback
    traceback.print_exc()
"
```