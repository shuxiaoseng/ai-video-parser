#!/usr/bin/env python3
"""
测试脚本 - 临时修改日志级别为DEBUG
"""
import os
import sys

# 临时设置环境变量，将日志级别改为DEBUG
os.environ['LOG_LEVEL'] = 'DEBUG'

# 现在导入应用
from main import app
import uvicorn
from app.core.config import settings

print(f"日志级别设置为: {settings.LOG_LEVEL}")
print(f"DEBUG模式: {settings.DEBUG}")

# 运行测试
if __name__ == "__main__":
    # 运行服务器进行测试
    print("启动服务器进行测试...")
    print(f"服务地址: http://{settings.HOST}:{settings.PORT}")
    
    # 在后台启动服务器
    import subprocess
    import time
    
    # 启动服务器进程
    server_process = subprocess.Popen(
        [sys.executable, '-m', 'uvicorn', 'main:app', 
         '--host', settings.HOST, 
         '--port', str(settings.PORT),
         '--reload', 'false'],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    
    # 等待服务器启动
    print("等待服务器启动...")
    time.sleep(5)
    
    try:
        # 导入测试函数
        from test_real_video import test_with_real_video
        
        # 运行测试
        test_with_real_video()
        
    finally:
        # 停止服务器
        print("\n停止服务器...")
        server_process.terminate()
        server_process.wait()