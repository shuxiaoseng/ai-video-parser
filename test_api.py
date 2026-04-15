#!/usr/bin/env python3
"""
API测试脚本
"""
import requests
import json
import time
import os
from pathlib import Path

BASE_URL = "http://localhost:8000"


def test_health():
    """测试健康检查"""
    print("测试健康检查...")
    
    try:
        response = requests.get(f"{BASE_URL}/health")
        print(f"状态码: {response.status_code}")
        print(f"响应: {response.json()}")
        return response.status_code == 200
    except Exception as e:
        print(f"健康检查失败: {e}")
        return False


def test_root():
    """测试根路径"""
    print("\n测试根路径...")
    
    try:
        response = requests.get(BASE_URL)
        print(f"状态码: {response.status_code}")
        print(f"响应: {response.json()}")
        return response.status_code == 200
    except Exception as e:
        print(f"根路径测试失败: {e}")
        return False


def test_list_tasks():
    """测试任务列表"""
    print("\n测试任务列表...")
    
    try:
        response = requests.get(f"{BASE_URL}/api/video/tasks")
        print(f"状态码: {response.status_code}")
        print(f"任务数量: {response.json()['count']}")
        return response.status_code == 200
    except Exception as e:
        print(f"任务列表测试失败: {e}")
        return False


def test_upload_sample():
    """测试上传示例视频"""
    print("\n测试视频上传...")
    
    # 创建一个简单的测试视频（使用ffmpeg生成）
    test_video_path = Path("test_sample.mp4")
    
    if not test_video_path.exists():
        print("创建测试视频...")
        try:
            import cv2
            import numpy as np
            
            # 创建一个简单的测试视频
            fps = 30
            duration = 3  # 3秒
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
                text = f"Test Frame {i+1}"
                cv2.putText(frame, text, (50, 240), 
                           cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                
                out.write(frame)
            
            out.release()
            print(f"测试视频已创建: {test_video_path}")
            
        except Exception as e:
            print(f"创建测试视频失败: {e}")
            print("请手动准备一个测试视频文件")
            return False
    
    # 上传视频
    try:
        with open(test_video_path, 'rb') as f:
            files = {'file': (test_video_path.name, f, 'video/mp4')}
            data = {
                'style': 'marketing',
                'target_audience': '测试用户'
            }
            
            response = requests.post(
                f"{BASE_URL}/api/video/upload",
                files=files,
                data=data
            )
            
        print(f"上传状态码: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"任务ID: {result['task_id']}")
            print(f"状态: {result['status']}")
            print(f"消息: {result['message']}")
            
            task_id = result['task_id']
            
            # 等待处理完成
            print("等待处理完成...")
            for i in range(30):  # 最多等待30秒
                time.sleep(1)
                
                status_response = requests.get(f"{BASE_URL}/api/video/result/{task_id}")
                if status_response.status_code == 200:
                    status_data = status_response.json()
                    print(f"进度: {status_data['progress']}% - {status_data['message']}")
                    
                    if status_data['status'] == 'completed':
                        print("\n处理完成！")
                        print(f"提取帧数: {status_data['result']['total_frames_extracted']}")
                        print(f"场景数量: {len(status_data['result']['scenes'])}")
                        print(f"视频标题: {status_data['result']['copywriting']['title']}")
                        
                        # 保存结果
                        output_file = Path(f"test_result_{task_id}.json")
                        with open(output_file, 'w', encoding='utf-8') as f:
                            json.dump(status_data, f, ensure_ascii=False, indent=2)
                        print(f"结果已保存到: {output_file}")
                        
                        return True
                    elif status_data['status'] == 'failed':
                        print(f"处理失败: {status_data['error']}")
                        return False
                else:
                    print(f"获取状态失败: {status_response.status_code}")
            
            print("处理超时")
            return False
        else:
            print(f"上传失败: {response.text}")
            return False
            
    except Exception as e:
        print(f"上传测试失败: {e}")
        return False
    finally:
        # 清理测试文件
        if test_video_path.exists():
            test_video_path.unlink(missing_ok=True)


def main():
    """主测试函数"""
    print("=== AI Video Parser API 测试 ===")
    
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
        test_health,
        test_root,
        test_list_tasks,
        test_upload_sample
    ]
    
    results = []
    for test in tests:
        result = test()
        results.append(result)
        time.sleep(1)  # 等待间隔
    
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