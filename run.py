#!/usr/bin/env python3
"""
启动脚本
"""
import subprocess
import sys
import os

# 检查依赖
required_packages = [
    "fastapi",
    "uvicorn",
    "pydantic",
    "openai",
    "opencv-python",
    "numpy",
    "scikit-learn",
    "loguru",
    "ffmpeg-python",
    "python-multipart",
    "python-dotenv"
]

def check_dependencies():
    """检查依赖包"""
    missing = []
    
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
        except ImportError:
            missing.append(package)
    
    return missing

def install_dependencies():
    """安装依赖"""
    print("正在安装依赖...")
    
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("依赖安装完成！")
        return True
    except subprocess.CalledProcessError:
        print("依赖安装失败！")
        return False

def main():
    """主函数"""
    print("=== AI Video Parser 启动器 ===")
    
    # 检查依赖
    missing = check_dependencies()
    if missing:
        print(f"缺少依赖包: {', '.join(missing)}")
        choice = input("是否安装依赖？ (y/n): ")
        if choice.lower() == 'y':
            if not install_dependencies():
                return 1
        else:
            print("请手动安装依赖: pip install -r requirements.txt")
            return 1
    
    # 检查环境变量
    env_file = ".env"
    if not os.path.exists(env_file):
        print("警告: 未找到 .env 文件")
        print("请复制 .env.example 为 .env 并配置API密钥")
        
        if os.path.exists(".env.example"):
            choice = input("是否创建 .env 文件？ (y/n): ")
            if choice.lower() == 'y':
                import shutil
                shutil.copy(".env.example", ".env")
                print("已创建 .env 文件，请编辑并配置API密钥")
                return 1
    
    # 启动服务
    print("启动 AI Video Parser...")
    print(f"访问地址: http://127.0.0.1:8999")
    print(f"API文档: http://127.0.0.1:8999/docs")
    print("按 Ctrl+C 停止服务")
    print("=" * 40)
    
    try:
        subprocess.call([sys.executable, "-m", "uvicorn", "main:app", "--reload", "--host", "127.0.0.1", "--port", "8999"])
    except KeyboardInterrupt:
        print("\n服务已停止")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())