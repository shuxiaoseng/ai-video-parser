#!/usr/bin/env python3
"""
快速测试视频帧截取功能
"""
import sys
from pathlib import Path

# 添加当前目录到Python路径
sys.path.insert(0, str(Path(__file__).parent))

print("快速测试视频帧截取功能\n")

# 1. 测试核心功能
try:
    from app.utils.ffmpeg import FFmpegWrapper
    print("✓ FFmpegWrapper 导入成功")
    
    # 检查关键方法
    methods_to_check = [
        'extract_frame_at_time',
        'get_video_info',
        'extract_frames',
        'create_video_thumbnail'
    ]
    
    for method in methods_to_check:
        if hasattr(FFmpegWrapper, method):
            print(f"  ✓ 方法 '{method}' 存在")
        else:
            print(f"  ✗ 方法 '{method}' 缺失")
    
except Exception as e:
    print(f"✗ FFmpegWrapper 导入失败: {e}")

print()

# 2. 测试API端点定义
try:
    from app.api.video import router
    print("✓ 视频API路由导入成功")
    
    # 检查路由数量
    print(f"  路由数量: {len(router.routes)}")
    
    # 列出所有路由
    for i, route in enumerate(router.routes):
        path = getattr(route, 'path', '未知')
        methods = list(getattr(route, 'methods', []))
        name = getattr(route, 'name', '未知')
        print(f"  路由{i+1}: {methods} {path} ({name})")
    
except Exception as e:
    print(f"✗ API路由导入失败: {e}")

print()

# 3. 测试配置
try:
    from app.core.config import settings
    print("✓ 配置导入成功")
    
    # 关键配置
    print(f"  上传目录: {settings.UPLOAD_DIR}")
    print(f"  支持格式: {settings.SUPPORTED_VIDEO_FORMATS}")
    print(f"  最大文件: {settings.MAX_UPLOAD_SIZE} bytes")
    
except Exception as e:
    print(f"✗ 配置导入失败: {e}")

print()

# 4. 演示使用方式
print("使用示例:")
print("1. 启动服务: python run.py")
print("2. 上传视频并截取第2秒的帧:")
print("   curl -X POST http://localhost:8000/api/video/extract-frame \\")
print("        -F 'file=@your_video.mp4' \\")
print("        -F 'timestamp=2.0'")
print("3. 或使用默认参数（第2秒）:")
print("   curl -X POST http://localhost:8000/api/video/extract-frame \\")
print("        -F 'file=@your_video.mp4'")
print()
print("4. 完整视频分析:")
print("   curl -X POST http://localhost:8000/api/video/upload \\")
print("        -F 'file=@your_video.mp4' \\")
print("        -F 'style=marketing' \\")
print("        -F 'target_audience=普通观众'")

print()
print("✓ 快速测试完成！")