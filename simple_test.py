#!/usr/bin/env python3
"""
简单测试脚本
"""
import requests
import os

# 服务器地址
BASE_URL = "http://127.0.0.1:8999"

# 创建一个小的测试视频文件（实际上是一个文本文件，用于测试文件上传）
TEST_FILE_CONTENT = b"fake video content for testing"
TEST_FILE_NAME = "test_video.mp4"

def test_simple():
    print("=== 简单测试 ===")
    
    # 1. 检查服务是否运行
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        print(f"服务健康检查: {response.status_code} - {response.json()}")
    except Exception as e:
        print(f"服务未运行: {e}")
        return
    
    # 2. 测试上传文件
    print("\n测试上传文件...")
    
    # 创建临时测试文件
    with open(TEST_FILE_NAME, "wb") as f:
        f.write(TEST_FILE_CONTENT)
    
    try:
        with open(TEST_FILE_NAME, "rb") as f:
            files = {
                'file': (TEST_FILE_NAME, f, 'video/mp4')
            }
            data = {
                'frame_interval': '1',
                'max_frames': '16'
            }
            
            print(f"发送请求到: {BASE_URL}/api/video/extract-frames")
            response = requests.post(
                f"{BASE_URL}/api/video/extract-frames",
                files=files,
                data=data,
                timeout=30
            )
            
            print(f"状态码: {response.status_code}")
            if response.status_code != 200:
                print(f"错误响应: {response.text[:500]}")
            else:
                print("成功!")
                result = response.json()
                print(f"提取了 {result.get('total_frames', 0)} 帧")
                
    except Exception as e:
        print(f"请求异常: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        # 清理临时文件
        if os.path.exists(TEST_FILE_NAME):
            os.remove(TEST_FILE_NAME)
    
    # 3. 测试已上传文件列表
    print("\n测试已上传文件列表...")
    try:
        response = requests.get(f"{BASE_URL}/api/video/uploaded-files", timeout=10)
        print(f"状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"找到 {data.get('count', 0)} 个文件")
            for file_info in data.get('files', [])[:3]:  # 只显示前3个
                print(f"  - {file_info['filename']} ({file_info['size']} 字节)")
        else:
            print(f"错误: {response.text}")
    except Exception as e:
        print(f"请求异常: {e}")

if __name__ == "__main__":
    test_simple()