import hashlib
import shutil
import tempfile
from pathlib import Path
from typing import Optional, Tuple, List, Dict, Any
import mimetypes
from datetime import datetime, timedelta

from app.core.logger import log_info, log_error, log_warning, log_debug
from app.core.config import settings


class FileUtils:
    """文件处理工具类"""
    
    @staticmethod
    def get_file_hash(file_path: Path, algorithm: str = 'md5') -> str:
        """计算文件哈希值"""
        hash_func = hashlib.new(algorithm)
        
        try:
            with open(file_path, 'rb') as f:
                for chunk in iter(lambda: f.read(4096), b''):
                    hash_func.update(chunk)
            return hash_func.hexdigest()
        except Exception as e:
            log_error(f"Failed to calculate hash for {file_path}: {str(e)}")
            raise
    
    @staticmethod
    def is_video_file(file_path: Path) -> bool:
        """检查文件是否为视频文件"""
        if not file_path.exists():
            log_debug(f"文件不存在: {file_path}")
            return False
        
        # 检查扩展名
        ext = file_path.suffix.lower()
        log_debug(f"检查文件扩展名: {ext}, 支持的格式: {settings.SUPPORTED_VIDEO_FORMATS}")
        
        if ext in settings.SUPPORTED_VIDEO_FORMATS:
            log_debug(f"扩展名匹配: {ext} 在支持列表中")
            return True
        else:
            log_debug(f"扩展名不匹配: {ext} 不在支持列表中")
        
        # 检查MIME类型
        mime_type, _ = mimetypes.guess_type(str(file_path))
        log_debug(f"MIME类型: {mime_type}")
        
        if mime_type and mime_type.startswith('video/'):
            log_debug(f"MIME类型匹配: {mime_type} 是视频类型")
            return True
        
        log_debug(f"文件不是视频文件: {file_path}")
        return False
    
    @staticmethod
    def validate_video_file(file_path: Path) -> Tuple[bool, Optional[str]]:
        """验证视频文件"""
        try:
            log_debug(f"开始验证视频文件: {file_path}")
            
            # 检查文件是否存在
            if not file_path.exists():
                log_debug(f"文件不存在: {file_path}")
                return False, "File does not exist"
            
            # 检查文件大小
            file_size = file_path.stat().st_size
            log_debug(f"文件大小: {file_size} 字节, 限制: {settings.MAX_UPLOAD_SIZE} 字节")
            
            if file_size > settings.MAX_UPLOAD_SIZE:
                log_debug(f"文件大小超过限制: {file_size} > {settings.MAX_UPLOAD_SIZE}")
                return False, f"File size exceeds limit: {file_size} > {settings.MAX_UPLOAD_SIZE}"
            
            # 检查是否为视频文件
            log_debug(f"检查是否为视频文件...")
            if not FileUtils.is_video_file(file_path):
                log_debug(f"不是视频文件: {file_path}")
                return False, "File is not a supported video format"
            
            log_debug(f"是视频文件，检查可读性...")
            
            # 检查文件是否可读
            if not os.access(file_path, os.R_OK):
                log_debug(f"文件不可读: {file_path}")
                return False, "File is not readable"
            
            log_debug(f"视频文件验证通过: {file_path}")
            return True, None
            
        except Exception as e:
            log_error(f"Failed to validate video file {file_path}: {str(e)}")
            return False, f"Validation error: {str(e)}"
    
    @staticmethod
    def save_uploaded_file(upload_file, destination: Path) -> bool:
        """保存上传的文件"""
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            
            with open(destination, 'wb') as buffer:
                shutil.copyfileobj(upload_file.file, buffer)
            
            log_info(f"Saved uploaded file to {destination}")
            return True
            
        except Exception as e:
            log_error(f"Failed to save uploaded file to {destination}: {str(e)}")
            return False
    
    @staticmethod
    def generate_unique_filename(original_filename: str, suffix: str = "") -> str:
        """生成唯一文件名"""
        import uuid
        from datetime import datetime
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        name_uuid = str(uuid.uuid4())[:8]
        
        # 获取原始文件扩展名
        path = Path(original_filename)
        ext = path.suffix
        name = path.stem
        
        if suffix:
            suffix = f"_{suffix}"
        
        return f"{name}_{timestamp}_{name_uuid}{suffix}{ext}"
    
    @staticmethod
    def cleanup_old_files(directory: Path, hours: int = 24) -> int:
        """清理旧文件"""
        try:
            if not directory.exists():
                return 0
            
            cutoff_time = datetime.now() - timedelta(hours=hours)
            deleted_count = 0
            
            for file_path in directory.rglob("*"):
                if file_path.is_file():
                    file_time = datetime.fromtimestamp(file_path.stat().st_mtime)
                    if file_time < cutoff_time:
                        try:
                            file_path.unlink()
                            deleted_count += 1
                            log_debug(f"Deleted old file: {file_path}")
                        except Exception as e:
                            log_error(f"Failed to delete {file_path}: {str(e)}")
            
            log_info(f"Cleaned up {deleted_count} old files from {directory}")
            return deleted_count
            
        except Exception as e:
            log_error(f"Failed to cleanup old files in {directory}: {str(e)}")
            return 0
    
    @staticmethod
    def get_file_metadata(file_path: Path) -> Dict[str, Any]:
        """获取文件元数据"""
        try:
            stat = file_path.stat()
            
            return {
                'filename': file_path.name,
                'path': str(file_path),
                'size': stat.st_size,
                'created': datetime.fromtimestamp(stat.st_ctime),
                'modified': datetime.fromtimestamp(stat.st_mtime),
                'accessed': datetime.fromtimestamp(stat.st_atime),
                'is_file': file_path.is_file(),
                'is_dir': file_path.is_dir(),
                'extension': file_path.suffix,
                'parent': str(file_path.parent),
            }
            
        except Exception as e:
            log_error(f"Failed to get metadata for {file_path}: {str(e)}")
            raise
    
    @staticmethod
    def create_temp_file(suffix: str = ".tmp", content: Optional[bytes] = None) -> Path:
        """创建临时文件"""
        try:
            with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
                if content:
                    tmp.write(content)
                return Path(tmp.name)
        except Exception as e:
            log_error(f"Failed to create temp file: {str(e)}")
            raise
    
    @staticmethod
    def get_directory_size(directory: Path) -> int:
        """获取目录总大小"""
        try:
            total_size = 0
            for file_path in directory.rglob("*"):
                if file_path.is_file():
                    total_size += file_path.stat().st_size
            return total_size
        except Exception as e:
            log_error(f"Failed to get directory size for {directory}: {str(e)}")
            return 0


# 导入os模块（需要在类定义后导入）
import os