#!/usr/bin/env python3
"""
调试脚本：测试 extract-frames 接口
"""
import requests
import json
import sys
from pathlib import Path

# 服务器地址
BASE_URL = "http://127.0.0.1:8999"

# 测试文件路径 - 请修改为您的实际文件路径
TEST_VIDEO = "/Users/fanqie/PycharmProjects/PythonProject/ai-video-parser/data/uploads/test_sample_20260415_150704_a932af71_video.mp4"


def test_extract_frames_new_upload():
    """测试上传新文件并提取帧"""
    print("\n=== 测试1：上传新文件并提取帧 ===")
    
    if not Path(TEST_VIDEO).exists():
        print(f"测试文件不存在: {TEST_VIDEO}")
        return
    
    try:
        with open(TEST_VIDEO, 'rb') as f:
            files = {
                'file': ('test_video.mp4', f, 'video/mp4')
            }
            data = {
                'frame_interval': '1',
                'max_frames': '16'
            }
            
            print(f"发送请求到: {BASE_URL}/api/video/extract-frames")
            print(f"参数: {data}")
            
            response = requests.post(
                f"{BASE_URL}/api/video/extract-frames",
                files=files,
                data=data,
                timeout=30
            )
            
            print(f"状态码: {response.status_code}")
            print(f"响应头: {response.headers}")
            
            if response.status_code == 200:
                result = response.json()
                print(f"成功! 提取了 {result.get('total_frames', 0)} 帧")
                print(f"响应: {json.dumps(result, indent=2, ensure_ascii=False)}")
            else:
                print(f"失败! 错误信息: {response.text}")
                
    except Exception as e:
        print(f"请求异常: {str(e)}")


def test_extract_frames_existing_file():
    """测试使用已上传的文件提取帧"""
    print("\n=== 测试2：使用已上传的文件提取帧 ===")
    
    # 首先获取已上传的文件列表
    try:
        print(f"获取已上传文件列表...")
        response = requests.get(f"{BASE_URL}/api/video/uploaded-files", timeout=10)
        
        if response.status_code == 200:
            files_data = response.json()
            print(f"找到 {files_data.get('count', 0)} 个文件")
            
            if files_data.get('count', 0) > 0:
                # 使用第一个文件
                first_file = files_data['files'][0]
                filename = first_file['filename']
                print(f"使用文件: {filename}")
                
                # 提取帧
                data = {
                    'filename': filename,
                    'frame_interval': '1',
                    'max_frames': '16'
                }
                
                print(f"发送请求到: {BASE_URL}/api/video/extract-frames")
                print(f"参数: {data}")
                
                response = requests.post(
                    f"{BASE_URL}/api/video/extract-frames",
                    data=data,
                    timeout=30
                )
                
                print(f"状态码: {response.status_code}")
                
                if response.status_code == 200:
                    result = response.json()
                    print(f"成功! 提取了 {result.get('total_frames', 0)} 帧")
                else:
                    print(f"失败! 错误信息: {response.text}")
            else:
                print("没有找到已上传的文件")
        else:
            print(f"获取文件列表失败: {response.text}")
            
    except Exception as e:
        print(f"请求异常: {str(e)}")


def test_file_validation():
    """测试文件验证"""
    print("\n=== 测试3：文件验证 ===")
    
    from app.utils.file import FileUtils
    from app.core.config import settings
    
    test_file = Path(TEST_VIDEO)
    
    if test_file.exists():
        print(f"测试文件: {test_file}")
        print(f"文件大小: {test_file.stat().st_size} 字节")
        print(f"文件扩展名: {test_file.suffix}")
        
        # 检查是否为视频文件
        is_video = FileUtils.is_video_file(test_file)
        print(f"是否为视频文件: {is_video}")
        
        # 验证视频文件
        is_valid, error_msg = FileUtils.validate_video_file(test_file)
        print(f"文件验证结果: {is_valid}")
        if not is_valid:
            print(f"验证错误: {error_msg}")
        
        # 检查支持的文件格式
        print(f"支持的视频格式: {settings.SUPPORTED_VIDEO_FORMATS}")
    else:
        print(f"测试文件不存在: {test_file}")


if __name__ == "__main__":
    print("开始调试 extract-frames 接口...")
    
    # 测试文件验证
    test_file_validation()
    
    # 测试使用已上传的文件
    test_extract_frames_existing_file()
    
    # 测试上传新文件
    test_extract_frames_new_upload()
    
    print("\n调试完成!")