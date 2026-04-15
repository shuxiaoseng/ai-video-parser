#!/usr/bin/env python3
"""修复HTML文件中的input标签"""

import re

def fix_html_file(filepath):
    """修复HTML文件中的input标签"""
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 修复所有被转义的input标签
    # 1. 修复 &lt;input> 开始标签
    content = re.sub(r'&lt;(input[^>]*>)', r'<\1', content)
    
    # 2. 修复 &lt;/input> 结束标签（虽然HTML中input通常不自闭合，但为了安全）
    content = content.replace('&lt;/input>', '&lt;/input>')
    
    # 3. 修复其他可能被转义的标签
    content = content.replace('&lt;number>', '<number>')
    content = content.replace('&lt;/number>', '</number>')
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f'已修复文件: {filepath}')
    return content

if __name__ == '__main__':
    filepath = '/Users/fanqie/PycharmProjects/PythonProject/ai-video-parser/static/index.html'
    fix_html_file(filepath)
    
    # 测试修复结果
    with open(filepath, 'r', encoding='utf-8') as f:
        test_content = f.read()
        
    # 检查是否还有被转义的input标签
    if '&lt;input' in test_content:
        print('警告: 文件中仍然存在被转义的input标签')
        # 显示有问题的行
        lines = test_content.split('\n')
        for i, line in enumerate(lines):
            if '&lt;input' in line:
                print(f'  第{i+1}行: {line.strip()[:100]}...')
    else:
        print('成功: 所有input标签已修复')
        
    # 检查文件中的input标签数量
    input_count = test_content.count('&lt;input')
    print(f'文件中找到 {input_count} 个正确的&lt;input>标签')