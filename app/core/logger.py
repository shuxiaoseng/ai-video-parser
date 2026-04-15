import sys
from loguru import logger
from pathlib import Path
from typing import Optional

from .config import settings


class LoggerConfig:
    """日志配置类"""
    
    @staticmethod
    def setup_logger():
        """配置日志器"""
        
        # 移除默认处理器
        logger.remove()
        
        # 控制台输出
        logger.add(
            sys.stderr,
            level=settings.LOG_LEVEL,
            format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
                  "<level>{level: <8}</level> | "
                  "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
                  "<level>{message}</level>",
            colorize=True
        )
        
        # 文件输出
        if settings.LOG_FILE:
            logger.add(
                settings.LOG_FILE,
                level=settings.LOG_LEVEL,
                format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}",
                rotation="10 MB",  # 日志文件大小达到10MB时轮转
                retention="30 days",  # 保留30天的日志
                compression="zip",  # 压缩旧日志
                encoding="utf-8"
            )
        
        # 添加额外的处理器用于错误日志
        error_log_file = settings.BASE_DIR / "logs" / "error.log"
        error_log_file.parent.mkdir(parents=True, exist_ok=True)
        
        logger.add(
            error_log_file,
            level="ERROR",
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}",
            rotation="5 MB",
            retention="60 days",
            compression="zip",
            encoding="utf-8"
        )
        
        return logger


# 初始化日志器
logger = LoggerConfig.setup_logger()


# 提供便捷的日志函数
def log_info(message: str, **kwargs):
    """信息日志"""
    logger.info(message, **kwargs)


def log_warning(message: str, **kwargs):
    """警告日志"""
    logger.warning(message, **kwargs)


def log_error(message: str, **kwargs):
    """错误日志"""
    logger.error(message, **kwargs)


def log_debug(message: str, **kwargs):
    """调试日志"""
    logger.debug(message, **kwargs)


def log_exception(message: str, **kwargs):
    """异常日志"""
    logger.exception(message, **kwargs)