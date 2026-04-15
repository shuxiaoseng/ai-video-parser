#!/usr/bin/env python3
"""
检查依赖包版本可用性
"""
import subprocess
import sys

# 要检查的包和版本
packages = [
    "fastapi==0.109.0",
    "uvicorn[standard]==0.27.0",
    "pydantic==2.5.3",
    "pydantic-settings==2.1.0",
    "python-multipart==0.0.6",
    "pillow==10.2.0",
    "opencv-python==4.8.1.78",
    "numpy==1.26.3",
    "scikit-learn==1.4.0",
    "scikit-image==0.22.0",
    "openai==1.12.0",
    "python-dotenv==1.0.0",
    "loguru==0.7.2",
    "ffmpeg-python==0.2.0"
]

print("检查依赖包版本可用性...")
print("=" * 60)

available_packages = []
unavailable_packages = []

for package_spec in packages:
    package_name = package_spec.split('==')[0]
    version = package_spec.split('==')[1] if '==' in package_spec else 'latest'
    
    print(f"检查 {package_spec}...")
    
    try:
        # 尝试获取包信息
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", "--dry-run", package_spec],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if "ERROR" in result.stderr or "Could not find a version" in result.stderr:
            print(f"  ✗ 不可用: {package_spec}")
            unavailable_packages.append(package_spec)
        else:
            print(f"  ✓ 可用: {package_spec}")
            available_packages.append(package_spec)
            
    except subprocess.TimeoutExpired:
        print(f"  ⏱️  超时: {package_spec}")
        unavailable_packages.append(package_spec)
    except Exception as e:
        print(f"  ❓ 错误: {package_spec} - {e}")
        unavailable_packages.append(package_spec)

print("\n" + "=" * 60)
print("检查结果:")
print(f"可用包: {len(available_packages)}/{len(packages)}")
print(f"不可用包: {len(unavailable_packages)}/{len(packages)}")

if unavailable_packages:
    print("\n不可用的包:")
    for package in unavailable_packages:
        print(f"  - {package}")
    
    print("\n建议使用以下替代版本:")
    print("""
fastapi==0.104.1  # 我们知道这个版本存在
uvicorn[standard]==0.24.0  # 与fastapi 0.104.1兼容
pydantic==2.5.0  # 与fastapi 0.104.1兼容
pydantic-settings==2.1.0
python-multipart==0.0.6
pillow==10.1.0  # 更稳定的版本
opencv-python==4.8.1.78
numpy==1.24.3  # 更兼容的版本
scikit-learn==1.3.2  # 更稳定的版本
scikit-image==0.22.0
openai==1.3.0  # 更稳定的版本
python-dotenv==1.0.0
loguru==0.7.2
ffmpeg-python==0.2.0
""")
else:
    print("\n🎉 所有包版本都可用！")

# 测试当前安装的版本
print("\n" + "=" * 60)
print("当前安装的版本:")

current_packages = [
    "fastapi",
    "uvicorn",
    "pydantic",
    "pydantic-settings",
    "python-multipart",
    "PIL",  # pillow
    "cv2",  # opencv-python
    "numpy",
    "sklearn",  # scikit-learn
    "skimage",  # scikit-image
    "openai",
    "dotenv",  # python-dotenv
    "loguru",
    "ffmpeg"
]

for package in current_packages:
    try:
        if package == "PIL":
            import PIL
            version = PIL.__version__
        elif package == "cv2":
            import cv2
            version = cv2.__version__
        elif package == "sklearn":
            import sklearn
            version = sklearn.__version__
        elif package == "skimage":
            import skimage
            version = skimage.__version__
        elif package == "dotenv":
            import dotenv
            version = dotenv.__version__
        else:
            module = __import__(package)
            version = getattr(module, "__version__", "未知")
        print(f"{package}: {version}")
    except ImportError:
        print(f"{package}: 未安装")
    except Exception as e:
        print(f"{package}: 获取版本失败 - {e}")