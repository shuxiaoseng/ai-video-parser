import requests
import base64
import json
from pathlib import Path
from typing import Dict, Any, Optional
from urllib.parse import urlencode

from app.core.logger import log_info, log_error, log_debug
from app.core.config import settings
from app.services.ai_provider import AIProvider


class BaiduAIProvider(AIProvider):
    """百度AI图像分析器"""
    
    def __init__(self):
        self.api_key = settings.BAIDU_API_KEY
        self.secret_key = settings.BAIDU_SECRET_KEY
        self.api_url = settings.BAIDU_IMAGE_ANALYSIS_URL
        self.access_token = None
        self._available = bool(self.api_key and self.secret_key)
        
        if self._available:
            try:
                self.access_token = self._get_access_token()
                log_info("百度AI提供商初始化成功")
            except Exception as e:
                log_error(f"百度AI提供商初始化失败: {str(e)}")
                self._available = False
    
    def _get_access_token(self) -> str:
        """获取百度AI访问令牌"""
        auth_url = "https://aip.baidubce.com/oauth/2.0/token"
        params = {
            "grant_type": "client_credentials",
            "client_id": self.api_key,
            "client_secret": self.secret_key
        }
        
        response = requests.post(auth_url, params=params, timeout=10)
        response.raise_for_status()
        
        result = response.json()
        if "access_token" in result:
            return result["access_token"]
        else:
            raise ValueError(f"获取访问令牌失败: {result}")
    
    def analyze_image(self, image_path: Path, **kwargs) -> Dict[str, Any]:
        """使用百度AI分析图像"""
        try:
            if not self.access_token:
                self.access_token = self._get_access_token()
            
            # 编码图像
            base64_image = self.encode_image_to_base64(image_path)
            
            # 构建请求参数
            params = {
                "access_token": self.access_token
            }
            
            headers = {
                "Content-Type": "application/x-www-form-urlencoded"
            }
            
            data = {
                "image": base64_image,
                "baike_num": 5  # 返回百度百科结果数量
            }
            
            # 发送请求
            response = requests.post(
                self.api_url,
                params=params,
                headers=headers,
                data=urlencode(data),
                timeout=settings.AI_REQUEST_TIMEOUT
            )
            response.raise_for_status()
            
            result = response.json()
            
            # 解析百度AI结果
            analysis_result = self._parse_baidu_result(result)
            
            log_debug(f"百度AI分析图像 {image_path.name}: 识别到 {len(analysis_result.get('objects', []))} 个物体")
            return analysis_result
            
        except Exception as e:
            log_error(f"百度AI分析图像失败 {image_path}: {str(e)}")
            # 尝试刷新访问令牌
            try:
                self.access_token = self._get_access_token()
                log_info("百度AI访问令牌已刷新")
            except:
                pass
            raise
    
    def _parse_baidu_result(self, baidu_result: Dict[str, Any]) -> Dict[str, Any]:
        """解析百度AI结果"""
        # 默认结果
        default_result = {
            "description": "",
            "objects": [],
            "actions": [],
            "emotions": [],
            "colors": [],
            "keywords": [],
            "confidence": 0.0
        }
        
        try:
            if "error_code" in baidu_result:
                log_error(f"百度AI API错误: {baidu_result.get('error_msg', '未知错误')}")
                return default_result
            
            # 提取识别结果
            result_items = baidu_result.get("result", [])
            
            if not result_items:
                return default_result
            
            # 提取物体名称和置信度
            objects = []
            keywords = []
            confidence_sum = 0.0
            
            for item in result_items:
                root = item.get("root", "")
                keyword = item.get("keyword", "")
                score = item.get("score", 0.0)
                
                if keyword:
                    objects.append(keyword)
                    keywords.append(keyword)
                    confidence_sum += score
                
                # 提取百度百科信息
                baike_info = item.get("baike_info", {})
                if baike_info:
                    description = baike_info.get("description", "")
                    if description:
                        keywords.append(description[:20])  # 取前20个字符作为关键词
            
            # 计算平均置信度
            avg_confidence = confidence_sum / len(objects) if objects else 0.0
            
            # 构建场景描述
            if objects:
                description = f"图像中包含: {', '.join(objects[:5])}"
                if len(objects) > 5:
                    description += f" 等{len(objects)}个物体"
            else:
                description = "图像内容识别中..."
            
            # 构建结果
            result = {
                "description": description,
                "objects": objects[:10],  # 最多返回10个物体
                "actions": [],  # 百度AI不提供动作识别
                "emotions": [],  # 百度AI不提供情绪识别
                "colors": [],  # 百度AI不提供颜色识别
                "keywords": list(set(keywords))[:10],  # 去重并限制数量
                "confidence": avg_confidence
            }
            
            return result
            
        except Exception as e:
            log_error(f"解析百度AI结果失败: {str(e)}")
            return default_result
    
    def get_provider_name(self) -> str:
        return "baidu"
    
    def is_available(self) -> bool:
        return self._available and bool(self.access_token)


# 注册百度AI提供商
try:
    baidu_provider = BaiduAIProvider()
    from app.services.ai_provider import register_provider
    register_provider(baidu_provider)
    log_info("百度AI提供商注册成功")
except Exception as e:
    log_error(f"注册百度AI提供商失败: {str(e)}")