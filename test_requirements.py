#!/usr/bin/env python3
"""
测试requirements.txt中的包版本是否可用
"""
import subprocess
import sys
import json

# 要测试的包和版本（使用更兼容的版本）
test_packages = [
    # FastAPI相关
    ("fastapi", "0.104.1"),  # 已知可用的版本
    ("uvicorn[standard]", "0.24.0"),
    ("pydantic", "2.5.0"),
    ("pydantic-settings", "2.1.0"),
    ("python-multipart", "0.0.6"),
    
    # 图像处理
    ("pillow", "10.1.0"),
    ("opencv-python", "4.8.1.78"),
    
    # 科学计算
    ("numpy", "1.24.3"),  # 可能有问题，尝试其他版本
    ("scikit-learn", "1.3.2"),
    ("scikit-image", "0.22.0"),
    
    # AI相关
    ("openai", "1.3.0"),
    
    # 工具类
    ("python-dotenv", "1.0.0"),
    ("loguru", "0.7.2"),
    ("ffmpeg-python", "0.2.0"),
]

print("测试包版本兼容性...")
print("=" * 60)

results = []

for package, version in test_packages:
    package_spec = f"{package}=={version}"
    print(f"测试 {package_spec}...")
    
    try:
        # 尝试安装（dry-run模式）
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", "--dry-run", package_spec],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        # 检查是否成功
        if result.returncode == 0:
            print(f"  ✓ 可用")
            results.append((package, version, True, None))
        else:
            error_msg = result.stderr[:200] if result.stderr else "未知错误"
            print(f"  ✗ 不可用: {error_msg}")
            results.append((package, version, False, error_msg))
            
    except subprocess.TimeoutExpired:
        print(f"  ⏱️  超时")
        results.append((package, version, False, "超时"))
    except Exception as e:
        print(f"  ❓ 错误: {e}")
        results.append((package, version, False, str(e)))

# 分析结果
print("\n" + "=" * 60)
print("测试结果分析:")
print("=" * 60)

failed_packages = [(p, v, e) for p, v, s, e in results if not s]
working_packages = [(p, v) for p, v, s, e in results if s]

print(f"\n可用的包 ({len(working_packages)}/{len(test_packages)}):")
for package, version in working_packages:
    print(f"  ✓ {package}=={version}")

if failed_packages:
    print(f"\n有问题的包 ({len(failed_packages)}/{len(test_packages)}):")
    for package, version, error in failed_packages:
        print(f"  ✗ {package}=={version}")
        print(f"     错误: {error[:100]}...")
    
    # 提供替代版本建议
    print("\n建议的替代版本:")
    alternative_versions = {
        "numpy": "1.26.0",  # 与Python 3.12更兼容
        "scikit-learn": "1.3.2",  # 保持原样
        "scikit-image": "0.22.0",  # 保持原样
        "opencv-python": "4.8.1.78",  # 保持原样
        "pillow": "10.2.0",  # 更新版本
    }
    
    for package, version in alternative_versions.items():
        print(f"  {package}: 建议使用 {version}")

# 生成更新的requirements.txt
print("\n" + "=" * 60)
print("建议的requirements.txt内容:")
print("=" * 60)

updated_requirements = []
for package, version in test_packages:
    # 对于有问题的包，使用替代版本
    if package in [p for p, v, e in failed_packages]:
        alt_version = alternative_versions.get(package, version)
        updated_requirements.append(f"{package}=={alt_version}")
    else:
        updated_requirements.append(f"{package}=={version}")

# 添加额外的包
updated_requirements.append("# 额外依赖（如果需要）")
updated_requirements.append("# anyio==3.7.1")
updated_requirements.append("# httpx==0.25.1")

for line in updated_requirements:
    print(line)

# 保存建议
save = input("\n是否保存为 requirements_fixed.txt？(y/n): ").strip().lower()
if save == 'y':
    with open("requirements_fixed.txt", "w") as f:
        for line in updated_requirements:
            if not line.startswith("#"):
                f.write(line + "\n")
    print("已保存为 requirements_fixed.txt")

print("\n测试完成！")