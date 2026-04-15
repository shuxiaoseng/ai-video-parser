# AI Video Parser 启动指南

## 问题诊断

你遇到的错误 `ERROR: Error loading ASGI app. Could not import module "app.main".` 是因为使用了错误的导入路径。

## 项目结构

```
ai-video-parser/
├── main.py          # FastAPI 应用主文件（在根目录）
├── app/             # 应用包目录
│   ├── __init__.py  # 包初始化文件（已修复）
│   ├── api/         # API 路由
│   ├── core/        # 核心配置
│   ├── models/      # 数据模型
│   ├── services/    # 服务层
│   └── utils/       # 工具函数
└── ...              # 其他文件
```

## 正确的启动命令

### 方式1：使用 uvicorn（推荐）
```bash
# 正确的命令（main.py 在根目录）
uvicorn main:app --reload --host 127.0.0.1 --port 8999

# 你之前使用的错误命令
# uvicorn app.main:app --reload --host 127.0.0.1 --port 8999  # 错误！
```

### 方式2：使用 run.py 脚本
```bash
python3 run.py
```

### 方式3：直接运行 main.py
```bash
python3 main.py
```

### 方式4：使用启动脚本
```bash
./start.sh
```

## 为什么之前的命令会失败？

1. **路径错误**：`app.main:app` 表示从 `app` 包中导入 `main` 模块，但 `main.py` 文件实际上在项目根目录，不在 `app` 目录内。
2. **缺少 __init__.py**：`app` 目录原本缺少 `__init__.py` 文件，无法作为 Python 包导入。我已修复此问题。

## 验证修复

我已执行以下修复：
1. 在 `app` 目录下创建了 `__init__.py` 文件
2. 创建了 `start.sh` 启动脚本
3. 创建了本启动指南

## 现在尝试启动

运行以下命令之一：

```bash
# 最简单的方式
./start.sh

# 或直接使用正确的 uvicorn 命令
uvicorn main:app --reload --host 127.0.0.1 --port 8999
```

应用应该会在 `http://127.0.0.1:8999` 启动，API 文档在 `http://127.0.0.1:8999/docs`。
