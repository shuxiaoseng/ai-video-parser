from pathlib import Path
from typing import Dict, Any
import requests

from app.services.ai_provider import AIProvider
from app.core.config import settings
from app.core.logger import log_info, log_error, log_debug, log_warning


class MiniMaxImageAnalyzer(AIProvider):
    """MiniMax图像分析器"""

    def __init__(self):
        try:
            from openai import OpenAI
            
            init_params = {
                "api_key": settings.MINIMAX_API_KEY,
                "base_url": settings.MINIMAX_API_BASE
            }
            
            self.client = OpenAI(**init_params)
            self.model = settings.MINIMAX_MODEL
            self.max_tokens = settings.MINIMAX_MAX_TOKENS
            self._available = False
            
            if settings.MINIMAX_API_KEY:
                log_info(f"MiniMax客户端初始化成功，模型: {self.model}")
                self._available = True
            else:
                log_warning("MiniMax API密钥未配置，提供商将不可用")
                
        except Exception as e:
            log_error(f"初始化MiniMax客户端失败: {str(e)}")
            self._available = False

    def analyze_image(self, image_path: Path, **kwargs) -> Dict[str, Any]:
        """使用MiniMax分析图像"""
        try:
            base64_image = self.encode_image_to_base64(image_path)
            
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
                temperature=0.3
            )
            
            content = response.choices[0].message.content
            
            default_result = {
                "description": "",
                "objects": [],
                "actions": [],
                "emotions": [],
                "colors": [],
                "keywords": [],
                "confidence": 0.7
            }
            
            result = self.parse_response(content, default_result)
            
            log_debug(f"MiniMax分析图像 {image_path.name}: {result.get('description', '')[:50]}...")
            return result
            
        except Exception as e:
            log_error(f"MiniMax分析图像失败 {image_path}: {str(e)}")
            raise

    def get_provider_name(self) -> str:
        return "minimax"

    def is_available(self) -> bool:
        return self._available and bool(settings.MINIMAX_API_KEY)
