#!/bin/bash

# AI Video Parser 安装脚本（使用国内镜像源解决SSL问题）

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 镜像源配置
MIRRORS=(
    "https://pypi.tuna.tsinghua.edu.cn/simple"  # 清华大学
    "https://mirrors.aliyun.com/pypi/simple/"   # 阿里云
    "https://pypi.mirrors.ustc.edu.cn/simple/"  # 中国科技大学
    "https://pypi.douban.com/simple/"           # 豆瓣
)

# 包列表（使用已知可用的版本）
PACKAGES=(
    "fastapi==0.104.1"
    "uvicorn[standard]==0.24.0"
    "pydantic==2.5.0"
    "pydantic-settings==2.1.0"
    "python-multipart==0.0.6"
    "pillow==10.1.0"
    "opencv-python==4.8.1.78"
    "numpy==1.24.3"
    "scikit-learn==1.3.2"
    "scikit-image==0.22.0"
    "openai==1.3.0"
    "python-dotenv==1.0.0"
    "loguru==0.7.2"
    "ffmpeg-python==0.2.0"
)

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}AI Video Parser 安装脚本${NC}"
echo -e "${BLUE}（使用国内镜像源解决SSL问题）${NC}"
echo -e "${BLUE}========================================${NC}"
echo

# 检查Python版本
echo -e "${YELLOW}检查Python版本...${NC}"
PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)

if [ $PYTHON_MAJOR -lt 3 ] || ([ $PYTHON_MAJOR -eq 3 ] && [ $PYTHON_MINOR -lt 8 ]); then
    echo -e "${RED}错误: 需要Python 3.8或更高版本，当前版本: $PYTHON_VERSION${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Python版本: $PYTHON_VERSION${NC}"

# 检查pip
echo -e "\n${YELLOW}检查pip...${NC}"
if ! command -v pip3 &> /dev/null; then
    echo -e "${RED}错误: pip3未安装${NC}"
    echo "请先安装pip3:"
    echo "  macOS: brew install python3"
    echo "  Ubuntu/Debian: sudo apt-get install python3-pip"
    exit 1
fi

echo -e "${GREEN}✓ pip已安装${NC}"

# 测试镜像源连接
echo -e "\n${YELLOW}测试镜像源连接...${NC}"
WORKING_MIRROR=""

for mirror in "${MIRRORS[@]}"; do
    echo -n "测试 $mirror... "
    
    # 提取主机名用于--trusted-host
    hostname=$(echo $mirror | sed 's|https://||' | sed 's|/.*||')
    
    # 测试连接
    if python3 -m pip install --dry-run --index-url $mirror --trusted-host $hostname fastapi==0.104.1 2>/dev/null | grep -q "Would install"; then
        echo -e "${GREEN}可用${NC}"
        WORKING_MIRROR=$mirror
        WORKING_HOST=$hostname
        break
    else
        echo -e "${RED}不可用${NC}"
    fi
done

if [ -z "$WORKING_MIRROR" ]; then
    echo -e "${RED}所有镜像源都不可用，尝试使用官方源（可能遇到SSL问题）${NC}"
    WORKING_MIRROR="https://pypi.org/simple"
    WORKING_HOST="pypi.org"
fi

echo -e "${GREEN}✓ 使用镜像源: $WORKING_MIRROR${NC}"

# 安装依赖
echo -e "\n${YELLOW}安装依赖包...${NC}"

FAILED_PACKAGES=()
SUCCESS_PACKAGES=()

for package in "${PACKAGES[@]}"; do
    package_name=$(echo $package | cut -d'=' -f1)
    
    echo -n "安装 $package... "
    
    # 尝试安装指定版本
    if python3 -m pip install --index-url $WORKING_MIRROR --trusted-host $WORKING_HOST $package 2>/dev/null; then
        echo -e "${GREEN}成功${NC}"
        SUCCESS_PACKAGES+=("$package")
    else
        echo -n "${RED}失败，尝试安装最新版本... ${NC}"
        
        # 尝试安装最新版本
        if python3 -m pip install --index-url $WORKING_MIRROR --trusted-host $WORKING_HOST $package_name 2>/dev/null; then
            echo -e "${GREEN}成功（最新版）${NC}"
            SUCCESS_PACKAGES+=("$package_name（最新版）")
        else
            echo -e "${RED}完全失败${NC}"
            FAILED_PACKAGES+=("$package")
        fi
    fi
done

# 显示安装结果
echo -e "\n${BLUE}========================================${NC}"
echo -e "${BLUE}安装结果${NC}"
echo -e "${BLUE}========================================${NC}"

echo -e "${GREEN}成功安装: ${#SUCCESS_PACKAGES[@]} 个包${NC}"
echo -e "${RED}失败: ${#FAILED_PACKAGES[@]} 个包${NC}"

if [ ${#FAILED_PACKAGES[@]} -gt 0 ]; then
    echo -e "\n${YELLOW}失败的包:${NC}"
    for package in "${FAILED_PACKAGES[@]}"; do
        echo "  - $package"
    done
    
    echo -e "\n${YELLOW}建议手动安装失败的包:${NC}"
    for package in "${FAILED_PACKAGES[@]}"; do
        package_name=$(echo $package | cut -d'=' -f1)
        echo "  pip install --index-url $WORKING_MIRROR --trusted-host $WORKING_HOST $package_name"
    done
fi

# 创建必要目录
echo -e "\n${YELLOW}创建项目目录...${NC}"
mkdir -p data/uploads data/frames data/uploads/thumbnails logs

echo -e "${GREEN}✓ 目录创建完成${NC}"

# 验证安装
echo -e "\n${YELLOW}验证安装...${NC}"

VALIDATION_COMMANDS=(
    "import fastapi; print(f'FastAPI: {fastapi.__version__}')"
    "import uvicorn; print(f'Uvicorn: {uvicorn.__version__}')"
    "import pydantic; print(f'Pydantic: {pydantic.__version__}')"
    "import PIL; print(f'Pillow: {PIL.__version__}')"
    "import cv2; print(f'OpenCV: {cv2.__version__}')"
    "import numpy; print(f'NumPy: {numpy.__version__}')"
    "import sklearn; print(f'scikit-learn: {sklearn.__version__}')"
    "import skimage; print(f'scikit-image: {skimage.__version__}')"
    "import loguru; print(f'Loguru: {loguru.__version__}')"
    "import ffmpeg; print('FFmpeg-python: 导入成功')"
)

for cmd in "${VALIDATION_COMMANDS[@]}"; do
    package=$(echo $cmd | cut -d' ' -f2)
    echo -n "检查 $package... "
    
    if python3 -c "$cmd" 2>/dev/null; then
        echo -e "${GREEN}✓${NC}"
    else
        echo -e "${RED}✗${NC}"
    fi
done

# 创建.env文件（如果不存在）
echo -e "\n${YELLOW}检查配置文件...${NC}"
if [ ! -f ".env" ] && [ -f ".env.example" ]; then
    cp .env.example .env
    echo -e "${GREEN}✓ 创建了 .env 文件${NC}"
    echo "请编辑 .env 文件配置API密钥（可选）"
elif [ -f ".env" ]; then
    echo -e "${GREEN}✓ .env 文件已存在${NC}"
else
    echo -e "${YELLOW}⚠️  未找到 .env 或 .env.example 文件${NC}"
fi

# 设置执行权限
echo -e "\n${YELLOW}设置脚本执行权限...${NC}"
chmod +x run.py test_curl.sh demo_extract_frame.py 2>/dev/null || true
echo -e "${GREEN}✓ 权限设置完成${NC}"

# 显示下一步操作
echo -e "\n${BLUE}========================================${NC}"
echo -e "${BLUE}安装完成！下一步操作${NC}"
echo -e "${BLUE}========================================${NC}"

echo -e "${GREEN}1. 启动服务:${NC}"
echo "   ./run.py"
echo "   或"
echo "   uvicorn main:app --reload --host 0.0.0.0 --port 8000"
echo

echo -e "${GREEN}2. 访问以下地址:${NC}"
echo "   服务地址: http://localhost:8000"
echo "   API文档: http://localhost:8000/docs"
echo "   健康检查: http://localhost:8000/health"
echo

echo -e "${GREEN}3. 测试视频帧截取功能:${NC}"
echo "   ./test_curl.sh"
echo "   或"
echo "   python demo_extract_frame.py"
echo

echo -e "${GREEN}4. 上传视频测试:${NC}"
echo "   curl -X POST http://localhost:8000/api/video/extract-frame \\"
echo "        -F \"file=@your_video.mp4\" \\"
echo "        -F \"timestamp=2.0\""
echo

echo -e "${BLUE}========================================${NC}"
echo -e "${GREEN}🎉 AI Video Parser 安装完成！${NC}"
echo -e "${BLUE}========================================${NC}"
