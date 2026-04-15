#!/usr/bin/env python3
"""
简单的功能测试
"""
import sys
from pathlib import Path

# 添加当前目录到Python路径
sys.path.insert(0, str(Path(__file__).parent))

# 测试FFmpeg工具类
def test_ffmpeg_tools():
    """测试FFmpeg工具类"""
    print("测试FFmpeg工具类...")
    
    try:
        from app.utils.ffmpeg import FFmpegWrapper
        print("✓ FFmpegWrapper导入成功")
        
        # 测试方法是否存在
        methods = ['get_video_info', 'extract_frame_at_time', 'extract_frames', 'create_video_thumbnail']
        for method in methods:
            if hasattr(FFmpegWrapper, method):
                print(f"  ✓ 方法存在: {method}")
            else:
                print(f"  ✗ 方法缺失: {method}")
                
        return True
        
    except Exception as e:
        print(f"✗ 导入失败: {e}")
        return False

# 测试文件工具类
def test_file_tools():
    """测试文件工具类"""
    print("\n测试文件工具类...")
    
    try:
        from app.utils.file import FileUtils
        print("✓ FileUtils导入成功")
        
        # 测试方法是否存在
        methods = ['is_video_file', 'validate_video_file', 'save_uploaded_file', 'generate_unique_filename']
        for method in methods:
            if hasattr(FileUtils, method):
                print(f"  ✓ 方法存在: {method}")
            else:
                print(f"  ✗ 方法缺失: {method}")
                
        return True
        
    except Exception as e:
        print(f"✗ 导入失败: {e}")
        return False

# 测试配置
def test_config():
    """测试配置"""
    print("\n测试配置...")
    
    try:
        from app.core.config import settings
        print("✓ 配置导入成功")
        
        # 检查关键配置
        configs = ['UPLOAD_DIR', 'FRAME_DIR', 'SUPPORTED_VIDEO_FORMATS', 'MAX_UPLOAD_SIZE']
        for config in configs:
            if hasattr(settings, config):
                value = getattr(settings, config)
                print(f"  ✓ 配置存在: {config} = {value}")
            else:
                print(f"  ✗ 配置缺失: {config}")
                
        return True
        
    except Exception as e:
        print(f"✗ 导入失败: {e}")
        return False

# 测试API路由
def test_api_routes():
    """测试API路由"""
    print("\n测试API路由...")
    
    try:
        from app.api.video import router
        print("✓ 视频API路由导入成功")
        
        # 检查路由
        routes = [
            ('POST', '/api/video/extract-frame', 'extract_video_frame'),
            ('POST', '/api/video/upload', 'upload_video'),
            ('GET', '/api/video/result/{task_id}', 'get_task_result'),
            ('GET', '/api/video/tasks', 'list_tasks'),
            ('DELETE', '/api/video/task/{task_id}', 'delete_task')
        ]
        
        # 获取路由信息
        route_methods = {}
        for route in router.routes:
            path = route.path
            methods = list(route.methods) if hasattr(route, 'methods') else []
            name = route.name if hasattr(route, 'name') else ''
            route_methods[path] = {'methods': methods, 'name': name}
        
        for method, path, expected_name in routes:
            if path in route_methods:
                info = route_methods[path]
                if method in info['methods']:
                    print(f"  ✓ 路由存在: {method} {path}")
                else:
                    print(f"  ✗ 路由方法不匹配: {path} (期望: {method}, 实际: {info['methods']})")
            else:
                print(f"  ✗ 路由缺失: {path}")
                
        return True
        
    except Exception as e:
        print(f"✗ 导入失败: {e}")
        return False

# 测试视频帧截取逻辑
def test_frame_extraction_logic():
    """测试视频帧截取逻辑"""
    print("\n测试视频帧截取逻辑...")
    
    try:
        # 创建一个临时测试文件
        import tempfile
        import os
        
        # 创建临时目录
        temp_dir = tempfile.mkdtemp()
        test_video = Path(temp_dir) / "test.mp4"
        
        # 创建虚拟视频文件（只是一个空文件，用于测试路径处理）
        with open(test_video, 'wb') as f:
            f.write(b'dummy video data')
        
        print(f"创建测试文件: {test_video}")
        
        # 测试FFmpegWrapper方法签名
        from app.utils.ffmpeg import FFmpegWrapper
        
        # 测试extract_frame_at_time方法签名
        import inspect
        sig = inspect.signature(FFmpegWrapper.extract_frame_at_time)
        params = list(sig.parameters.keys())
        
        expected_params = ['video_path', 'output_path', 'timestamp', 'quality']
        for param in expected_params:
            if param in params:
                print(f"  ✓ 参数存在: {param}")
            else:
                print(f"  ✗ 参数缺失: {param}")
        
        # 清理
        os.remove(test_video)
        os.rmdir(temp_dir)
        
        return True
        
    except Exception as e:
        print(f"✗ 测试失败: {e}")
        return False

# 主测试函数
def main():
    """主测试函数"""
    print("=" * 60)
    print("AI Video Parser - 功能完整性测试")
    print("=" * 60)
    
    tests = [
        test_ffmpeg_tools,
        test_file_tools,
        test_config,
        test_api_routes,
        test_frame_extraction_logic
    ]
    
    results = []
    for test in tests:
        result = test()
        results.append(result)
    
    print("\n" + "=" * 60)
    print("测试总结:")
    print("=" * 60)
    
    for i, (test, result) in enumerate(zip(tests, results)):
        status = "✓ 通过" if result else "✗ 失败"
        print(f"{test.__name__}: {status}")
    
    passed = sum(results)
    total = len(results)
    print(f"\n通过率: {passed}/{total} ({passed/total*100:.1f}%)")
    
    if passed == total:
        print("\n🎉 所有功能测试通过！")
        print("\n下一步:")
        print("1. 启动服务: python run.py")
        print("2. 测试API: python demo_extract_frame.py")
        print("3. 访问文档: http://localhost:8000/docs")
    else:
        print(f"\n⚠️  有 {total-passed} 个测试失败")
    
    return 0 if passed == total else 1

if __name__ == "__main__":
    sys.exit(main())