#!/bin/bash

# AI Video Parser 安装脚本

set -e

echo "=== AI Video Parser 安装脚本 ==="
echo ""

# 检查Python版本
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)

if [ $PYTHON_MAJOR -lt 3 ] || ([ $PYTHON_MAJOR -eq 3 ] && [ $PYTHON_MINOR -lt 9 ]); then
    echo "错误: 需要Python 3.9或更高版本，当前版本: $PYTHON_VERSION"
    exit 1
fi

echo "✓ Python版本: $PYTHON_VERSION"

# 检查ffmpeg
if command -v ffmpeg &> /dev/null; then
    FFMPEG_VERSION=$(ffmpeg -version | head -n1 | awk '{print $3}')
    echo "✓ FFmpeg版本: $FFMPEG_VERSION"
else
    echo "警告: 未找到FFmpeg，视频处理功能将不可用"
    echo "请安装FFmpeg:"
    echo "  Ubuntu/Debian: sudo apt-get install ffmpeg"
    echo "  macOS: brew install ffmpeg"
    echo "  Windows: 从官网下载安装"
    read -p "是否继续安装？(y/n): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# 创建虚拟环境
if [ ! -d "venv" ]; then
    echo "创建虚拟环境..."
    python3 -m venv venv
    echo "✓ 虚拟环境创建完成"
fi

# 激活虚拟环境
source venv/bin/activate

# 升级pip
echo "升级pip..."
pip install --upgrade pip

# 安装依赖
echo "安装Python依赖..."
pip install -r requirements.txt

echo "✓ 依赖安装完成"

# 创建配置文件
if [ ! -f ".env" ]; then
    echo "创建配置文件..."
    if [ -f ".env.example" ]; then
        cp .env.example .env
        echo "✓ 配置文件已创建 (.env)"
        echo "请编辑 .env 文件配置API密钥和其他设置"
    else
        echo "警告: 未找到 .env.example 文件"
    fi
else
    echo "✓ 配置文件已存在 (.env)"
fi

# 创建必要目录
mkdir -p data/uploads data/frames logs

echo "✓ 目录结构创建完成"

# 设置文件权限
chmod +x run.py test_api.py

echo ""
echo "安装完成！"
echo ""
echo "使用以下命令启动服务:"
echo "  1. 激活虚拟环境: source venv/bin/activate"
echo "  2. 启动服务: python run.py"
echo "  3. 或直接运行: ./run.py"
echo ""
echo "访问地址: http://localhost:8000"
echo "API文档: http://localhost:8000/docs"
echo ""
echo "测试API: python test_api.py"
echo ""

deactivate

echo "=== 安装脚本完成 ==="