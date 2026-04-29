from pathlib import Path
from typing import List, Dict, Any, Optional
import cv2
import numpy as np

from app.core.logger import log_info, log_error, log_debug
from app.core.config import settings
from app.models.schema import SceneAnalysis
from app.services.ai_provider import AIProvider, AIManager, get_ai_manager, register_provider


class OpenAIImageAnalyzer(AIProvider):
    """OpenAI图像分析器"""
    
    def __init__(self):
        try:
            from openai import OpenAI
            # 使用最小化参数初始化，避免版本兼容性问题
            init_params = {
                "api_key": settings.OPENAI_API_KEY
            }
            
            # 只传递必要的参数
            self.client = OpenAI(**init_params)
            self.model = settings.OPENAI_MODEL
            self.max_tokens = settings.OPENAI_MAX_TOKENS
            self._available = True
            
            # 测试连接
            if settings.OPENAI_API_KEY:
                # 简单测试，不实际调用API
                log_info(f"OpenAI客户端初始化成功，模型: {self.model}")
            else:
                log_warning("OpenAI API密钥未配置，提供商将不可用")
                self._available = False
                
        except Exception as e:
            log_error(f"初始化OpenAI客户端失败: {str(e)}")
            self._available = False
    
    def analyze_image(self, image_path: Path, **kwargs) -> Dict[str, Any]:
        """使用OpenAI分析图像"""
        try:
            # 编码图像
            base64_image = self.encode_image_to_base64(image_path)
            
            # 构建Prompt
            prompt = """请详细分析这张图像的内容，包括：
1. 主要场景描述
2. 识别出的物体和人物
3. 正在发生的动作
4. 情绪氛围
5. 主要颜色
6. 关键词标签

请以JSON格式返回，包含以下字段：
description: 场景描述
objects: 物体列表
actions: 动作列表
emotions: 情绪列表
colors: 颜色列表
keywords: 关键词列表
confidence: 分析置信度(0-1)"""
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{base64_image}"
                                }
                            }
                        ]
                    }
                ],
                max_tokens=self.max_tokens,
                temperature=0.3,
                response_format={ "type": "json_object" }
            )
            
            # 解析响应
            content = response.choices[0].message.content
            
            # 默认结果
            default_result = {
                "description": "",
                "objects": [],
                "actions": [],
                "emotions": [],
                "colors": [],
                "keywords": [],
                "confidence": 0.7
            }
            
            # 解析响应
            result = self.parse_response(content, default_result)
            
            log_debug(f"OpenAI分析图像 {image_path.name}: {result.get('description', '')[:50]}...")
            return result
            
        except Exception as e:
            log_error(f"OpenAI分析图像失败 {image_path}: {str(e)}")
            raise
    
    def get_provider_name(self) -> str:
        return "openai"
    
    def is_available(self) -> bool:
        return self._available and bool(settings.OPENAI_API_KEY)


class LocalImageAnalyzer(AIProvider):
    """本地图像分析器（使用OpenCV）"""
    
    def __init__(self):
        self._available = True
    
    def analyze_image(self, image_path: Path, **kwargs) -> Dict[str, Any]:
        """使用OpenCV进行基础图像分析"""
        try:
            # 读取图像
            image = cv2.imread(str(image_path))
            if image is None:
                raise ValueError(f"无法读取图像: {image_path}")
            
            # 图像基本信息
            height, width, channels = image.shape
            
            # 转换为HSV颜色空间
            hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
            
            # 颜色分析
            hue_mean = np.mean(hsv[:, :, 0])
            sat_mean = np.mean(hsv[:, :, 1])
            val_mean = np.mean(hsv[:, :, 2])
            
            # 亮度分析
            brightness = "明亮" if val_mean > 150 else "适中" if val_mean > 80 else "昏暗"
            
            # 饱和度分析
            saturation = "高饱和度" if sat_mean > 150 else "中饱和度" if sat_mean > 80 else "低饱和度"
            
            # 边缘检测（简单场景复杂度评估）
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 100, 200)
            edge_density = np.sum(edges > 0) / (width * height)
            complexity = "复杂" if edge_density > 0.1 else "中等" if edge_density > 0.05 else "简单"
            
            # 构建结果
            result = {
                "description": f"{width}x{height}图像，{brightness}，{saturation}，场景{complexity}",
                "objects": [],  # 需要物体检测模型
                "actions": [],  # 需要动作识别模型
                "emotions": self._detect_emotion_from_colors(hue_mean, sat_mean, val_mean),
                "colors": self._get_dominant_colors(image),
                "keywords": self._generate_keywords(brightness, saturation, complexity),
                "confidence": 0.6
            }
            
            return result
            
        except Exception as e:
            log_error(f"本地分析图像失败 {image_path}: {str(e)}")
            raise
    
    def _detect_emotion_from_colors(self, hue: float, sat: float, val: float) -> List[str]:
        """从颜色检测情绪"""
        emotions = []
        
        # 基于亮度
        if val > 180:
            emotions.append("明亮")
            emotions.append("欢快")
        elif val < 50:
            emotions.append("阴暗")
            emotions.append("沉重")
        
        # 基于饱和度
        if sat > 150:
            emotions.append("鲜艳")
            emotions.append("活泼")
        elif sat < 50:
            emotions.append("柔和")
            emotions.append("平静")
        
        # 基于色调
        if 0 <= hue < 30 or 150 <= hue < 180:
            emotions.append("温暖")
        elif 90 <= hue < 150:
            emotions.append("冷静")
        
        return list(set(emotions))  # 去重
    
    def _get_dominant_colors(self, image: np.ndarray, n_colors: int = 5) -> List[str]:
        """获取主要颜色"""
        try:
            # 调整图像大小以加速处理
            small_image = cv2.resize(image, (100, 100))
            
            # 重塑为像素列表
            pixels = small_image.reshape(-1, 3)
            
            # 转换为HSV
            hsv_pixels = cv2.cvtColor(pixels.reshape(100, 100, 3), cv2.COLOR_BGR2HSV).reshape(-1, 3)
            
            # 简单的颜色聚类（基于色调）
            from collections import Counter
            
            # 将色调分组
            hue_bins = np.digitize(hsv_pixels[:, 0], bins=[0, 30, 60, 90, 120, 150, 180])
            hue_counts = Counter(hue_bins)
            
            # 颜色名称映射
            color_names = {
                1: "红色",
                2: "橙色",
                3: "黄色",
                4: "绿色",
                5: "青色",
                6: "蓝色",
                7: "紫色"
            }
            
            # 获取前n个颜色
            dominant_colors = []
            for hue_bin, count in hue_counts.most_common(n_colors):
                if hue_bin in color_names:
                    dominant_colors.append(color_names[hue_bin])
            
            return dominant_colors
            
        except Exception as e:
            log_error(f"获取主要颜色失败: {str(e)}")
            return ["多种颜色"]
    
    def _generate_keywords(self, brightness: str, saturation: str, complexity: str) -> List[str]:
        """生成关键词"""
        keywords = []
        
        # 亮度关键词
        if brightness == "明亮":
            keywords.extend(["明亮", "高光", "清晰"])
        elif brightness == "昏暗":
            keywords.extend(["昏暗", "低光", "朦胧"])
        
        # 饱和度关键词
        if saturation == "高饱和度":
            keywords.extend(["鲜艳", "色彩丰富", "饱和度高"])
        elif saturation == "低饱和度":
            keywords.extend(["柔和", "色彩淡雅", "饱和度低"])
        
        # 复杂度关键词
        if complexity == "复杂":
            keywords.extend(["复杂场景", "细节丰富", "多层次"])
        elif complexity == "简单":
            keywords.extend(["简洁", "干净", "背景单一"])
        
        return keywords
    
    def get_provider_name(self) -> str:
        return "local"
    
    def is_available(self) -> bool:
        return self._available


# 注册默认提供商
try:
    from app.services.minimax_ai_provider import MiniMaxImageAnalyzer
    minimax_provider = MiniMaxImageAnalyzer()
    register_provider(minimax_provider)
    log_info("MiniMax提供商注册成功")
except Exception as e:
    log_error(f"注册MiniMax提供商失败: {str(e)}")

try:
    openai_provider = OpenAIImageAnalyzer()
    register_provider(openai_provider)
    log_info("OpenAI提供商注册成功")
except Exception as e:
    log_error(f"注册OpenAI提供商失败: {str(e)}")

# 注册本地提供商
try:
    local_provider = LocalImageAnalyzer()
    register_provider(local_provider)
    log_info("本地提供商注册成功")
except Exception as e:
    log_error(f"注册本地提供商失败: {str(e)}")
    


class ImageAnalyzer:
    """图像分析服务（兼容层）"""
    
    def __init__(self):
        self.ai_manager = get_ai_manager()
    
    def analyze_frame(self, image_path: Path, use_ai: bool = True) -> SceneAnalysis:
        """分析单帧图像"""
        try:
            if use_ai:
                # 尝试使用AI分析
                analysis_result = self.ai_manager.analyze_image(image_path)
            else:
                # 使用本地分析
                analysis_result = self.ai_manager.analyze_image(image_path, preferred_provider="local")
            
            # 转换为SceneAnalysis对象
            scene_analysis = SceneAnalysis(
                description=analysis_result.get("description", ""),
                objects=analysis_result.get("objects", []),
                actions=analysis_result.get("actions", []),
                emotions=analysis_result.get("emotions", []),
                colors=analysis_result.get("colors", []),
                keywords=analysis_result.get("keywords", []),
                confidence=analysis_result.get("confidence", 0.5)
            )
            
            # 记录使用的提供商
            provider = analysis_result.get("provider", "unknown")
            log_debug(f"分析图像 {image_path.name} 使用提供商: {provider}")
            
            return scene_analysis
            
        except Exception as e:
            log_error(f"分析帧失败 {image_path}: {str(e)}")
            # 返回默认分析结果
            return SceneAnalysis(
                description="图像分析失败",
                objects=[],
                actions=[],
                emotions=[],
                colors=[],
                keywords=["分析失败"],
                confidence=0.0
            )
    
    def analyze_frames_batch(self, frame_paths: List[Path], use_ai: bool = True) -> List[SceneAnalysis]:
        """批量分析图像帧"""
        analyses = []
        
        for i, frame_path in enumerate(frame_paths):
            try:
                analysis = self.analyze_frame(frame_path, use_ai)
                analyses.append(analysis)
                
                log_debug(f"分析帧 {i+1}/{len(frame_paths)}: {frame_path.name}")
                
                # 避免API速率限制
                if use_ai and i < len(frame_paths) - 1:
                    import time
                    time.sleep(0.5)  # 500ms间隔
                    
            except Exception as e:
                log_error(f"分析帧失败 {frame_path}: {str(e)}")
                # 添加默认分析
                analyses.append(SceneAnalysis(
                    description="分析失败",
                    objects=[],
                    actions=[],
                    emotions=[],
                    colors=[],
                    keywords=[],
                    confidence=0.0
                ))
        
        return analyses
    
    def get_available_providers(self) -> List[str]:
        """获取可用的AI提供商"""
        return self.ai_manager.get_available_providers()
    
    def set_preferred_provider(self, provider_name: str):
        """设置首选提供商"""
        # 这个方法可以被扩展来设置首选提供商
        log_info(f"设置首选提供商: {provider_name}")
    
    def analyze_with_provider(self, image_path: Path, provider_name: str) -> SceneAnalysis:
        """使用指定提供商分析图像"""
        try:
            analysis_result = self.ai_manager.analyze_image(image_path, preferred_provider=provider_name)
            
            scene_analysis = SceneAnalysis(
                description=analysis_result.get("description", ""),
                objects=analysis_result.get("objects", []),
                actions=analysis_result.get("actions", []),
                emotions=analysis_result.get("emotions", []),
                colors=analysis_result.get("colors", []),
                keywords=analysis_result.get("keywords", []),
                confidence=analysis_result.get("confidence", 0.5)
            )
            
            return scene_analysis
            
        except Exception as e:
            log_error(f"使用提供商 {provider_name} 分析失败 {image_path}: {str(e)}")
            # 返回默认分析结果
            return SceneAnalysis(
                description="图像分析失败",
                objects=[],
                actions=[],
                emotions=[],
                colors=[],
                keywords=["分析失败"],
                confidence=0.0
            )


# 创建默认实例
_default_analyzer = ImageAnalyzer()

def get_image_analyzer() -> ImageAnalyzer:
    """获取默认图像分析器"""
    return _default_analyzer