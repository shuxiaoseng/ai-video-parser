#!/usr/bin/env python3
"""
最终测试脚本
"""
import requests
import os
import time

# 服务器地址
BASE_URL = "http://127.0.0.1:8999"

# 创建一个真实的MP4文件头（最小的有效MP4文件）
def create_minimal_mp4(filename):
    """创建一个最小的有效MP4文件用于测试"""
    # 这是一个最小的MP4文件（ftyp + moov box）
    mp4_data = bytes.fromhex(
        '000000186674797069736f6d'  # ftyp box
        '0000020069736f6d69736f32'  # ...
        '000000386d6f6f76'          # moov box开始
        '0000006d6d766864'          # mvhd box
        '0000000000000001'          # version和flags
        '0000000000000000'          # creation time
        '0000000000000000'          # modification time
        '000003e8'                  # timescale
        '00002710'                  # duration
        '00010000'                  # rate
        '0100'                      # volume
        '0000000000000000'          # reserved
        '0000000100000000'          # matrix
        '0000000000000000'          # pre_defined
        '0000000000000000'          # next_track_id
        '00000024'                  # trak box大小
        '7472616b'                  # 'trak'
        '0000005c'                  # tkhd box大小
        '746b6864'                  # 'tkhd'
        '00000007'                  # version和flags
        '0000000000000001'          # creation time
        '0000000000000000'          # modification time
        '00000001'                  # track id
        '00000000'                  # reserved
        '00002710'                  # duration
        '00000000'                  # reserved
        '00000000'                  # layer, alternate group
        '00000000'                  # volume
        '0001000000000000'          # matrix
        '0000000000000000'          # width
        '0000000000000000'          # height
    )
    
    with open(filename, "wb") as f:
        f.write(mp4_data)
    
    return len(mp4_data)


def test_extract_frames():
    print("=== 测试 extract-frames 接口 ===")
    
    # 1. 检查服务是否运行
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        print(f"服务健康检查: 正常")
    except Exception as e:
        print(f"服务未运行: {e}")
        return False
    
    # 2. 创建一个有效的MP4测试文件
    test_file = "test_valid_video.mp4"
    file_size = create_minimal_mp4(test_file)
    print(f"创建测试文件: {test_file} ({file_size} 字节)")
    
    try:
        # 3. 测试上传文件并提取帧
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


def test_uploaded_files_list():
    print("\n=== 测试已上传文件列表 ===")
    try:
        response = requests.get(f"{BASE_URL}/api/video/uploaded-files", timeout=10)
        print(f"状态码: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            print(f"找到 {data.get('count', 0)} 个文件")
            if data.get('count', 0) > 0:
                print("文件列表:")
                for file_info in data.get('files', [])[:5]:  # 只显示前5个
                    print(f"  - {file_info['filename']} ({file_info['size']} 字节)")
            return True
        else:
            print(f"错误: {response.text}")
            return False
    except Exception as e:
        print(f"请求异常: {e}")
        return False

if __name__ == "__main__":
    print("开始最终测试...")
    
    success1 = test_extract_frames()
    success2 = test_uploaded_files_list()
    
    print("\n=== 测试结果 ===")
    status1 = "通过" if success1 else "失败"
    status2 = "通过" if success2 else "失败"
    print(f"extract-frames 接口: {status1}")
    print(f"uploaded-files 接口: {status2}")
    
    if success1 and success2:
        print("\n所有测试通过!")
    else:
        print("\n测试失败，请检查上面的错误信息。")
        sys.exit(1)