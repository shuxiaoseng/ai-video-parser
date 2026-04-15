#!/usr/bin/env python3
"""
启动服务器并运行测试
"""
import subprocess
import sys
import time
import requests
import os

# 服务器配置
HOST = "127.0.0.1"
PORT = 8999
BASE_URL = f"http://{HOST}:{PORT}"

# 导入测试函数
from final_test import create_minimal_mp4

def wait_for_server(timeout=30):
    """等待服务器启动"""
    print(f"等待服务器启动 (http://{HOST}:{PORT})...")
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        try:
            response = requests.get(f"{BASE_URL}/health", timeout=2)
            if response.status_code == 200:
                print(f"服务器已启动! (响应时间: {time.time() - start_time:.1f}秒)")
                return True
        except:
            pass
        time.sleep(1)
    
    print(f"服务器启动超时 ({timeout}秒)")
    return False

def run_test():
    """运行测试"""
    # 创建一个有效的MP4测试文件
    test_file = "test_valid_video.mp4"
    file_size = create_minimal_mp4(test_file)
    print(f"创建测试文件: {test_file} ({file_size} 字节)")
    
    try:
        # 测试上传文件并提取帧
        print(f"\n测试上传文件并提取帧...")
        
        with open(test_file, "rb") as f:
            files = {
                'file': (test_file, f, 'video/mp4')
            }
            data = {
                'frame_interval': '1',
                'max_frames': '2'
            }
            
            print(f"发送请求到: {BASE_URL}/api/video/extract-frames")
            start_time = time.time()
            
            response = requests.post(
                f"{BASE_URL}/api/video/extract-frames",
                files=files,
                data=data,
                timeout=30
            )
            
            elapsed_time = time.time() - start_time
            print(f"响应时间: {elapsed_time:.2f}秒")
            print(f"状态码: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                print(f"✓ 成功! 提取了 {result.get('total_frames', 0)} 帧")
                print(f"视频信息: 时长={result.get('video_info', {}).get('duration', 'N/A')}秒")
                return True
            elif response.status_code == 400:
                print(f"✗ 400错误: {response.text}")
                
                # 检查日志
                log_file = "logs/app.log"
                if os.path.exists(log_file):
                    print(f"\n检查日志文件最后10行:")
                    with open(log_file, 'r') as log:
                        lines = log.readlines()
                        for line in lines[-10:]:
                            if 'ERROR' in line or 'extract' in line.lower():
                                print(line.strip())
                return False
            else:
                print(f"✗ 错误 ({response.status_code}): {response.text[:200]}")
                return False
                
    except Exception as e:
        print(f"✗ 请求异常: {e}")
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        # 清理临时文件
        if os.path.exists(test_file):
            os.remove(test_file)
            print(f"清理临时文件: {test_file}")

if __name__ == "__main__":
    # 启动服务器
    print("启动服务器...")
    server_process = subprocess.Popen(
        [sys.executable, '-m', 'uvicorn', 'main:app', 
         '--host', HOST, 
         '--port', str(PORT),
         '--reload', 'false'],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    
    try:
        # 等待服务器启动
        if not wait_for_server():
            print("服务器启动失败")
            server_process.terminate()
            sys.exit(1)
        
        # 运行测试
        print("\n" + "="*50)
        success = run_test()
        print("="*50)
        
        if success:
            print("\n✓ 测试通过!")
            print("接口现在应该可以正常工作了。")
        else:
            print("\n✗ 测试失败")
            
    finally:
        # 停止服务器
        print("\n停止服务器...")
        server_process.terminate()
        stdout, stderr = server_process.communicate(timeout=5)
        
        # 打印服务器输出（如果有错误）
        if stderr:
            print("\n服务器错误输出:")
            print(stderr[:500])
        
        sys.exit(0 if success else 1)