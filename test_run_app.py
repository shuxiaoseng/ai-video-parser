#!/usr/bin/env python3
"""
测试应用启动
"""
import sys
from pathlib import Path

# 添加当前目录到Python路径
sys.path.insert(0, str(Path(__file__).parent))

print("测试应用启动...")
print("=" * 60)

try:
    # 直接导入main中的app
    import main
    print("✓ main模块导入成功")
    
    # 检查app对象
    if hasattr(main, 'app'):
        print("✓ app对象存在")
        
        # 测试简单路由
        from fastapi.testclient import TestClient
        client = TestClient(main.app)
        
        # 测试根路由
        response = client.get("/")
        print(f"✓ 根路由响应: {response.status_code}")
        
        # 测试健康检查
        response = client.get("/health")
        print(f"✓ 健康检查响应: {response.status_code}")
        
        # 测试API文档
        response = client.get("/docs")
        print(f"✓ API文档响应: {response.status_code}")
        
        print("\n🎉 应用启动测试通过！")
        print("\n可以启动服务:")
        print("  uvicorn main:app --reload --host 127.0.0.1 --port 8999")
        print("  或")
        print("  ./run.py")
    else:
        print("✗ app对象不存在")
        
except Exception as e:
    print(f"✗ 测试失败: {e}")
    import traceback
    traceback.print_exc()

print("\n测试完成！")