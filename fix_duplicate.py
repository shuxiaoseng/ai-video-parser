#!/usr/bin/env python3

with open('static/index.html', 'r', encoding='utf-8') as f:
    data = f.read()

print('原始内容示例:')
lines = data.split('\n')
for i, line in enumerate(lines):
    if '&lt;input' in line:
        print(f'行{i+1}: {line[:80]}')

# 修复重复的&lt;inputlt;input
# 首先查找所有出现的位置
import re

# 查找所有&lt;inputlt;input
pattern = r'&lt;inputlt;input'
matches = re.findall(pattern, data)
print(f'\n找到 {len(matches)} 个 &lt;inputlt;input 模式')

# 替换
new_data = re.sub(pattern, '&lt;input', data)

print('\n修复后内容示例:')
lines = new_data.split('\n')
for i, line in enumerate(lines):
    if '&lt;input' in line:
        print(f'行{i+1}: {line[:80]}')

# 写回文件
with open('static/index.html', 'w', encoding='utf-8') as f:
    f.write(new_data)

print('\n修复完成！')