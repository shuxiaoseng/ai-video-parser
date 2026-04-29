# AI Video Parser

智能视频解析器，能够自动分析视频内容，提取关键帧，进行场景分析，并生成分镜脚本和文案。

## 功能特性

### 后端功能
- 🎬 视频上传与格式支持
- 🖼️ 智能帧提取与去重
- 🤖 AI图像理解与场景分析
- 📊 场景聚类与分镜生成
- ✍️ 智能文案生成
- 📁 结构化数据输出

### 前端功能
- 🖥️ 现代化Web界面
- 📹 视频预览与播放
- ⚙️ 可视化参数配置
- 🎯 时间点快速选择
- 📈 实时进度显示
- 🖼️ 帧图片画廊展示
- 📱 响应式设计（支持手机/平板/电脑）
- 🚀 拖放文件上传

## 项目结构

```
ai-video-parser/
│
├── app/                      # 后端应用
│   ├── api/
│   │   └── video.py          # 上传/解析接口
│   │
│   ├── core/
│   │   ├── config.py         # 配置（API Key等）
│   │   └── logger.py
│   │
│   ├── services/
│   │   ├── frame_extractor.py   # 抽帧
│   │   ├── image_analyzer.py    # 图像理解（AI）
│   │   ├── cluster.py           # 去重/聚类
│   │   ├── scene_builder.py     # 分镜生成
│   │   ├── prompt_builder.py    # Prompt生成
│   │   └── copywriter.py        # 文案生成
│   │
│   ├── models/
│   │   └── schema.py         # Pydantic数据结构
│   │
│   └── utils/
│       ├── ffmpeg.py         # ffmpeg封装
│       └── file.py
│
├── static/                   # 前端文件
│   └── index.html           # 前端主页面
│
├── data/                    # 数据存储
│   ├── uploads/             # 上传视频存储
│   └── frames/              # 提取的帧图像
│
├── main.py                  # FastAPI主入口
├── run.py                   # 启动脚本
├── start.sh                 # 启动脚本（Shell）
├── requirements.txt         # Python依赖
├── README.md                # 项目说明
├── STARTUP_GUIDE.md         # 启动指南
├── FRONTEND_GUIDE.md        # 前端使用指南
└── .env                     # 环境配置
```

## 快速开始

### ⚠️ Python版本要求
**强烈推荐使用 Python 3.11 或 3.12**

当前版本的依赖库在某些 Python 版本上可能存在编译问题。建议使用 Python 3.11 或 3.12 以获得最佳兼容性。

```bash
# 检查你的 Python 版本
python3 --version

# 如果需要安装 Python 3.11/3.12 (macOS)
brew install python@3.11
# 或者
brew install python@3.12
```

### 1. 创建虚拟环境并安装依赖
```bash
# 使用 Python 3.11/3.12 创建虚拟环境
/usr/local/bin/python3.11 -m venv venv
# 或者（取决于你的 Python 安装位置）
/opt/homebrew/bin/python3.11 -m venv venv
# 或者
/usr/local/bin/python3.12 -m venv venv

# 激活虚拟环境
source venv/bin/activate

# 升级 pip 并安装依赖
pip install --upgrade pip
pip install -r requirements.txt

# 验证安装
python -c "import fastapi; import cv2; import pydantic; print('✅ 所有依赖安装成功！')"
```

### 2. 环境配置
复制 `.env.example` 到 `.env` 并配置：
```bash
OPENAI_API_KEY=your_openai_api_key
```

### 3. 启动服务
```bash
# 方式1：使用uvicorn（推荐）
uvicorn main:app --reload --host 127.0.0.1 --port 8999

# 方式2：使用启动脚本
./start.sh

# 方式3：使用run.py
python3 run.py
```

### 4. 访问前端
打开浏览器访问：
```
http://127.0.0.1:8999
```

### 5. API文档
访问 `http://127.0.0.1:8999/docs` 查看Swagger文档。

## 常见问题

### Python版本问题
如果你遇到 `externally-managed-environment` 错误或依赖安装失败：
1. 确保使用虚拟环境
2. 强烈建议使用 Python 3.11 或 3.12
3. 查看系统上可用的 Python 版本：
   ```bash
   ls -la /usr/local/bin/python* 
   ls -la /opt/homebrew/bin/python*
   ```

### 依赖安装失败
如果某些包安装失败：
```bash
# 使用国内镜像（可选）
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 或者安装特定版本
pip install fastapi==0.109.0
pip install pydantic==2.6.0
```

## API接口

### 截取视频帧
```bash
POST /api/video/extract-frame
Content-Type: multipart/form-data

file: <video_file>
timestamp: 2.0  # 可选，时间点（秒），默认第2秒
```

### 上传并解析视频
```bash
POST /api/video/upload
Content-Type: multipart/form-data

file: <video_file>
style: marketing  # 可选，文案风格
target_audience: 普通观众  # 可选，目标受众
```

### 获取解析结果
```bash
GET /api/video/result/{task_id}
```

### 列出所有任务
```bash
GET /api/video/tasks
```

### 删除任务
```bash
DELETE /api/video/task/{task_id}
```

## 配置说明

### 环境变量
- `OPENAI_API_KEY`: OpenAI API密钥
- `FRAME_EXTRACT_INTERVAL`: 帧提取间隔（秒，默认1）
- `MAX_FRAMES`: 最大提取帧数（默认100）
- `SIMILARITY_THRESHOLD`: 相似度阈值（默认0.85）

## 开发指南

### 添加新的AI模型
1. 在 `services/image_analyzer.py` 中添加新的分析器类
2. 实现 `analyze_frame` 方法
3. 在配置中注册模型

### 扩展输出格式
1. 在 `models/schema.py` 中添加新的数据结构
2. 在 `services/copywriter.py` 中添加新的文案模板

## 许可证

MIT License