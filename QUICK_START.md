# AI Video Parser - 快速开始指南

## 🎯 功能概述

AI Video Parser 是一个智能视频解析工具，主要功能包括：

1. **视频帧截取**：上传视频，截取指定时间点的帧（默认第2秒）
2. **智能分析**：使用AI分析视频内容，生成分镜脚本和文案
3. **批量处理**：支持按时间间隔批量提取视频帧

## 🚀 快速开始

### 第一步：安装依赖

```bash
# 确保在项目目录中
cd /Users/fanqie/PycharmProjects/PythonProject/ai-video-parser

# 安装Python依赖
pip install -r requirements.txt

# 确保系统安装了FFmpeg
# macOS:
brew install ffmpeg

# Ubuntu/Debian:
sudo apt-get install ffmpeg

# Windows: 从官网下载安装
```

### 第二步：配置环境

```bash
# 复制环境变量配置文件
cp .env.example .env

# 编辑 .env 文件，配置OpenAI API密钥（可选）
# 如果不配置，将使用基础的图像分析功能
```

### 第三步：启动服务

```bash
# 方法1：使用启动脚本（推荐）
./run.py

# 方法2：直接启动
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

服务启动后，访问：
- 服务地址：http://localhost:8000
- API文档：http://localhost:8000/docs
- 健康检查：http://localhost:8000/health

## 📸 核心功能：视频帧截取

### API端点

```bash
POST /api/video/extract-frame
```

### 请求参数

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| file | File | 是 | - | 视频文件 |
| timestamp | float | 否 | 2.0 | 时间点（秒） |

### 使用示例

#### 1. 使用curl命令

```bash
# 截取第2秒的帧（默认）
curl -X POST http://localhost:8000/api/video/extract-frame \
     -F "file=@your_video.mp4"

# 截取第5秒的帧
curl -X POST http://localhost:8000/api/video/extract-frame \
     -F "file=@your_video.mp4" \
     -F "timestamp=5.0"
```

#### 2. 使用Python requests

```python
import requests

url = "http://localhost:8000/api/video/extract-frame"
files = {'file': open('your_video.mp4', 'rb')}
data = {'timestamp': 2.0}

response = requests.post(url, files=files, data=data)
print(response.json())
```

#### 3. 使用测试脚本

```bash
# 运行自动化测试
./test_curl.sh

# 或运行Python演示
python demo_extract_frame.py
```

### 响应示例

```json
{
  "success": true,
  "message": "视频帧截取成功",
  "data": {
    "video_info": {
      "filename": "test_20250101_120000_abc123.mp4",
      "duration": 10.5,
      "width": 640,
      "height": 480,
      "format": "mp4",
      "size": 1048576
    },
    "frame_info": {
      "timestamp": 2.0,
      "image_path": "data/uploads/thumbnails/test_at_2_0s.jpg",
      "image_url": "/uploads/thumbnails/test_at_2_0s.jpg",
      "width": 640,
      "height": 480,
      "file_size": 123456,
      "format": "jpg"
    }
  }
}
```

## 🎬 高级功能：完整视频分析

### API端点

```bash
POST /api/video/upload
```

### 使用示例

```bash
# 上传视频进行完整分析
curl -X POST http://localhost:8000/api/video/upload \
     -F "file=@your_video.mp4" \
     -F "style=marketing" \
     -F "target_audience=普通观众"
```

## 📁 项目结构

```
ai-video-parser/
├── app/                    # 应用代码
│   ├── api/              # API接口
│   │   └── video.py      # 视频处理API
│   ├── core/             # 核心配置
│   ├── models/           # 数据模型
│   ├── services/         # 业务服务
│   └── utils/            # 工具类
│       ├── ffmpeg.py     # FFmpeg封装（核心）
│       └── file.py       # 文件处理
├── data/                  # 数据存储
│   ├── uploads/          # 上传的视频文件
│   │   └── thumbnails/   # 截取的图片
│   └── frames/           # 提取的帧
├── main.py               # 应用入口
├── requirements.txt      # 依赖列表
├── run.py               # 启动脚本
├── test_curl.sh         # 命令行测试脚本
├── demo_extract_frame.py # Python演示脚本
└── README.md            # 项目文档
```

## 🔧 核心代码：FFmpeg工具类

关键方法在 `app/utils/ffmpeg.py`：

```python
class FFmpegWrapper:
    @staticmethod
    def extract_frame_at_time(
        video_path: Path,
        output_path: Optional[Path] = None,
        timestamp: float = 2.0,  # 默认第2秒
        quality: int = 2
    ) -> Dict[str, Any]:
        """在指定时间点截取视频帧"""
        # 实现代码...
```

## 🧪 测试

### 创建测试视频

```bash
# 使用ffmpeg创建10秒测试视频
ffmpeg -f lavfi -i testsrc=duration=10:size=640x480:rate=30 \
       -vf "drawtext=text='Test Video':fontcolor=white:fontsize=24:x=(w-text_w)/2:y=(h-text_h)/2" \
       -c:v libx264 demo_video.mp4
```

### 运行测试

```bash
# 1. 启动服务
./run.py

# 2. 在另一个终端运行测试
./test_curl.sh

# 或
python demo_extract_frame.py
```

## 🐳 Docker部署

```bash
# 构建镜像
docker build -t ai-video-parser .

# 运行容器
docker run -p 8000:8000 ai-video-parser

# 使用docker-compose
docker-compose up
```

## 📝 注意事项

1. **文件大小**：默认限制100MB，可在 `.env` 中修改 `MAX_UPLOAD_SIZE`
2. **支持格式**：MP4、AVI、MOV、MKV、FLV、WMV、WebM
3. **图片质量**：`quality` 参数范围1-31，值越小质量越高
4. **临时文件**：截取的图片保存在 `data/uploads/thumbnails/`，可通过 `/uploads/thumbnails/` 访问

## 🤝 贡献

欢迎提交Issue和Pull Request！

## 📄 许可证

MIT License

---

**开始使用：**

1. 安装依赖：`pip install -r requirements.txt`
2. 启动服务：`./run.py`
3. 打开浏览器：http://localhost:8000/docs
4. 上传视频测试帧截取功能！