#!/usr/bin/env python3
"""
模拟前端工作流程测试
"""
import requests
import json
from pathlib import Path

BASE_URL = "http://127.0.0.1:8999"

# 创建测试视频
def create_test_video():
    test_video_path = Path("frontend_test_video.mp4")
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
            
            # 添加文本
            text = f"Frontend Test Frame {i+1}"
            cv2.putText(frame, text, (50, 240), 
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            
            out.write(frame)
        
        out.release()
        print(f"测试视频已创建: {test_video_path}, 大小: {test_video_path.stat().st_size} bytes")
        return test_video_path
        
    except Exception as e:
        print(f"创建测试视频失败: {e}")
        return None

# 模拟前端调用extract-frames API
def simulate_frontend_call():
    print("\n模拟前端调用/extract-frames API...")
    
    video_path = create_test_video()
    if not video_path:
        print("无法创建测试视频，跳过测试")
        return False
    
    try:
        # 模拟前端FormData
        with open(video_path, 'rb') as f:
            files = {'file': (video_path.name, f, 'video/mp4')}
            data = {
                'frame_interval': '1.0',
                'max_frames': '10',
                'specific_times': ''  # 空字符串，使用固定间隔
            }
            
            print(f"发送请求到: {BASE_URL}/api/video/extract-frames")
            print(f"文件: {video_path.name}")
            print(f"参数: frame_interval={data['frame_interval']}, max_frames={data['max_frames']}")
            
            response = requests.post(
                f"{BASE_URL}/api/video/extract-frames",
                files=files,
                data=data
            )
            
        print(f"\n响应状态码: {response.status_code}")
        print(f"响应头: {dict(response.headers)}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"\n成功: {result.get('success', False)}")
            print(f"消息: {result.get('message', 'N/A')}")
            print(f"提取帧数: {result.get('total_frames', 0)}")
            
            if 'frames' in result:
                print(f"\n提取的帧信息:")
                for i, frame in enumerate(result['frames'][:3]):  # 只显示前3个
                    print(f"  帧{i+1}: 时间{frame.get('timestamp', 'N/A')}s, 文件{frame.get('filename', 'N/A')}")
                if len(result['frames']) > 3:
                    print(f"  ... 和另外 {len(result['frames']) - 3} 个帧")
            
            # 检查帧图片URL是否可以访问
            if 'frames' in result and len(result['frames']) > 0:
                print(f"\n测试帧图片URL访问...")
                frame = result['frames'][0]
                if 'url' in frame:
                    image_url = f"{BASE_URL}{frame['url']}"
                    print(f"尝试访问: {image_url}")
                    try:
                        image_response = requests.get(image_url, timeout=10)
                        print(f"图片访问状态码: {image_response.status_code}")
                        print(f"图片大小: {len(image_response.content)} bytes")
                    except Exception as e:
                        print(f"图片访问失败: {e}")
            
            return True
        else:
            print(f"\n错误响应: {response.text[:500]}")
            try:
                error_json = response.json()
                print(f"错误详情: {error_json}")
            except:
                pass
            return False
            
    except Exception as e:
        print(f"\n请求失败: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        # 清理测试文件
        if video_path.exists():
            video_path.unlink(missing_ok=True)

# 测试特定时间点
def test_specific_times():
    print("\n测试特定时间点提取...")
    
    video_path = create_test_video()
    if not video_path:
        print("无法创建测试视频，跳过测试")
        return False
    
    try:
        with open(video_path, 'rb') as f:
            files = {'file': (video_path.name, f, 'video/mp4')}
            data = {
                'specific_times': '0.5,1.5,2.5,3.5,4.5'
            }
            
            response = requests.post(
                f"{BASE_URL}/api/video/extract-frames",
                files=files,
                data=data
            )
            
        print(f"状态码: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"成功: {result.get('success', False)}")
            print(f"消息: {result.get('message', 'N/A')}")
            return True
        else:
            print(f"错误: {response.text}")
            return False
            
    except Exception as e:
        print(f"测试失败: {e}")
        return False
    finally:
        if video_path.exists():
            video_path.unlink(missing_ok=True)

def main():
    print("=== 模拟前端工作流程测试 ===")
    
    # 检查服务是否运行
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        if response.status_code != 200:
            print("服务未运行，请先启动服务")
            return 1
        print("服务状态: 运行中")
    except Exception as e:
        print(f"服务未运行: {e}")
        return 1
    
    # 运行测试
    test1 = simulate_frontend_call()
    test2 = test_specific_times()
    
    print("\n" + "=" * 50)
    print("测试总结:")
    print(f"模拟前端调用: {'✓ 通过' if test1 else '✗ 失败'}")
    print(f"特定时间点提取: {'✓ 通过' if test2 else '✗ 失败'}")
    
    return 0

if __name__ == "__main__":
    import sys
    sys.exit(main())