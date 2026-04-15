#!/usr/bin/env python3
"""
直接测试文件验证问题
"""
import sys
sys.path.insert(0, '.')

from pathlib import Path
from app.utils.file import FileUtils
from app.core.config import settings

# 测试文件
test_file = Path("data/uploads/test_video_20260415_160752_6110d2ac_video.mp4")

print("=== 直接测试文件验证 ===")
print(f"测试文件: {test_file}")
print(f"文件是否存在: {test_file.exists()}")

if test_file.exists():
    print(f"文件大小: {test_file.stat().st_size} 字节")
    print(f"文件扩展名: {test_file.suffix}")
    print(f"文件扩展名(小写): {test_file.suffix.lower()}")
    
    # 检查扩展名是否在支持列表中
    ext = test_file.suffix.lower()
    print(f"扩展名 {ext} 在支持列表中: {ext in settings.SUPPORTED_VIDEO_FORMATS}")
    print(f"支持的格式: {settings.SUPPORTED_VIDEO_FORMATS}")
    
    # 检查是否为视频文件
    print("\n调用 is_video_file()...")
    is_video = FileUtils.is_video_file(test_file)
    print(f"is_video_file() 返回: {is_video}")
    
    # 验证视频文件
    print("\n调用 validate_video_file()...")
    is_valid, error_msg = FileUtils.validate_video_file(test_file)
    print(f"validate_video_file() 返回: {is_valid}, 错误信息: {error_msg}")
    
    # 检查MIME类型
    import mimetypes
    mime_type, _ = mimetypes.guess_type(str(test_file))
    print(f"\nMIME类型: {mime_type}")
    
else:
    print("测试文件不存在，创建一个测试文件...")
    # 创建一个测试文件
    test_content = b"fake mp4 content for testing"
    test_file.parent.mkdir(parents=True, exist_ok=True)
    with open(test_file, "wb") as f:
        f.write(test_content)
    print(f"创建了测试文件: {test_file} ({len(test_content)} 字节)")
    
    # 重新测试
    print("\n重新测试...")
    ext = test_file.suffix.lower()
    print(f"扩展名 {ext} 在支持列表中: {ext in settings.SUPPORTED_VIDEO_FORMATS}")
    is_video = FileUtils.is_video_file(test_file)
    print(f"is_video_file() 返回: {is_video}")