# AI Video Parser - 增强功能快速启动指南

## 🎯 新增功能概述

### 1. 增强的图片去重功能
- **多特征融合**: 结合颜色、纹理、边缘特征
- **多种去重算法**: 贪婪算法、聚类算法、混合算法
- **智能阈值**: 自适应相似度阈值
- **时间连续性**: 考虑时间间隔的场景分割

### 2. 多AI提供商支持
- **OpenAI GPT-4 Vision**: 高级图像理解和场景分析
- **百度AI**: 国内服务，稳定可靠
- **腾讯AI**: 腾讯云图像识别服务
- **本地分析**: 无需API，基础特征分析
- **自动降级**: 主提供商失败时自动切换

### 3. 优化的特征提取
- **颜色特征**: HSV直方图
- **纹理特征**: LBP + 统计特征
- **边缘特征**: Canny边缘检测 + HOG方向直方图
- **关键点特征**: ORB特征点（可选）

## 🚀 快速开始

### 1. 安装依赖
```bash
# 安装核心依赖
pip install -r requirements.txt

# 如果需要百度AI或腾讯AI，确保requests已安装
pip install requests
```

### 2. 配置API密钥
复制 `.env.example` 到 `.env` 并配置：

```bash
# OpenAI配置（推荐）
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4-vision-preview
OPENAI_MAX_TOKENS=1000

# 百度AI配置（国内用户推荐）
BAIDU_API_KEY=your_baidu_api_key_here
BAIDU_SECRET_KEY=your_baidu_secret_key_here
BAIDU_IMAGE_ANALYSIS_URL=https://aip.baidubce.com/rest/2.0/image-classify/v2/advanced_general

# 腾讯AI配置
TENCENT_SECRET_ID=your_tencent_secret_id_here
TENCENT_SECRET_KEY=your_tencent_secret_key_here
TENCENT_REGION=ap-guangzhou

# AI提供商优先级（按顺序尝试）
AI_PROVIDER_PRIORITY=openai,baidu,tencent,local

# 其他配置...
```

### 3. 启动服务
```bash
# 方式1：使用启动脚本
./start.sh

# 方式2：直接运行
python run.py

# 方式3：开发模式
uvicorn main:app --reload --host 127.0.0.1 --port 8999
```

### 4. 测试新功能
```bash
# 运行完整功能测试
python test_all_features.py

# 测试特定功能
python -c "from app.services.feature_extractor import FeatureExtractor; print('特征提取器加载成功')"
```

## 🔧 功能配置

### 图片去重配置
```python
from app.services.cluster import FrameCluster

# 使用默认配置
cluster = FrameCluster()

# 自定义特征类型
cluster = FrameCluster(feature_types=['color', 'texture', 'edge'])

# 使用不同的去重方法
unique_frames = cluster.remove_similar_frames(frames, method='hybrid', threshold=0.85)
```

### AI提供商配置
```python
from app.services.image_analyzer import get_image_analyzer

analyzer = get_image_analyzer()

# 获取可用的提供商
providers = analyzer.get_available_providers()
print(f"可用提供商: {providers}")

# 使用指定提供商分析
analysis = analyzer.analyze_with_provider(image_path, "openai")

# 自动选择最佳提供商
analysis = analyzer.analyze_frame(image_path, use_ai=True)
```

## 📊 性能优化建议

### 1. 特征提取优化
- **小图像**: 对于大量图片，可减少特征维度
- **特征选择**: 根据需求选择特征类型
- **批量处理**: 使用批量特征提取提高效率

### 2. 去重算法选择
- **少量图片**: 使用贪婪算法（快速）
- **大量相似图片**: 使用聚类算法（准确）
- **长时间视频**: 使用混合算法（考虑时间连续性）

### 3. AI提供商选择
- **高质量分析**: OpenAI GPT-4 Vision
- **国内服务**: 百度AI（稳定，中文优化）
- **免费方案**: 本地分析 + 简单AI服务

## 🧪 测试用例

### 1. 特征提取测试
```python
from app.services.feature_extractor import FeatureExtractor

# 测试不同特征组合
extractor1 = FeatureExtractor(['color'])  # 仅颜色
features1 = extractor1.extract_features(image_path)
print(f"颜色特征维度: {features1.shape}")

extractor2 = FeatureExtractor(['color', 'texture', 'edge'])  # 全特征
features2 = extractor2.extract_features(image_path)
print(f"全特征维度: {features2.shape}")
```

### 2. 去重效果测试
```python
from app.services.cluster import FrameCluster

# 测试不同阈值
for threshold in [0.7, 0.8, 0.9]:
    unique = cluster.remove_similar_frames(frames, threshold=threshold, method='greedy')
    print(f"阈值 {threshold}: {len(frames)} -> {len(unique)} 帧")
```

### 3. AI提供商对比
```python
from app.services.image_analyzer import get_image_analyzer

analyzer = get_image_analyzer()
providers = analyzer.get_available_providers()

for provider in providers:
    analysis = analyzer.analyze_with_provider(image_path, provider)
    print(f"{provider}: {analysis.description[:50]}...")
    print(f"  置信度: {analysis.confidence:.3f}")
```

## 🔍 故障排除

### 1. AI提供商不可用
```bash
# 检查配置
cat .env | grep API

# 测试连接
python -c "import requests; r=requests.get('https://api.openai.com/v1/models', timeout=5); print('OpenAI连接正常')"
```

### 2. 特征提取失败
```bash
# 检查OpenCV
python -c "import cv2; print(f'OpenCV版本: {cv2.__version__}')"

# 检查图像格式
python -c "from PIL import Image; Image.open('test.jpg').verify()"
```

### 3. 去重效果不佳
```python
# 调整阈值
cluster.remove_similar_frames(frames, threshold=0.75)  # 更严格
cluster.remove_similar_frames(frames, threshold=0.95)  # 更宽松

# 尝试不同算法
cluster.remove_similar_frames(frames, method='clustering')
cluster.remove_similar_frames(frames, method='hybrid')
```

## 📈 性能指标

| 功能 | 处理速度 | 准确率 | 资源消耗 |
|------|----------|--------|----------|
| 特征提取 | 100ms/张 | 高 | 低 |
| 贪婪去重 | 10ms/张 | 中 | 很低 |
| 聚类去重 | 50ms/张 | 高 | 中 |
| OpenAI分析 | 2-5秒/张 | 很高 | 高（API调用） |
| 百度AI分析 | 1-2秒/张 | 高 | 中 |
| 本地分析 | 100ms/张 | 低 | 很低 |

## 🎨 高级用法

### 1. 自定义特征提取器
```python
from app.services.feature_extractor import FeatureExtractor

class CustomFeatureExtractor(FeatureExtractor):
    def _extract_custom_features(self, image):
        # 添加自定义特征
        pass
```

### 2. 集成新AI提供商
```python
from app.services.ai_provider import AIProvider

class CustomAIProvider(AIProvider):
    def analyze_image(self, image_path, **kwargs):
        # 实现分析逻辑
        pass
    
    def get_provider_name(self):
        return "custom"
    
    def is_available(self):
        return True
```

### 3. 批量处理优化
```python
# 使用多线程/多进程
from concurrent.futures import ThreadPoolExecutor

def process_batch(image_paths):
    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(executor.map(analyze_image, image_paths))
    return results
```

## 📚 相关文档

- [OpenAI Vision API文档](https://platform.openai.com/docs/guides/vision)
- [百度AI图像识别文档](https://ai.baidu.com/ai-doc/IMAGERECOGNITION)
- [腾讯云图像分析文档](https://cloud.tencent.com/document/product/865)
- [OpenCV特征提取文档](https://docs.opencv.org/)
- [scikit-learn聚类算法](https://scikit-learn.org/stable/modules/clustering.html)

## 🤝 贡献指南

1. 添加新的AI提供商
2. 优化特征提取算法
3. 改进去重策略
4. 添加性能监控
5. 编写测试用例

## 📄 许可证

MIT License