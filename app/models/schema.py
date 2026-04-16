from datetime import datetime
from typing import List, Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field


class TaskStatus(str, Enum):
    """任务状态枚举"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class VideoInfo(BaseModel):
    """视频基本信息"""
    filename: str
    duration: float  # 秒
    width: int
    height: int
    fps: float
    format: str
    size: int  # 字节


class FrameInfo(BaseModel):
    """帧信息"""
    frame_id: str
    timestamp: float  # 秒
    filepath: str
    width: int
    height: int


class SceneAnalysis(BaseModel):
    """场景分析结果"""
    description: str
    objects: List[str]
    actions: List[str]
    emotions: List[str]
    colors: List[str]
    keywords: List[str]
    confidence: float


class SceneFrame(BaseModel):
    """场景帧"""
    frame: FrameInfo
    analysis: SceneAnalysis
    cluster_id: int


class Scene(BaseModel):
    """场景"""
    scene_id: int
    start_time: float
    end_time: float
    duration: float
    key_frames: List[SceneFrame]
    summary: str
    dominant_objects: List[str]
    dominant_colors: List[str]
    emotion_score: Dict[str, float]


class ScriptSection(BaseModel):
    """分镜脚本段落"""
    scene_id: int
    time_range: str  # 格式: "00:00:00-00:00:10"
    visual_description: str
    audio_description: str
    characters: List[str]
    location: str
    mood: str
    duration: float


class CopywritingStyle(str, Enum):
    """文案风格枚举"""
    MARKETING = "marketing"
    EDUCATIONAL = "educational"
    ENTERTAINMENT = "entertainment"
    NEWS = "news"
    DOCUMENTARY = "documentary"
    SOCIAL_MEDIA = "social_media"


class Copywriting(BaseModel):
    """文案生成结果"""
    title: str
    description: str
    hashtags: List[str]
    highlights: List[str]
    style: CopywritingStyle
    target_audience: str
    call_to_action: Optional[str] = None


class VideoAnalysisResult(BaseModel):
    """视频分析完整结果"""
    task_id: str
    video_info: VideoInfo
    total_frames_extracted: int
    unique_frames_clustered: int
    scenes: List[Scene]
    script: List[ScriptSection]
    copywriting: Copywriting
    processing_time: float  # 秒
    created_at: datetime


class UploadResponse(BaseModel):
    """上传响应"""
    task_id: str
    status: TaskStatus
    message: str
    estimated_time: Optional[float] = None


class TaskStatusResponse(BaseModel):
    """任务状态响应"""
    task_id: str
    status: TaskStatus
    progress: float  # 0-100
    message: str
    result: Optional[VideoAnalysisResult] = None
    error: Optional[str] = None


class ErrorResponse(BaseModel):
    """错误响应"""
    detail: str
    error_code: str
    timestamp: datetime = Field(default_factory=datetime.now)


class ShotCopy(BaseModel):
    """单个镜头文案"""
    shot_index: int
    frame_path: str
    frame_name: str
    shot_description: str  # 镜头画面描述
    narration: str  # 旁白文案
    camera_movement: str  # 运镜建议
    transition: str  # 转场建议
    objects: List[str] = []
    emotions: List[str] = []
    colors: List[str] = []
    keywords: List[str] = []
    confidence: float = 0.0


class ShotCopyResult(BaseModel):
    """镜头文案完整结果"""
    total_frames: int
    analyzed_frames: int
    overview: str  # 视频整体概述
    shot_copies: List[ShotCopy]  # 每个镜头的文案
    full_copy: str  # 完整文案文本
    style: str = "detailed"


class AnalyzeFramesRequest(BaseModel):
    """分析帧请求"""
    frame_dir: str  # 帧图片目录路径
    use_ai: bool = True
    style: str = "detailed"  # brief/detailed/creative
    provider: Optional[str] = None  # 指定AI提供商


class AnalyzeFramesResponse(BaseModel):
    """分析帧响应"""
    success: bool
    message: str
    total_frames: int
    analyzed_frames: int
    shot_copy_result: Optional[ShotCopyResult] = None
    error: Optional[str] = None