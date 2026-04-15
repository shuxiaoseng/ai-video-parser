#!/usr/bin/env python3
"""
测试前端页面
"""
import sys
from pathlib import Path

# 添加当前目录到Python路径
sys.path.insert(0, str(Path(__file__).parent))

print("测试前端页面...")
print("=" * 60)

try:
    # 检查静态文件目录
    static_dir = Path("static")
    if static_dir.exists():
        print(f"✓ 静态文件目录存在: {static_dir}")
        
        index_file = static_dir / "index.html"
        if index_file.exists():
            print(f"✓ 前端页面存在: {index_file}")
            
            # 读取文件大小
            file_size = index_file.stat().st_size
            print(f"✓ 文件大小: {file_size} bytes")
            
            # 检查文件内容
            with open(index_file, 'r', encoding='utf-8') as f:
                content = f.read()
                
            # 检查关键元素
            checks = [
                ("<title>AI Video Parser", "页面标题"),
                ("上传视频", "上传功能"),
                ("解析设置", "设置功能"),
                ("提取的帧图片", "图片显示区域"),
                ("http://127.0.0.1:8999", "API地址")
            ]
            
            all_pass = True
            for check_str, description in checks:
                if check_str in content:
                    print(f"✓ {description}正确")
                else:
                    print(f"✗ {description}缺失")
                    all_pass = False
            
            if all_pass:
                print("\n🎉 前端页面测试通过！")
            else:
                print("\n⚠️  前端页面部分功能缺失")
        else:
            print(f"✗ 前端页面不存在: {index_file}")
    else:
        print(f"✗ 静态文件目录不存在: {static_dir}")
        
    print("\n访问方式:")
    print("1. 启动服务: uvicorn main:app --reload --host 127.0.0.1 --port 8999")
    print("2. 打开浏览器访问: http://127.0.0.1:8999")
    print("3. API文档: http://127.0.0.1:8999/docs")
    
except Exception as e:
    print(f"✗ 测试失败: {e}")
    import traceback
    traceback.print_exc()

print("\n测试完成！")
