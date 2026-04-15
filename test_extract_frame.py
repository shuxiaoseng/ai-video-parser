#!/usr/bin/env python3
"""
测试视频帧截取功能
"""
import requests
import time
import os
from pathlib import Path

BASE_URL = "http://localhost:8000"

def create_test_video():
    """创建一个简单的测试视频"""
    test_video_path = Path("test_video.mp4")
    
    if test_video_path.exists():
        return test_video_path
    
    print("创建测试视频...")
    try:
        import cv2
        import numpy as np
        
        # 创建一个简单的测试视频
        fps = 30
        duration = 5  # 5秒
        width, height = 640, 480
        
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(str(test_video_path), fourcc, fps, (width, height))
        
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
            
            out.write(frame)
        
        out.release()
        print(f"测试视频已创建: {test_video_path}")
        return test_video_path
        
    except Exception as e:
        print(f"创建测试视频失败: {e}")
        print("请确保OpenCV已安装: pip install opencv-python")
        return None

def test_extract_frame():
    """测试截取视频帧API"""
    print("\n测试视频帧截取功能...")
    
    # 创建测试视频
    video_path = create_test_video()
    if not video_path:
        print("无法创建测试视频，跳过测试")
        return False
    
    # 测试不同时间点
    test_timestamps = [0.0, 1.0, 2.0, 3.0, 4.0]
    
    for timestamp in test_timestamps:
        try:
            print(f"\n测试截取第 {timestamp} 秒的帧...")
            
            with open(video_path, 'rb') as f:
                files = {'file': (video_path.name, f, 'video/mp4')}
                data = {'timestamp': timestamp}
                
                response = requests.post(
                    f"{BASE_URL}/api/video/extract-frame",
                    files=files,
                    data=data,
                    timeout=30
                )
            
            print(f"状态码: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                
                if result.get('success'):
                    data = result['data']
                    video_info = data['video_info']
                    frame_info = data['frame_info']
                    
                    print(f"✓ 截取成功")
                    print(f"  视频信息: {video_info['filename']} ({video_info['duration']:.1f}s)")
                    print(f"  帧信息: 第{frame_info['timestamp']}秒, 尺寸: {frame_info['width']}x{frame_info['height']}")
                    print(f"  图片URL: {frame_info['image_url']}")
                    
                    # 尝试访问图片
                    image_url = f"{BASE_URL}{frame_info['image_url']}"
                    img_response = requests.get(image_url)
                    if img_response.status_code == 200:
                        print(f"  图片可访问: 大小 {len(img_response.content)} 字节")
                    else:
                        print(f"  图片访问失败: {img_response.status_code}")
                    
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
        
        # 等待一下，避免请求过快
        time.sleep(1)
    
    return True

def test_extract_frame_default():
    """测试默认参数（第2秒）"""
    print("\n测试默认参数（第2秒）...")
    
    video_path = create_test_video()
    if not video_path:
        return False
    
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
                return True
            else:
                print(f"✗ 默认截取失败: {result.get('message', '未知错误')}")
                return False
        else:
            print(f"✗ 请求失败: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"✗ 测试失败: {e}")
        return False

def main():
    """主测试函数"""
    print("=== 视频帧截取功能测试 ===")
    
    # 等待服务启动
    print("等待服务启动...")
    for i in range(10):
        try:
            response = requests.get(f"{BASE_URL}/health", timeout=1)
            if response.status_code == 200:
                print("服务已启动")
                break
        except:
            pass
        
        if i < 9:
            time.sleep(1)
    else:
        print("服务启动超时，请确保服务正在运行")
        print("运行命令: python run.py")
        return 1
    
    # 运行测试
    tests = [
        test_extract_frame_default,
        test_extract_frame
    ]
    
    results = []
    for test in tests:
        result = test()
        results.append(result)
        time.sleep(1)  # 等待间隔
    
    # 清理测试文件
    test_video = Path("test_video.mp4")
    if test_video.exists():
        test_video.unlink(missing_ok=True)
        print(f"\n清理测试文件: {test_video}")
    
    # 输出总结
    print("\n" + "=" * 40)
    print("测试总结:")
    for i, (test, result) in enumerate(zip(tests, results)):
        status = "✓ 通过" if result else "✗ 失败"
        print(f"{test.__name__}: {status}")
    
    passed = sum(results)
    total = len(results)
    print(f"\n通过率: {passed}/{total} ({passed/total*100:.1f}%)")
    
    return 0 if passed == total else 1


if __name__ == "__main__":
    import sys
    sys.exit(main())