import base64
import json
import hashlib
import time
import hmac
from pathlib import Path
from typing import Dict, Any, Optional
from urllib.parse import urlencode

import requests

from app.core.logger import log_info, log_error, log_debug
from app.core.config import settings
from app.services.ai_provider import AIProvider


class TencentAIProvider(AIProvider):
    """腾讯AI图像分析器"""
    
    def __init__(self):
        self.secret_id = settings.TENCENT_SECRET_ID
        self.secret_key = settings.TENCENT_SECRET_KEY
        self.region = settings.TENCENT_REGION
        self._available = bool(self.secret_id and self.secret_key)
        
        if self._available:
            log_info("腾讯AI提供商初始化成功")
        else:
            log_info("腾讯AI提供商配置不完整，将不可用")
    
    def _sign_request(self, service: str, action: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """生成腾讯云API签名"""
        # 腾讯云API v3签名
        import datetime
        
        # 基础参数
        timestamp = int(time.time())
        params.update({
            "Action": action,
            "Version": "2020-11-18",
            "Region": self.region,
            "Timestamp": timestamp,
            "Nonce": int(time.time() * 1000) % 1000000,
            "SecretId": self.secret_id,
        })
        
        # 排序参数
        sorted_params = sorted(params.items())
        
        # 构建签名字符串
        signature_str = f"POST{service}.tencentcloudapi.com/"
        signature_str += "&".join([f"{k}={v}" for k, v in sorted_params])
        
        # 计算签名
        import hmac
        import hashlib
        
        digest = hmac.new(
            self.secret_key.encode('utf-8'),
            signature_str.encode('utf-8'),
            hashlib.sha256
        ).digest()
        
        signature = base64.b64encode(digest).decode('utf-8')
        params["Signature"] = signature
        
        return params
    
    def analyze_image(self, image_path: Path, **kwargs) -> Dict[str, Any]:
        """使用腾讯AI分析图像"""
        try:
            # 腾讯云图像分析API
            service = "iai"  # 人脸与人体识别
            action = "DetectLabel"  # 图像标签检测
            
            # 编码图像
            base64_image = self.encode_image_to_base64(image_path)
            
            # 构建请求参数
            params = {
                "ImageBase64": base64_image,
                "Scenes": ["CAMERA", "WEB", "SCREEN"],
            }
            
            # 添加签名
            signed_params = self._sign_request(service, action, params)
            
            # 发送请求
            url = f"https://{service}.tencentcloudapi.com"
            
            response = requests.post(
                url,
                headers={
                    "Content-Type": "application/json",
                    "X-TC-Action": action,
                    "X-TC-Version": "2020-11-18",
                    "X-TC-Region": self.region,
                    "X-TC-Timestamp": str(signed_params["Timestamp"]),
                },
                json=signed_params,
                timeout=settings.AI_REQUEST_TIMEOUT
            )
            
            response.raise_for_status()
            result = response.json()
            
            # 解析腾讯AI结果
            analysis_result = self._parse_tencent_result(result)
            
            log_debug(f"腾讯AI分析图像 {image_path.name}: 识别到 {len(analysis_result.get('objects', []))} 个标签")
            return analysis_result
            
        except Exception as e:
            log_error(f"腾讯AI分析图像失败 {image_path}: {str(e)}")
            raise
    
    def _parse_tencent_result(self, tencent_result: Dict[str, Any]) -> Dict[str, Any]:
        """解析腾讯AI结果"""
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
            if "Response" not in tencent_result:
                log_error(f"腾讯AI API响应格式错误: {tencent_result}")
                return default_result
            
            response = tencent_result["Response"]
            
            if "Error" in response:
                error = response["Error"]
                log_error(f"腾讯AI API错误: {error.get('Message', '未知错误')}")
                return default_result
            
            # 提取标签结果
            labels = response.get("Labels", [])
            
            if not labels:
                return default_result
            
            # 提取标签名称和置信度
            objects = []
            keywords = []
            confidence_sum = 0.0
            
            for label in labels:
                name = label.get("Name", "")
                confidence = label.get("Confidence", 0.0)
                
                if name:
                    objects.append(name)
                    keywords.append(name)
                    confidence_sum += confidence
                
                # 提取一级分类
                first_category = label.get("FirstCategory", "")
                if first_category:
                    keywords.append(first_category)
                
                # 提取二级分类
                second_category = label.get("SecondCategory", "")
                if second_category:
                    keywords.append(second_category)
            
            # 计算平均置信度
            avg_confidence = confidence_sum / len(objects) if objects else 0.0
            
            # 构建场景描述
            if objects:
                description = f"图像标签: {', '.join(objects[:5])}"
                if len(objects) > 5:
                    description += f" 等{len(objects)}个标签"
            else:
                description = "图像内容分析中..."
            
            # 构建结果
            result = {
                "description": description,
                "objects": objects[:10],  # 最多返回10个物体
                "actions": [],  # 腾讯AI不提供动作识别
                "emotions": [],  # 腾讯AI不提供情绪识别
                "colors": [],  # 腾讯AI不提供颜色识别
                "keywords": list(set(keywords))[:10],  # 去重并限制数量
                "confidence": avg_confidence
            }
            
            return result
            
        except Exception as e:
            log_error(f"解析腾讯AI结果失败: {str(e)}")
            return default_result
    
    def get_provider_name(self) -> str:
        return "tencent"
    
    def is_available(self) -> bool:
        return self._available


# 注册腾讯AI提供商
try:
    tencent_provider = TencentAIProvider()
    from app.services.ai_provider import register_provider
    register_provider(tencent_provider)
    log_info("腾讯AI提供商注册成功")
except Exception as e:
    log_error(f"注册腾讯AI提供商失败: {str(e)}")