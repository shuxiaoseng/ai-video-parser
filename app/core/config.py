import os
from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """应用配置"""
    
    # OpenAI配置
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4-vision-preview"
    OPENAI_MAX_TOKENS: int = 1000
    
    # 百度AI配置
    BAIDU_API_KEY: str = ""
    BAIDU_SECRET_KEY: str = ""
    BAIDU_IMAGE_ANALYSIS_URL: str = "https://aip.baidubce.com/rest/2.0/image-classify/v2/advanced_general"
    
    # 腾讯AI配置
    TENCENT_SECRET_ID: str = ""
    TENCENT_SECRET_KEY: str = ""
    TENCENT_REGION: str = "ap-guangzhou"
    
    # MiniMax AI配置
    MINIMAX_API_KEY: str = ""
    MINIMAX_MODEL: str = "MiniMax-M2.7"
    MINIMAX_API_BASE: str = "https://api.minimax.chat/v1"
    MINIMAX_MAX_TOKENS: int = 1000
    
    # AI提供商优先级
    AI_PROVIDER_PRIORITY: list = ["minimax", "openai", "baidu", "tencent", "local"]
    
    # AI分析配置
    AI_ANALYSIS_ENABLED: bool = True
    AI_REQUEST_TIMEOUT: int = 30  # 秒
    AI_MAX_RETRIES: int = 3
    AI_RETRY_DELAY: float = 1.0  # 秒
    
    # 视频处理配置
    FRAME_EXTRACT_INTERVAL: float = 1.0  # 秒
    MAX_FRAMES: int = 100
    SIMILARITY_THRESHOLD: float = 0.85
    
    # 服务器配置
    HOST: str = "127.0.0.1"
    PORT: int = 8999
    DEBUG: bool = True
    
    # 文件存储配置
    BASE_DIR: Path = Path(__file__).parent.parent.parent
    UPLOAD_DIR: Path = BASE_DIR / "data" / "uploads"
    FRAME_DIR: Path = BASE_DIR / "data" / "frames"
    MAX_UPLOAD_SIZE: int = 100 * 1024 * 1024  # 100MB
    
    # 支持的视频格式
    SUPPORTED_VIDEO_FORMATS: list = [
        ".mp4", ".avi", ".mov", ".mkv", ".flv", ".wmv", ".webm"
    ]
    
    # 日志配置
    LOG_LEVEL: str = "DEBUG"
    LOG_FILE: Optional[Path] = BASE_DIR / "logs" / "app.log"
    
    # 临时文件清理时间（小时）
    TEMP_FILE_CLEANUP_HOURS: int = 24
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # 确保目录存在
        self.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        self.FRAME_DIR.mkdir(parents=True, exist_ok=True)
        if self.LOG_FILE:
            self.LOG_FILE.parent.mkdir(parents=True, exist_ok=True)


# 全局配置实例
settings = Settings()