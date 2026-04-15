#!/usr/bin/env python3
"""
端到端演示：视频帧截取功能
"""
import sys
import os
from pathlib import Path

# 添加当前目录到Python路径
sys.path.insert(0, str(Path(__file__).parent))

print("=" * 70)
print("AI Video Parser - 端到端演示")
print("=" * 70)

# 检查系统是否安装了ffmpeg
print("\n1. 检查系统依赖...")
try:
    import subprocess
    result = subprocess.run(['which', 'ffmpeg'], capture_output=True, text=True)
    if result.returncode == 0:
        print(f"✓ FFmpeg已安装: {result.stdout.strip()}")
    else:
        print("✗ FFmpeg未安装，视频处理功能将受限")
        print("  请安装FFmpeg:")
        print("    macOS: brew install ffmpeg")
        print("    Ubuntu/Debian: sudo apt-get install ffmpeg")
        print("    Windows: 从官网下载安装")
except Exception as e:
    print(f"✗ 检查FFmpeg失败: {e}")

# 检查Python依赖
print("\n2. 检查Python依赖...")
dependencies = [
    ('fastapi', 'FastAPI框架'),
    ('uvicorn', 'ASGI服务器'),
    ('ffmpeg', 'FFmpeg Python绑定'),
    ('opencv-python', 'OpenCV图像处理'),
    ('pydantic', '数据验证'),
    ('loguru', '日志记录'),
]

for module, description in dependencies:
    try:
        __import__(module.replace('-', '_'))
        print(f"✓ {description} ({module}) 已安装")
    except ImportError:
        print(f"✗ {description} ({module}) 未安装")

# 演示代码功能
print("\n3. 演示代码功能...")

# 演示FFmpeg工具类
try:
    from app.utils.ffmpeg import FFmpegWrapper
    print("✓ FFmpeg工具类加载成功")
    
    # 演示方法
    print("  可用方法:")
    print("    • extract_frame_at_time(video_path, timestamp=2.0) - 截取指定时间点的帧")
    print("    • get_video_info(video_path) - 获取视频信息")
    print("    • extract_frames(video_path, interval=1.0) - 按间隔提取多帧")
    print("    • create_video_thumbnail(video_path) - 创建视频缩略图")
    
except Exception as e:
    print(f"✗ FFmpeg工具类加载失败: {e}")

# 演示文件工具类
try:
    from app.utils.file import FileUtils
    print("\n✓ 文件工具类加载成功")
    
    # 演示方法
    print("  可用方法:")
    print("    • is_video_file(file_path) - 检查是否为视频文件")
    print("    • validate_video_file(file_path) - 验证视频文件")
    print("    • save_uploaded_file(upload_file, destination) - 保存上传的文件")
    print("    • generate_unique_filename(original_filename) - 生成唯一文件名")
    
except Exception as e:
    print(f"✗ 文件工具类加载失败: {e}")

# 演示配置
try:
    from app.core.config import settings
    print("\n✓ 配置加载成功")
    
    print(f"  上传目录: {settings.UPLOAD_DIR}")
    print(f"  支持格式: {', '.join(settings.SUPPORTED_VIDEO_FORMATS)}")
    print(f"  最大文件大小: {settings.MAX_UPLOAD_SIZE // (1024*1024)}MB")
    print(f"  帧提取间隔: {settings.FRAME_EXTRACT_INTERVAL}秒")
    print(f"  最大帧数: {settings.MAX_FRAMES}")
    
except Exception as e:
    print(f"✗ 配置加载失败: {e}")

# 创建示例目录结构
print("\n4. 创建目录结构...")
try:
    # 确保目录存在
    from app.core.config import settings
    
    directories = [
        settings.UPLOAD_DIR,
        settings.FRAME_DIR,
        settings.UPLOAD_DIR / "thumbnails",
        Path("logs")
    ]
    
    for directory in directories:
        directory.mkdir(parents=True, exist_ok=True)
        print(f"✓ 目录已创建/存在: {directory}")
    
except Exception as e:
    print(f"✗ 创建目录失败: {e}")

# 演示API使用
print("\n5. API端点演示:")
print("""
  主要API端点:
  
  A. 截取视频帧 (快速功能):
    POST /api/video/extract-frame
    参数:
      - file: 视频文件 (必需)
      - timestamp: 时间点，单位秒 (可选，默认2.0)
    
    示例curl命令:
      curl -X POST http://localhost:8000/api/video/extract-frame \\
           -F "file=@your_video.mp4" \\
           -F "timestamp=2.0"
  
  B. 完整视频分析 (高级功能):
    POST /api/video/upload
    参数:
      - file: 视频文件 (必需)
      - style: 文案风格 (可选: marketing, educational, entertainment, news, documentary, social_media)
      - target_audience: 目标受众 (可选)
    
    示例curl命令:
      curl -X POST http://localhost:8000/api/video/upload \\
           -F "file=@your_video.mp4" \\
           -F "style=marketing" \\
           -F "target_audience=普通观众"
  
  C. 获取任务结果:
    GET /api/video/result/{task_id}
    
    示例curl命令:
      curl http://localhost:8000/api/video/result/任务ID
""")

# 启动说明
print("\n6. 启动说明:")
print("""
  启动服务:
  
  方法A (推荐):
    python run.py
    
    或直接运行:
    ./run.py
    
  方法B (直接):
    uvicorn main:app --reload --host 0.0.0.0 --port 8000
  
  方法C (生产环境):
    uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
  
  服务启动后访问:
    • 服务地址: http://localhost:8000
    • API文档: http://localhost:8000/docs
    • 健康检查: http://localhost:8000/health
""")

# 测试脚本说明
print("\n7. 测试脚本:")
print("""
  可用测试脚本:
  
  • demo_extract_frame.py - 完整演示视频帧截取
  • test_extract_frame.py - 单元测试
  • test_api.py - API集成测试
  
  运行演示:
    python demo_extract_frame.py
""")

# 文件结构
print("\n8. 项目结构:")
print("""
  ai-video-parser/
  ├── app/                    # 应用代码
  │   ├── api/              # API接口
  │   ├── core/             # 核心配置
  │   ├── models/           # 数据模型
  │   ├── services/         # 业务服务
  │   └── utils/            # 工具类
  ├── data/                  # 数据存储
  │   ├── uploads/          # 上传文件
  │   │   └── thumbnails/   # 截取的图片
  │   └── frames/           # 提取的帧
  ├── logs/                  # 日志文件
  ├── main.py               # 应用入口
  ├── requirements.txt      # 依赖列表
  ├── run.py               # 启动脚本
  └── README.md            # 项目文档
""")

print("\n" + "=" * 70)
print("演示完成！下一步:")
print("1. 启动服务: python run.py")
print("2. 打开浏览器访问: http://localhost:8000/docs")
print("3. 上传视频测试帧截取功能")
print("=" * 70)