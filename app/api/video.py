import uuid
import asyncio
from pathlib import Path
from typing import Dict, Any, Optional
from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse

from app.core.logger import log_info, log_error, log_warning, log_debug
from app.core.config import settings
from app.utils.file import FileUtils
from app.utils.ffmpeg import FFmpegWrapper
from app.services.frame_extractor import FrameExtractor
from app.services.image_analyzer import ImageAnalyzer
from app.services.cluster import FrameCluster
from app.services.scene_builder import SceneBuilder
from app.services.copywriter import Copywriter
from app.services.shot_copywriter import ShotCopywriter
from app.models.schema import (
    UploadResponse, TaskStatusResponse, TaskStatus,
    VideoAnalysisResult, VideoInfo, CopywritingStyle,
    AnalyzeFramesRequest, AnalyzeFramesResponse, ShotCopyResult
)

router = APIRouter(prefix="/api/video", tags=["video"])

# 内存中的任务存储（生产环境应使用数据库或Redis）
tasks: Dict[str, Dict[str, Any]] = {}


@router.post("/upload", response_model=UploadResponse)
async def upload_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    style: CopywritingStyle = CopywritingStyle.MARKETING,
    target_audience: str = "普通观众"
):
    """上传视频并开始分析"""
    try:
        # 生成任务ID
        task_id = str(uuid.uuid4())
        
        # 检查文件扩展名（简单的扩展名检查，因为文件还没有保存）
        file_ext = Path(file.filename).suffix.lower()
        if file_ext not in settings.SUPPORTED_VIDEO_FORMATS:
            log_error(f"文件扩展名不支持: {file.filename}, 扩展名: {file_ext}, 支持的格式: {settings.SUPPORTED_VIDEO_FORMATS}")
            raise HTTPException(
                status_code=400,
                detail=f"不支持的文件类型。支持的类型：{', '.join(settings.SUPPORTED_VIDEO_FORMATS)}"
            )
        
        # 生成唯一文件名
        unique_filename = FileUtils.generate_unique_filename(file.filename)
        video_path = settings.UPLOAD_DIR / unique_filename
        
        # 保存上传的文件
        if not FileUtils.save_uploaded_file(file, video_path):
            raise HTTPException(status_code=500, detail="文件保存失败")
        
        # 验证视频文件
        is_valid, error_msg = FileUtils.validate_video_file(video_path)
        if not is_valid:
            video_path.unlink(missing_ok=True)  # 删除无效文件
            raise HTTPException(status_code=400, detail=error_msg)
        
        # 获取视频信息
        video_info_data = FFmpegWrapper.get_video_info(video_path)
        video_info = VideoInfo(
            filename=unique_filename,
            duration=video_info_data['duration'],
            width=video_info_data['width'],
            height=video_info_data['height'],
            fps=video_info_data['fps'],
            format=video_info_data['format'],
            size=video_info_data['size']
        )
        
        # 估算处理时间（简单估算：每帧1秒）
        estimated_frames = min(int(video_info.duration / settings.FRAME_EXTRACT_INTERVAL), settings.MAX_FRAMES)
        estimated_time = estimated_frames * 2  # 每帧约2秒处理时间
        
        # 初始化任务
        tasks[task_id] = {
            "task_id": task_id,
            "status": TaskStatus.PENDING,
            "progress": 0.0,
            "message": "任务已创建",
            "video_path": video_path,
            "video_info": video_info,
            "style": style,
            "target_audience": target_audience,
            "result": None,
            "error": None,
            "created_at": asyncio.get_event_loop().time()
        }
        
        # 在后台启动处理任务
        background_tasks.add_task(
            process_video_task,
            task_id=task_id,
            video_path=video_path,
            video_info=video_info,
            style=style,
            target_audience=target_audience
        )
        
        log_info(f"Video uploaded: {unique_filename}, task_id: {task_id}")
        
        return UploadResponse(
            task_id=task_id,
            status=TaskStatus.PENDING,
            message="视频上传成功，开始处理",
            estimated_time=estimated_time
        )
        
    except HTTPException:
        raise
    except Exception as e:
        log_error(f"Failed to upload video: {str(e)}")
        raise HTTPException(status_code=500, detail=f"上传失败：{str(e)}")


@router.get("/result/{task_id}", response_model=TaskStatusResponse)
async def get_task_result(task_id: str):
    """获取任务结果"""
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    task = tasks[task_id]
    
    return TaskStatusResponse(
        task_id=task_id,
        status=task["status"],
        progress=task["progress"],
        message=task["message"],
        result=task["result"],
        error=task["error"]
    )


@router.get("/tasks")
async def list_tasks(status: Optional[TaskStatus] = None):
    """列出所有任务"""
    if status:
        filtered_tasks = {tid: task for tid, task in tasks.items() if task["status"] == status}
        return {
            "count": len(filtered_tasks),
            "tasks": list(filtered_tasks.values())
        }
    else:
        return {
            "count": len(tasks),
            "tasks": list(tasks.values())
        }


@router.get("/uploaded-files")
async def list_uploaded_files():
    """列出所有已上传的视频文件"""
    try:
        files = []
        
        if settings.UPLOAD_DIR.exists():
            for file_path in settings.UPLOAD_DIR.glob("*"):
                if file_path.is_file() and FileUtils.is_video_file(file_path):
                    stat = file_path.stat()
                    files.append({
                        "filename": file_path.name,
                        "size": stat.st_size,
                        "created": stat.st_ctime,
                        "modified": stat.st_mtime,
                        "path": str(file_path)
                    })
        
        return {
            "count": len(files),
            "files": sorted(files, key=lambda x: x["modified"], reverse=True)
        }
        
    except Exception as e:
        log_error(f"Failed to list uploaded files: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取文件列表失败: {str(e)}")


@router.delete("/task/{task_id}")
async def delete_task(task_id: str):
    """删除任务"""
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    task = tasks.pop(task_id)
    
    # 清理文件
    try:
        video_path = task.get("video_path")
        if video_path and video_path.exists():
            video_path.unlink(missing_ok=True)
            
            # 清理相关帧文件
            frame_dir = settings.FRAME_DIR / video_path.stem
            if frame_dir.exists():
                import shutil
                shutil.rmtree(frame_dir)
    except Exception as e:
        log_error(f"Failed to cleanup files for task {task_id}: {str(e)}")
    
    return {"message": "任务已删除", "task_id": task_id}


async def update_task_progress(task_id: str, progress: float, message: str):
    """更新任务进度"""
    if task_id in tasks:
        tasks[task_id]["progress"] = progress
        tasks[task_id]["message"] = message
        log_debug(f"Task {task_id} progress: {progress}%, message: {message}")


async def process_video_task(
    task_id: str,
    video_path: Path,
    video_info: VideoInfo,
    style: CopywritingStyle,
    target_audience: str
):
    """处理视频任务"""
    try:
        # 更新任务状态
        tasks[task_id]["status"] = TaskStatus.PROCESSING
        await update_task_progress(task_id, 10, "开始处理视频")
        
        # 1. 提取帧
        await update_task_progress(task_id, 20, "提取视频帧")
        frame_extractor = FrameExtractor()
        frames = frame_extractor.extract_frames_from_video(video_path)
        
        if not frames:
            raise ValueError("未能提取到有效帧")
        
        await update_task_progress(task_id, 40, f"已提取{len(frames)}帧，开始分析")
        
        # 2. 分析帧
        image_analyzer = ImageAnalyzer()
        scene_frames = []
        
        for i, frame in enumerate(frames):
            try:
                frame_path = Path(frame.filepath)
                analysis = image_analyzer.analyze_frame(frame_path, use_ai=True)
                
                from app.models.schema import SceneFrame
                scene_frame = SceneFrame(
                    frame=frame,
                    analysis=analysis,
                    cluster_id=0  # 将在聚类后更新
                )
                scene_frames.append(scene_frame)
                
                # 更新进度
                progress = 40 + (i / len(frames)) * 30
                await update_task_progress(task_id, progress, f"分析帧 {i+1}/{len(frames)}")
                
            except Exception as e:
                log_error(f"Failed to analyze frame {frame.frame_id}: {str(e)}")
                continue
        
        if not scene_frames:
            raise ValueError("未能分析任何帧")
        
        await update_task_progress(task_id, 70, f"已分析{len(scene_frames)}帧，开始聚类")
        
        # 3. 帧聚类
        cluster_service = FrameCluster()
        
        # 去重
        unique_frames = cluster_service.remove_similar_frames(
            [sf.frame for sf in scene_frames]
        )
        
        # 更新聚类ID
        frame_id_to_cluster = {frame.frame_id: i for i, frame in enumerate(unique_frames)}
        for scene_frame in scene_frames:
            if scene_frame.frame.frame_id in frame_id_to_cluster:
                scene_frame.cluster_id = frame_id_to_cluster[scene_frame.frame.frame_id]
        
        await update_task_progress(task_id, 80, f"去重后剩余{len(unique_frames)}帧，构建场景")
        
        # 4. 构建场景
        scene_builder = SceneBuilder()
        scenes = scene_builder.build_scenes_from_frames(scene_frames)
        
        if not scenes:
            raise ValueError("未能构建场景")
        
        await update_task_progress(task_id, 85, f"构建了{len(scenes)}个场景，生成脚本")
        
        # 5. 生成脚本
        script_sections = scene_builder.generate_script_sections(scenes)
        
        await update_task_progress(task_id, 90, "脚本生成完成，生成文案")
        
        # 6. 生成文案
        copywriter = Copywriter()
        copywriting = copywriter.generate_copywriting(
            scenes=scenes,
            script_sections=script_sections,
            style=style,
            target_audience=target_audience
        )
        
        await update_task_progress(task_id, 95, "文案生成完成，整理结果")
        
        # 7. 整理结果
        import time
        from datetime import datetime
        processing_time = time.time() - tasks[task_id]["created_at"]
        
        result = VideoAnalysisResult(
            task_id=task_id,
            video_info=video_info,
            total_frames_extracted=len(frames),
            unique_frames_clustered=len(unique_frames),
            scenes=scenes,
            script=script_sections,
            copywriting=copywriting,
            processing_time=processing_time,
            created_at=datetime.now()
        )
        
        # 更新任务结果
        tasks[task_id]["status"] = TaskStatus.COMPLETED
        tasks[task_id]["progress"] = 100.0
        tasks[task_id]["message"] = "处理完成"
        tasks[task_id]["result"] = result
        
        log_info(f"Task {task_id} completed successfully")
        
    except Exception as e:
        log_error(f"Task {task_id} failed: {str(e)}")
        
        # 更新任务状态为失败
        tasks[task_id]["status"] = TaskStatus.FAILED
        tasks[task_id]["progress"] = 0.0
        tasks[task_id]["message"] = f"处理失败：{str(e)}"
        tasks[task_id]["error"] = str(e)


@router.post("/analyze-frames", response_model=AnalyzeFramesResponse)
async def analyze_frames(request: AnalyzeFramesRequest):
    """
    分析已有的帧图片，生成镜头文案
    
    流程：
    1. 读取指定目录下的帧图片
    2. 调用第三方API分析每帧内容
    3. 整合分析结果，生成镜头文案
    
    Args:
        request: 分析请求参数
    
    Returns:
        包含镜头文案的分析结果
    """
    try:
        frame_dir = Path(request.frame_dir)
        
        # 验证目录
        if not frame_dir.exists():
            # 尝试相对于FRAME_DIR的路径
            abs_dir = settings.FRAME_DIR / request.frame_dir
            if abs_dir.exists():
                frame_dir = abs_dir
            else:
                raise HTTPException(
                    status_code=404, 
                    detail=f"帧图片目录不存在: {request.frame_dir}"
                )
        
        # 收集帧图片
        image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.webp'}
        frame_paths = sorted([
            p for p in frame_dir.iterdir() 
            if p.is_file() and p.suffix.lower() in image_extensions
        ])
        
        if not frame_paths:
            raise HTTPException(
                status_code=404, 
                detail=f"目录中没有找到图片文件: {frame_dir}"
            )
        
        log_info(f"开始分析帧图片: 目录={frame_dir}, 帧数={len(frame_paths)}, AI={request.use_ai}, 风格={request.style}")
        
        # 创建镜头文案生成器
        shot_copywriter = ShotCopywriter(provider=request.provider)
        
        # 一站式处理：帧图片 → 分析 → 镜头文案
        result = shot_copywriter.process_frames_to_copy(
            frame_paths=frame_paths,
            use_ai=request.use_ai,
            style=request.style
        )
        
        log_info(f"帧分析完成: {result.analyzed_frames}/{result.total_frames} 帧已分析")
        
        return AnalyzeFramesResponse(
            success=True,
            message=f"成功分析 {result.analyzed_frames}/{result.total_frames} 帧并生成镜头文案",
            total_frames=result.total_frames,
            analyzed_frames=result.analyzed_frames,
            shot_copy_result=result
        )
        
    except HTTPException:
        raise
    except Exception as e:
        log_error(f"分析帧失败: {str(e)}")
        return AnalyzeFramesResponse(
            success=False,
            message=f"分析帧失败: {str(e)}",
            total_frames=0,
            analyzed_frames=0,
            error=str(e)
        )


@router.get("/analyze-frames-status")
async def get_analyze_status():
    """获取AI分析服务状态"""
    try:
        from app.services.image_analyzer import get_image_analyzer
        analyzer = get_image_analyzer()
        
        available_providers = analyzer.get_available_providers()
        
        return {
            "available_providers": available_providers,
            "ai_analysis_enabled": settings.AI_ANALYSIS_ENABLED,
            "default_provider": available_providers[0] if available_providers else None,
            "status": "ready" if available_providers else "no_providers"
        }
    except Exception as e:
        log_error(f"获取分析状态失败: {str(e)}")
        return {
            "available_providers": [],
            "ai_analysis_enabled": False,
            "status": "error",
            "error": str(e)
        }


@router.post("/extract-frame")
async def extract_video_frame(
    file: Optional[UploadFile] = File(None),
    filename: Optional[str] = None,
    timestamp: float = 2.0
):
    """
    上传视频并截取指定时间点的帧
    
    Args:
        file: 视频文件（可选，与filename二选一）
        filename: 已上传的文件名（可选，与file二选一）
        timestamp: 时间点（秒），默认第2秒
    
    Returns:
        包含图片信息的JSON响应
    """
    try:
        # 参数验证
        if file and filename:
            raise HTTPException(status_code=400, detail="不能同时提供file和filename参数")
        if not file and not filename:
            raise HTTPException(status_code=400, detail="必须提供file或filename参数")
        
        if file:
            log_info(f"提取视频帧请求（新上传）: {file.filename}, 时间点: {timestamp}s")
            
            # 验证文件类型
            if not FileUtils.is_video_file(Path(file.filename)):
                raise HTTPException(
                    status_code=400,
                    detail=f"不支持的文件类型。支持的类型：{', '.join(settings.SUPPORTED_VIDEO_FORMATS)}"
                )
            
            # 生成唯一文件名
            unique_filename = FileUtils.generate_unique_filename(file.filename, "video")
            video_path = settings.UPLOAD_DIR / unique_filename
            
            # 保存上传的文件
            if not FileUtils.save_uploaded_file(file, video_path):
                raise HTTPException(status_code=500, detail="文件保存失败")
            
            # 验证视频文件
            is_valid, error_msg = FileUtils.validate_video_file(video_path)
            if not is_valid:
                video_path.unlink(missing_ok=True)  # 删除无效文件
                raise HTTPException(status_code=400, detail=error_msg)
        else:
            log_info(f"提取视频帧请求（已上传）: {filename}, 时间点: {timestamp}s")
            
            # 使用已上传的文件
            video_path = settings.UPLOAD_DIR / filename
            if not video_path.exists():
                raise HTTPException(status_code=404, detail=f"文件不存在: {filename}")
            
            unique_filename = filename
            
            # 验证视频文件
            is_valid, error_msg = FileUtils.validate_video_file(video_path)
            if not is_valid:
                raise HTTPException(status_code=400, detail=error_msg)
        
        # 获取视频信息
        video_info = FFmpegWrapper.get_video_info(video_path)
        
        # 检查时间点是否在视频时长范围内
        if timestamp > video_info['duration']:
            timestamp = min(timestamp, video_info['duration'] - 0.5)
            if timestamp < 0:
                timestamp = 0.0
            log_warning(f"时间点超出视频时长，调整为: {timestamp}s")
        
        # 创建缩略图目录
        thumbnail_dir = settings.UPLOAD_DIR / "thumbnails"
        thumbnail_dir.mkdir(parents=True, exist_ok=True)
        
        # 生成缩略图文件名
        timestamp_str = f"{timestamp:.1f}".replace('.', '_')
        thumbnail_filename = f"{unique_filename.split('.')[0]}_at_{timestamp_str}s.jpg"
        thumbnail_path = thumbnail_dir / thumbnail_filename
        
        # 截取指定时间点的帧
        result = FFmpegWrapper.extract_frame_at_time(
            video_path=video_path,
            output_path=thumbnail_path,
            timestamp=timestamp,
            quality=2
        )
        
        if not result.get('success', False):
            raise HTTPException(status_code=500, detail=f"截图失败: {result.get('error', '未知错误')}")
        
        # 构建响应数据
        response_data = {
            "success": True,
            "message": "视频帧截取成功",
            "data": {
                "video_info": {
                    "filename": unique_filename,
                    "duration": video_info['duration'],
                    "width": video_info['width'],
                    "height": video_info['height'],
                    "format": video_info['format'],
                    "size": video_info['size']
                },
                "frame_info": {
                    "timestamp": timestamp,
                    "image_path": str(thumbnail_path.relative_to(settings.BASE_DIR)),
                    "image_url": f"/uploads/thumbnails/{thumbnail_filename}",
                    "width": result['width'],
                    "height": result['height'],
                    "file_size": result['file_size'],
                    "format": "jpg"
                }
            }
        }
        
        log_info(f"视频帧截取成功: {thumbnail_filename}")
        
        return JSONResponse(content=response_data)
        
    except HTTPException as he:
        log_error(f"视频帧截取HTTP异常: {he.detail}")
        raise
    except Exception as e:
        log_error(f"视频帧截取失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"视频帧截取失败: {str(e)}")


@router.post("/extract-frames")
async def extract_video_frames(
    file: Optional[UploadFile] = File(None),
    filename: Optional[str] = None,
    frame_interval: float = 1.0,
    max_frames: int = 20,
    specific_times: Optional[str] = None
):
    """
    上传视频并提取多个帧
    
    Args:
        file: 视频文件（可选，与filename二选一）
        filename: 已上传的文件名（可选，与file二选一）
        frame_interval: 帧提取间隔（秒），默认1.0
        max_frames: 最大帧数，默认20
        specific_times: 特定时间点（秒），逗号分隔，如 "1,3,5"
    
    Returns:
        包含多个帧图片信息的JSON响应
    """
    try:
        # 参数验证
        if file and filename:
            raise HTTPException(status_code=400, detail="不能同时提供file和filename参数")
        if not file and not filename:
            raise HTTPException(status_code=400, detail="必须提供file或filename参数")
        
        if file:
            log_info(f"提取多个视频帧请求（新上传）: {file.filename}, 间隔: {frame_interval}s, 最大帧数: {max_frames}")
            
            # 详细的文件信息日志
            log_debug(f"文件详情 - 文件名: {file.filename}, 内容类型: {file.content_type}, 文件大小: {file.size if hasattr(file, 'size') else '未知'}")
            
            # 检查文件扩展名（简单的扩展名检查，因为文件还没有保存）
            file_ext = Path(file.filename).suffix.lower()
            if file_ext not in settings.SUPPORTED_VIDEO_FORMATS:
                log_error(f"文件扩展名不支持: {file.filename}, 扩展名: {file_ext}, 支持的格式: {settings.SUPPORTED_VIDEO_FORMATS}")
                raise HTTPException(
                    status_code=400,
                    detail=f"不支持的文件类型。支持的类型：{', '.join(settings.SUPPORTED_VIDEO_FORMATS)}"
                )
            
            # 生成唯一文件名
            unique_filename = FileUtils.generate_unique_filename(file.filename, "video")
            video_path = settings.UPLOAD_DIR / unique_filename
            
            # 保存上传的文件
            if not FileUtils.save_uploaded_file(file, video_path):
                raise HTTPException(status_code=500, detail="文件保存失败")
            
            # 验证视频文件
            is_valid, error_msg = FileUtils.validate_video_file(video_path)
            if not is_valid:
                video_path.unlink(missing_ok=True)  # 删除无效文件
                raise HTTPException(status_code=400, detail=error_msg)
        else:
            log_info(f"提取多个视频帧请求（已上传）: {filename}, 间隔: {frame_interval}s, 最大帧数: {max_frames}")
            
            # 使用已上传的文件
            video_path = settings.UPLOAD_DIR / filename
            if not video_path.exists():
                raise HTTPException(status_code=404, detail=f"文件不存在: {filename}")
            
            unique_filename = filename
            
            # 验证视频文件
            is_valid, error_msg = FileUtils.validate_video_file(video_path)
            if not is_valid:
                raise HTTPException(status_code=400, detail=error_msg)
        
        # 获取视频信息
        video_info = FFmpegWrapper.get_video_info(video_path)
        
        # 创建输出目录
        video_stem = video_path.stem
        frames_dir = settings.FRAME_DIR / video_stem
        frames_dir.mkdir(parents=True, exist_ok=True)
        
        frames_info = []
        
        if specific_times:
            # 提取特定时间点的帧
            try:
                timestamps = [float(t.strip()) for t in specific_times.split(',')]
                # 过滤掉超出视频时长的时间点
                timestamps = [t for t in timestamps if t < video_info['duration']]
                
                if not timestamps:
                    raise HTTPException(status_code=400, detail="所有指定时间点都超出视频时长")
                
                # 提取多个时间点的帧
                results = FFmpegWrapper.extract_multiple_frames(
                    video_path=video_path,
                    timestamps=timestamps,
                    output_dir=frames_dir,
                    quality=2
                )
                
                for i, result in enumerate(results):
                    if result.get('success', False):
                        image_path = Path(result['image_path'])
                        try:
                            relative_path = str(image_path.relative_to(settings.BASE_DIR))
                        except ValueError:
                            # 如果路径不是BASE_DIR的子路径，使用绝对路径
                            relative_path = str(image_path)
                        
                        frames_info.append({
                            "frame_id": f"frame_{i:04d}",
                            "timestamp": timestamps[i],
                            "filename": result['image_name'],
                            "path": relative_path,
                            "url": f"/frames/{video_stem}/{result['image_name']}",
                            "width": result['width'],
                            "height": result['height'],
                            "file_size": result['file_size'],
                            "format": "jpg",
                            "index": i
                        })
                
            except ValueError:
                raise HTTPException(status_code=400, detail="特定时间点格式无效，请使用逗号分隔的数字")
        else:
            # 使用固定间隔提取帧
            frames_data = FFmpegWrapper.extract_frames(
                video_path=video_path,
                output_dir=frames_dir,
                interval=frame_interval,
                max_frames=max_frames
            )
            
            for i, frame_data in enumerate(frames_data):
                frame_path = Path(frame_data['filepath'])
                frame_filename = frame_path.name
                try:
                    relative_path = str(frame_path.relative_to(settings.BASE_DIR))
                except ValueError:
                    # 如果路径不是BASE_DIR的子路径，使用绝对路径
                    relative_path = str(frame_path)
                
                frames_info.append({
                    "frame_id": frame_data['frame_id'],
                    "timestamp": frame_data['timestamp'],
                    "filename": frame_filename,
                    "path": relative_path,
                    "url": f"/frames/{video_stem}/{frame_filename}",
                    "width": frame_data['width'],
                    "height": frame_data['height'],
                    "format": "jpg",
                    "index": i
                })
        
        # 构建响应数据
        response_data = {
            "success": True,
            "message": f"成功提取{len(frames_info)}个视频帧",
            "video_info": {
                "filename": unique_filename,
                "duration": video_info['duration'],
                "width": video_info['width'],
                "height": video_info['height'],
                "format": video_info['format'],
                "size": video_info['size']
            },
            "frames": frames_info,
            "total_frames": len(frames_info)
        }
        
        log_info(f"成功提取{len(frames_info)}个视频帧从: {unique_filename}")
        
        return JSONResponse(content=response_data)
        
    except HTTPException as he:
        log_error(f"提取多个视频帧HTTP异常: {he.detail}")
        raise
    except Exception as e:
        log_error(f"提取多个视频帧失败: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"提取多个视频帧失败: {str(e)}")