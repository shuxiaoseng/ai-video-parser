#!/usr/bin/env python3
"""
使用真实视频文件测试
"""
import requests
import os
import sys

# 服务器地址
BASE_URL = "http://127.0.0.1:8999"

# 查找真实的视频文件
def find_video_file():
    """查找视频文件"""
    # 检查上传目录
    upload_dir = "data/uploads"
    if os.path.exists(upload_dir):
        for file in os.listdir(upload_dir):
            if file.endswith('.mp4'):
                filepath = os.path.join(upload_dir, file)
                if os.path.isfile(filepath):
                    print(f"找到视频文件: {filepath} ({os.path.getsize(filepath)} 字节)")
                    return filepath
    
    # 检查项目根目录
    for file in os.listdir('.'):
        if file.endswith('.mp4'):
            filepath = os.path.join('.', file)
            if os.path.isfile(filepath):
                print(f"找到视频文件: {filepath} ({os.path.getsize(filepath)} 字节)")
                return filepath
    
    return None


def test_with_real_video():
    print("=== 使用真实视频文件测试 ===")
    
    # 1. 检查服务是否运行
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        print(f"服务健康检查: {response.status_code} - {response.json()}")
    except Exception as e:
        print(f"服务未运行: {e}")
        return
    
    # 2. 查找视频文件
    video_file = find_video_file()
    if not video_file:
        print("未找到视频文件，请先上传一个视频文件")
        return
    
    # 3. 测试上传文件
    print(f"\n使用视频文件测试: {video_file}")
    
    try:
        with open(video_file, "rb") as f:
            filename = os.path.basename(video_file)
            files = {
                'file': (filename, f, 'video/mp4')
            }
            data = {
                'frame_interval': '1',
                'max_frames': '2'  # 只提取2帧以加快测试
            }
            
            print(f"发送请求到: {BASE_URL}/api/video/extract-frames")
            print(f"参数: frame_interval=1, max_frames=2")
            
            response = requests.post(
                f"{BASE_URL}/api/video/extract-frames",
                files=files,
                data=data,
                timeout=60  # 给更多时间处理
            )
            
            print(f"状态码: {response.status_code}")
            if response.status_code != 200:
                print(f"错误响应: {response.text}")
                
                # 检查日志
                log_file = "logs/app.log"
                if os.path.exists(log_file):
                    print(f"\n检查日志文件最后20行:")
                    with open(log_file, 'r') as log:
                        lines = log.readlines()
                        for line in lines[-20:]:
                            print(line.strip())
            else:
                print("成功!")
                result = response.json()
                print(f"提取了 {result.get('total_frames', 0)} 帧")
                print(f"视频信息: {result.get('video_info', {})}")
                
    except Exception as e:
        print(f"请求异常: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_with_real_video()