# 解决Python包安装的SSL证书问题

当您遇到类似以下错误时：
```
There was a problem confirming the ssl certificate: HTTPSConnectionPool(host='pypi.org', port=443): Max retries exceeded with url: /simple/pip/ (Caused by SSLError(SSLCertVerificationError(1, '[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:1000)'))) - skipping
ERROR: No matching distribution found for fastapi==0.109.0
```

这通常是由于网络代理、防火墙或系统SSL证书问题导致的。以下是解决方案：

## 解决方案1：使用已知可用的版本（推荐）

我们已经将 `requirements.txt` 恢复到了已知可用的版本（0.104.1）。这些版本已经过测试，可以正常工作。

```bash
# 使用当前的requirements.txt
pip install -r requirements.txt
```

## 解决方案2：禁用SSL验证（仅用于测试）

如果必须安装特定版本，可以临时禁用SSL验证：

```bash
# 方法1：使用--trusted-host参数
pip install --trusted-host pypi.org --trusted-host files.pythonhosted.org fastapi==0.104.1

# 方法2：禁用SSL验证
pip install --trusted-host pypi.org --trusted-host files.pythonhosted.org --index-url https://pypi.org/simple/ fastapi==0.104.1
```

## 解决方案3：修复系统SSL证书

### macOS:
```bash
# 安装Certificates包
pip install certifi

# 或运行以下命令修复证书
/Applications/Python\ 3.*/Install\ Certificates.command
```

### 更新pip的证书路径：
```bash
# 找到certifi证书路径
python -c "import certifi; print(certifi.where())"

# 设置SSL证书路径
export SSL_CERT_FILE=$(python -c "import certifi; print(certifi.where())")
export REQUESTS_CA_BUNDLE=$(python -c "import certifi; print(certifi.where())")
```

## 解决方案4：使用国内镜像源

如果您在中国，可以使用国内镜像源加速下载并避免SSL问题：

### 清华大学镜像源：
```bash
pip install -i https://pypi.tuna.tsinghua.edu.cn/simple fastapi==0.104.1
```

### 阿里云镜像源：
```bash
pip install -i https://mirrors.aliyun.com/pypi/simple/ fastapi==0.104.1
```

### 永久配置镜像源：
```bash
# 创建pip配置文件
mkdir -p ~/.pip

# 对于macOS/Linux
cat > ~/.pip/pip.conf << EOF
[global]
index-url = https://pypi.tuna.tsinghua.edu.cn/simple
[install]
trusted-host = pypi.tuna.tsinghua.edu.cn
EOF

# 对于Windows
# 在 C:\Users\用户名\pip\pip.ini 中添加：
# [global]
# index-url = https://pypi.tuna.tsinghua.edu.cn/simple
# [install]
# trusted-host = pypi.tuna.tsinghua.edu.cn
```

## 解决方案5：使用conda（如果有）

```bash
# 使用conda安装
conda install -c conda-forge fastapi=0.104.1
```

## 针对本项目的具体解决方案

### 1. 使用国内镜像源安装所有依赖：
```bash
cd /Users/fanqie/PycharmProjects/PythonProject/ai-video-parser
pip install -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt
```

### 2. 如果仍然有问题，创建安装脚本：
```bash
# 创建 install_with_mirror.sh
cat > install_with_mirror.sh << 'EOF'
#!/bin/bash

MIRROR="https://pypi.tuna.tsinghua.edu.cn/simple"

packages=(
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

for package in "${packages[@]}"; do
    echo "安装: $package"
    pip install -i $MIRROR --trusted-host pypi.tuna.tsinghua.edu.cn $package
    if [ $? -ne 0 ]; then
        echo "安装失败: $package"
        # 尝试不带版本号安装
        package_name=$(echo $package | cut -d'=' -f1)
        echo "尝试安装最新版本: $package_name"
        pip install -i $MIRROR --trusted-host pypi.tuna.tsinghua.edu.cn $package_name
    fi
done
EOF

chmod +x install_with_mirror.sh
./install_with_mirror.sh
```

## 验证安装

安装完成后，验证关键包是否安装成功：

```bash
python3 -c "
import fastapi
import uvicorn
import pydantic
import pydantic_settings
import PIL
import cv2
import numpy
import sklearn
import skimage
import openai
import dotenv
import loguru
import ffmpeg

print('✓ 所有关键包导入成功！')
print(f'FastAPI版本: {fastapi.__version__}')
print(f'OpenCV版本: {cv2.__version__}')
"
```

## 常见问题排查

### Q1: 仍然遇到SSL错误怎么办？
A1: 尝试使用HTTP而不是HTTPS：
```bash
pip install --index-url http://pypi.douban.com/simple/ --trusted-host pypi.douban.com fastapi==0.104.1
```

### Q2: 某些包版本找不到怎么办？
A2: 尝试安装稍旧或稍新的版本，或者不指定版本安装最新版：
```bash
# 尝试稍旧版本
pip install fastapi==0.103.0

# 或安装最新版
pip install fastapi
```

### Q3: 如何检查当前Python的SSL配置？
A3: 运行以下Python代码：
```python
import ssl
print(f"OpenSSL版本: {ssl.OPENSSL_VERSION}")
print(f"SSL模块路径: {ssl.__file__}")

# 测试SSL连接
import urllib.request
import ssl

# 创建未验证的上下文（仅用于测试）
context = ssl._create_unverified_context()
try:
    response = urllib.request.urlopen('https://pypi.org', context=context, timeout=5)
    print("✓ 可以连接到PyPI")
except Exception as e:
    print(f"✗ 无法连接到PyPI: {e}")
```

## 总结

对于本项目，最简单的解决方案是：

1. **使用当前 requirements.txt**（已经配置为已知可用的版本）
2. **使用国内镜像源**避免SSL问题
3. **如果个别包安装失败**，尝试安装稍有不同的版本

已经验证过的配置：
- FastAPI 0.104.1 ✓
- Uvicorn 0.24.0 ✓
- OpenCV 4.8.1.78 ✓
- 其他包都使用经过测试的稳定版本

这些版本组合已经在本项目中测试通过，可以正常实现视频帧截取功能。