#!/usr/bin/env python3
"""
简单最终测试
"""
import requests
import time
import os

# 创建一个最小的有效MP4文件
def create_test_mp4(filename):
    # 这是一个有效的MP4文件头（ftyp box）
    # 实际应用中应该使用真实的视频文件，这里为了测试创建一个最小结构
    data = b'\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom\x00\x00\x02\x00'
    with open(filename, 'wb') as f:
        f.write(data)
    return len(data)

# 测试
print("=== 简单测试 ===")

# 1. 首先检查服务器是否运行
print("1. 检查服务器...")
try:
    resp = requests.get("http://127.0.0.1:8999/health", timeout=3)
    print(f"   服务器状态: {resp.status_code}")
except:
    print("   服务器未运行，请先启动服务器:")
    print("   cd /Users/fanqie/PycharmProjects/PythonProject/ai-video-parser")
    print("   python3 main.py")
    exit(1)

# 2. 创建测试文件
test_file = "test_simple.mp4"
size = create_test_mp4(test_file)
print(f"2. 创建测试文件: {test_file} ({size} 字节)")

# 3. 测试接口
try:
    print("3. 测试 /api/video/extract-frames 接口...")
    
    with open(test_file, 'rb') as f:
        files = {'file': (test_file, f, 'video/mp4')}
        data = {'frame_interval': '1', 'max_frames': '2'}
        
        start = time.time()
        resp = requests.post(
            "http://127.0.0.1:8999/api/video/extract-frames",
            files=files,
            data=data,
            timeout=30
        )
        elapsed = time.time() - start
        
        print(f"   响应时间: {elapsed:.2f}秒")
        print(f"   状态码: {resp.status_code}")
        
        if resp.status_code == 200:
            result = resp.json()
            print(f"   ✓ 成功! 提取了 {result.get('total_frames', 0)} 帧")
            print(f"   视频时长: {result.get('video_info', {}).get('duration', 'N/A')}秒")
            print("\n=== 测试通过 ===")
        elif resp.status_code == 400:
            print(f"   ✗ 400错误: {resp.text}")
            print("\n可能的原因:")
            print("1. 文件不是有效的视频文件（我们创建的是最小MP4文件头）")
            print("2. 接口验证逻辑有问题")
            print("\n建议使用真实的视频文件测试。")
        else:
            print(f"   ✗ 错误: {resp.text[:100]}")
            
except Exception as e:
    print(f"   请求异常: {e}")

finally:
    # 清理
    if os.path.exists(test_file):
        os.remove(test_file)
        print(f"4. 清理测试文件: {test_file}")