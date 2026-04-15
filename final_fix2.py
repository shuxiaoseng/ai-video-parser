#!/usr/bin/env python3

# 读取文件
with open('static/index.html', 'r', encoding='utf-8') as f:
    data = f.read()

print(f'修复前 &lt;input 数量: {data.count("&lt;input")}')
print(f'修复前 &lt;input 数量: {data.count("&lt;input")}')

# 修复 - 注意这里使用的是正确的字符串
new_data = data.replace('&lt;input', '&lt;input')

print(f'修复后 &lt;input 数量: {new_data.count("&lt;input")}')
print(f'修复后 &lt;input 数量: {new_data.count("&lt;input")}')

# 写回文件
with open('static/index.html', 'w', encoding='utf-8') as f:
    f.write(new_data)

print('修复完成！')