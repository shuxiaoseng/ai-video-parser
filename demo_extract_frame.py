#!/usr/bin/env python3
"""
演示视频帧截取功能
"""
import requests
import time
import json
from pathlib import Path

# 服务地址
BASE_URL = "http://localhost:8000"

# 创建测试视频（如果没有）
def ensure_test_video():
    """确保测试视频存在"""
    test_video = Path("demo_video.mp4")
    
    if test_video.exists():
        print(f"测试视频已存在: {test_video}")
        return test_video
    
    print("创建测试视频...")
    try:
        import cv2
        import numpy as np
        
        # 创建一个简单的测试视频
        fps = 30
        duration = 10  # 10秒
        width, height = 640, 480
        
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(str(test_video), fourcc, fps, (width, height))
        
        print(f"创建 {duration} 秒视频，分辨率: {width}x{height}, FPS: {fps}")
        
        for i in range(fps * duration):
            # 创建渐变背景
            frame = np.zeros((height, width, 3), dtype=np.uint8)
            
            # 添加颜色渐变
            color_value = int(255 * (i / (fps * duration)))
            frame[:, :, 0] = color_value  # 蓝色通道
            frame[:, :, 2] = 255 - color_value  # 红色通道
            
            # 添加文本显示时间
            current_time = i / fps
            text = f"Time: {current_time:.1f}s"
            cv2.putText(frame, text, (50, 240), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            
            # 在第2秒添加特殊标记
            if 1.9 <= current_time <= 2.1:
                cv2.circle(frame, (320, 240), 50, (0, 255, 0), 5)
                cv2.putText(frame, "2.0s", (300, 250), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            
            # 在第5秒添加特殊标记
            if 4.9 <= current_time <= 5.1:
                cv2.rectangle(frame, (200, 180), (440, 300), (255, 255, 0), 5)
                cv2.putText(frame, "5.0s", (300, 150), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 0), 2)
            
            # 在第8秒添加特殊标记
            if 7.9 <= current_time <= 8.1:
                cv2.line(frame, (100, 100), (540, 380), (255, 0, 255), 5)
                cv2.putText(frame, "8.0s", (300, 400), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 255), 2)
            
            out.write(frame)
            
            # 显示进度
            if i % (fps * 2) == 0:  # 每2秒显示一次进度
                print(f"  进度: {current_time:.1f}/{duration}秒")
        
        out.release()
        print(f"✓ 测试视频创建完成: {test_video}")
        return test_video
        
    except ImportError:
        print("✗ 需要OpenCV创建测试视频")
        print("请安装: pip install opencv-python")
        return None
    except Exception as e:
        print(f"✗ 创建测试视频失败: {e}")
        return None

# 等待服务启动
def wait_for_service():
    """等待服务启动"""
    print("等待服务启动...")
    
    for i in range(20):  # 最多等待20秒
        try:
            response = requests.get(f"{BASE_URL}/health", timeout=2)
            if response.status_code == 200:
                print("✓ 服务已启动")
                return True
        except:
            pass
        
        if i < 19:
            print(f"  ... 等待中 ({i+1}/20)")
            time.sleep(1)
    
    print("✗ 服务启动超时")
    return False

# 测试截取帧
def test_extract_frame(video_path, timestamp=2.0):
    """测试截取指定时间点的帧"""
    print(f"\n截取第 {timestamp} 秒的帧...")
    
    try:
        with open(video_path, 'rb') as f:
            files = {'file': (video_path.name, f, 'video/mp4')}
            data = {'timestamp': timestamp}
            
            print(f"  上传视频: {video_path.name}")
            response = requests.post(
                f"{BASE_URL}/api/video/extract-frame",
                files=files,
                data=data,
                timeout=30
            )
        
        if response.status_code == 200:
            result = response.json()
            
            if result.get('success'):
                data = result['data']
                video_info = data['video_info']
                frame_info = data['frame_info']
                
                print(f"✓ 截取成功")
                print(f"  视频信息:")
                print(f"    文件名: {video_info['filename']}")
                print(f"    时长: {video_info['duration']:.1f}秒")
                print(f"    分辨率: {video_info['width']}x{video_info['height']}")
                print(f"  帧信息:")
                print(f"    时间点: 第{frame_info['timestamp']}秒")
                print(f"    图片尺寸: {frame_info['width']}x{frame_info['height']}")
                print(f"    文件大小: {frame_info['file_size']} 字节")
                print(f"    图片URL: {BASE_URL}{frame_info['image_url']}")
                
                # 保存结果到文件
                result_file = Path(f"result_{timestamp}s.json")
                with open(result_file, 'w', encoding='utf-8') as f:
                    json.dump(result, f, ensure_ascii=False, indent=2)
                print(f"  结果已保存到: {result_file}")
                
                return True
            else:
                print(f"✗ 截取失败: {result.get('message', '未知错误')}")
                return False
        else:
            print(f"✗ 请求失败: {response.status_code}")
            print(f"响应内容: {response.text[:200]}")
            return False
            
    except Exception as e:
        print(f"✗ 测试失败: {e}")
        return False

# 演示主函数
def main():
    """演示主函数"""
    print("=" * 60)
    print("AI Video Parser - 视频帧截取功能演示")
    print("=" * 60)
    
    # 1. 准备测试视频
    print("\n1. 准备测试视频")
    video_path = ensure_test_video()
    if not video_path:
        return 1
    
    # 2. 启动服务（如果未运行）
    print("\n2. 检查服务状态")
    if not wait_for_service():
        print("\n请先启动服务:")
        print("  python run.py")
        print("  或")
        print("  uvicorn main:app --reload --host 0.0.0.0 --port 8000")
        return 1
    
    # 3. 测试截取不同时间点的帧
    print("\n3. 测试截取视频帧")
    
    test_points = [0.0, 2.0, 5.0, 8.0, 9.5]
    results = []
    
    for timestamp in test_points:
        success = test_extract_frame(video_path, timestamp)
        results.append(success)
        time.sleep(1)  # 等待间隔
    
    # 4. 测试默认参数（第2秒）
    print("\n4. 测试默认参数（第2秒）")
    try:
        with open(video_path, 'rb') as f:
            files = {'file': (video_path.name, f, 'video/mp4')}
            
            response = requests.post(
                f"{BASE_URL}/api/video/extract-frame",
                files=files,
                timeout=30
            )
        
        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                timestamp = result['data']['frame_info']['timestamp']
                print(f"✓ 默认截取第 {timestamp} 秒成功")
                results.append(True)
            else:
                print(f"✗ 默认截取失败")
                results.append(False)
        else:
            print(f"✗ 请求失败: {response.status_code}")
            results.append(False)
            
    except Exception as e:
        print(f"✗ 测试失败: {e}")
        results.append(False)
    
    # 5. 显示总结
    print("\n" + "=" * 60)
    print("演示总结:")
    print("=" * 60)
    
    passed = sum(results)
    total = len(results)
    
    print(f"测试总数: {total}")
    print(f"通过数: {passed}")
    print(f"通过率: {passed/total*100:.1f}%")
    
    if passed == total:
        print("\n🎉 所有测试通过！")
    else:
        print(f"\n⚠️  有 {total-passed} 个测试失败")
    
    # 6. 显示使用说明
    print("\n使用说明:")
    print("1. 服务地址: http://localhost:8000")
    print("2. API文档: http://localhost:8000/docs")
    print("3. 测试视频: demo_video.mp4")
    print("4. 截取的图片保存在: data/uploads/thumbnails/")
    
    # 7. 清理
    print("\n清理测试文件...")
    for result_file in Path(".").glob("result_*.json"):
        result_file.unlink(missing_ok=True)
        print(f"  删除: {result_file}")
    
    # 可选：删除测试视频
    keep_video = input("\n是否保留测试视频？(y/n, 默认y): ").strip().lower()
    if keep_video == 'n':
        video_path.unlink(missing_ok=True)
        print(f"  删除测试视频: {video_path}")
    else:
        print(f"  保留测试视频: {video_path}")
    
    print("\n演示完成！")
    return 0 if passed == total else 1

if __name__ == "__main__":
    import sys
    sys.exit(main())