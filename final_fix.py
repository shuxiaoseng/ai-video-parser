#!/usr/bin/env python3
import sys

# 读取文件
data = open('static/index.html', 'r', encoding='utf-8').read()

print(f'修复前: data.count("&lt;input") = {data.count("&lt;input")}')
print(f'修复前: data.count("&lt;input") = {data.count("&lt;input")}')

# 修复
data = data.replace('&lt;input', '&lt;input')

print(f'修复后: data.count("&lt;input") = {data.count("&lt;input")}')
print(f'修复后: data.count("&lt;input") = {data.count("&lt;input")}')

# 写回文件
open('static/index.html', 'w', encoding='utf-8').write(data)

print('修复完成！')