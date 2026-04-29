from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, Any, Optional, List
import base64
import json

from app.core.logger import log_info, log_error, log_debug


class AIProvider(ABC):
    """
    AI提供商抽象基类
    定义所有AI提供商必须实现的接口
    """
    
    @abstractmethod
    def analyze_image(self, image_path: Path, **kwargs) -> Dict[str, Any]:
        """
        分析图像
        
        Args:
            image_path: 图像文件路径
            **kwargs: 额外的参数
            
        Returns:
            分析结果字典
        """
        pass
    
    @abstractmethod
    def get_provider_name(self) -> str:
        """获取提供商名称"""
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """检查提供商是否可用"""
        pass
    
    def encode_image_to_base64(self, image_path: Path) -> str:
        """将图像编码为base64"""
        try:
            with open(image_path, "rb") as image_file:
                return base64.b64encode(image_file.read()).decode('utf-8')
        except Exception as e:
            log_error(f"编码图像失败 {image_path}: {str(e)}")
            raise
    
    def parse_response(self, response: Any, default_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        解析响应
        
        Args:
            response: 原始响应
            default_result: 默认结果
            
        Returns:
            解析后的结果
        """
        try:
            # 尝试JSON解析
            if isinstance(response, str):
                import re
                json_match = re.search(r'\{.*\}', response, re.DOTALL)
                if json_match:
                    json_str = json_match.group()
                    result = json.loads(json_str)
                    
                    # 确保所有必需字段都存在
                    for key in default_result.keys():
                        if key not in result:
                            result[key] = default_result[key]
                    
                    return result
            
            # 如果已经是字典
            if isinstance(response, dict):
                return response
                
        except Exception as e:
            log_error(f"解析响应失败: {str(e)}")
        
        # 返回默认结果
        return default_result


class AIManager:
    """
    AI提供商管理器
    管理多个AI提供商，支持自动降级
    """
    
    def __init__(self, providers: Optional[List[AIProvider]] = None):
        """
        初始化AI管理器
        
        Args:
            providers: AI提供商列表
        """
        self.providers = providers or []
        
    def add_provider(self, provider: AIProvider):
        """添加提供商"""
        self.providers.append(provider)
        
    def analyze_image(
        self, 
        image_path: Path, 
        preferred_provider: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        使用可用的AI提供商分析图像
        
        Args:
            image_path: 图像文件路径
            preferred_provider: 首选的提供商名称
            **kwargs: 额外的参数
            
        Returns:
            分析结果
        """
        # 默认结果
        default_result = {
            "description": "图像分析失败",
            "objects": [],
            "actions": [],
            "emotions": [],
            "colors": [],
            "keywords": [],
            "confidence": 0.0,
            "provider": "none"
        }
        
        # 如果指定了首选提供商
        if preferred_provider:
            for provider in self.providers:
                if provider.get_provider_name() == preferred_provider and provider.is_available():
                    try:
                        log_info(f"使用首选提供商分析图像: {preferred_provider}")
                        result = provider.analyze_image(image_path, **kwargs)
                        result["provider"] = provider.get_provider_name()
                        return result
                    except Exception as e:
                        log_error(f"首选提供商 {preferred_provider} 分析失败: {str(e)}")
        
        # 按顺序尝试所有可用的提供商
        for provider in self.providers:
            if provider.is_available():
                try:
                    log_info(f"尝试使用提供商分析图像: {provider.get_provider_name()}")
                    result = provider.analyze_image(image_path, **kwargs)
                    result["provider"] = provider.get_provider_name()
                    log_info(f"提供商 {provider.get_provider_name()} 分析成功")
                    return result
                except Exception as e:
                    log_error(f"提供商 {provider.get_provider_name()} 分析失败: {str(e)}")
                    continue
        
        # 所有提供商都失败，返回默认结果
        log_error("所有AI提供商都不可用")
        return default_result
    
    def get_available_providers(self) -> List[str]:
        """获取所有可用的提供商名称"""
        return [p.get_provider_name() for p in self.providers if p.is_available()]
    
    def get_all_providers(self) -> List[str]:
        """获取所有提供商名称"""
        return [p.get_provider_name() for p in self.providers]


# 默认AI管理器实例
_default_manager = AIManager()

def get_ai_manager() -> AIManager:
    """获取默认AI管理器"""
    return _default_manager

def register_provider(provider: AIProvider):
    """向默认管理器注册提供商"""
    _default_manager.add_provider(provider)
