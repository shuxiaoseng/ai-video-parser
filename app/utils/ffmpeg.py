import subprocess
import json
from pathlib import Path
from typing import Optional, Dict, Any, Tuple, List
from datetime import datetime
import ffmpeg

from app.core.logger import log_error, log_info, log_debug


class FFmpegWrapper:
    """FFmpeg封装工具类"""
    
    @staticmethod
    def get_video_info(video_path: Path) -> Dict[str, Any]:
        """获取视频信息"""
        try:
            probe = ffmpeg.probe(str(video_path))
            video_stream = next(
                (stream for stream in probe['streams'] if stream['codec_type'] == 'video'),
                None
            )
            
            if not video_stream:
                raise ValueError("No video stream found")
            
            return {
                'duration': float(probe['format']['duration']),
                'width': int(video_stream['width']),
                'height': int(video_stream['height']),
                'fps': eval(video_stream['r']) if 'r' in video_stream else 30.0,
                'format': probe['format']['format_name'],
                'size': int(probe['format']['size']),
                'codec': video_stream.get('codec_name', 'unknown'),
                'bitrate': int(probe['format'].get('bit_rate', 0)),
            }
            
        except Exception as e:
            log_error(f"Failed to get video info for {video_path}: {str(e)}")
            raise
    
    @staticmethod
    def extract_frames(
        video_path: Path,
        output_dir: Path,
        interval: float = 1.0,
        max_frames: int = 100
    ) -> List[Dict[str, Any]]:
        """提取视频帧"""
        try:
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # 获取视频信息
            video_info = FFmpegWrapper.get_video_info(video_path)
            duration = video_info['duration']
            
            # 计算实际提取的帧数
            total_frames = min(int(duration / interval), max_frames)
            
            if total_frames <= 0:
                raise ValueError("Video duration too short or interval too large")
            
            frames_info = []
            
            for i in range(total_frames):
                timestamp = i * interval
                output_file = output_dir / f"frame_{i:04d}_{timestamp:.1f}s.jpg"
                
                try:
                    (
                        ffmpeg
                        .input(str(video_path), ss=timestamp)
                        .output(str(output_file), vframes=1, qscale=2)
                        .overwrite_output()
                        .run(capture_stdout=True, capture_stderr=True)
                    )
                    
                    # 获取帧图像信息
                    frame_info = {
                        'frame_id': f"frame_{i:04d}",
                        'timestamp': timestamp,
                        'filepath': str(output_file),
                        'width': video_info['width'],
                        'height': video_info['height'],
                    }
                    frames_info.append(frame_info)
                    
                    log_debug(f"Extracted frame {i+1}/{total_frames} at {timestamp:.1f}s")
                    
                except Exception as e:
                    log_error(f"Failed to extract frame at {timestamp}s: {str(e)}")
                    continue
            
            log_info(f"Successfully extracted {len(frames_info)} frames from {video_path.name}")
            return frames_info
            
        except Exception as e:
            log_error(f"Failed to extract frames from {video_path}: {str(e)}")
            raise
    
    @staticmethod
    def create_video_thumbnail(
        video_path: Path,
        output_path: Path,
        timestamp: float = 0.0
    ) -> bool:
        """创建视频缩略图"""
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            (
                ffmpeg
                .input(str(video_path), ss=timestamp)
                .output(str(output_path), vframes=1, qscale=2, s='320x180')
                .overwrite_output()
                .run(capture_stdout=True, capture_stderr=True)
            )
            
            log_info(f"Created thumbnail at {output_path}")
            return True
            
        except Exception as e:
            log_error(f"Failed to create thumbnail: {str(e)}")
            return False
    
    @staticmethod
    def convert_video_format(
        input_path: Path,
        output_path: Path,
        format: str = 'mp4'
    ) -> bool:
        """转换视频格式"""
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            (
                ffmpeg
                .input(str(input_path))
                .output(str(output_path))
                .overwrite_output()
                .run(capture_stdout=True, capture_stderr=True)
            )
            
            log_info(f"Converted {input_path} to {output_path}")
            return True
            
        except Exception as e:
            log_error(f"Failed to convert video format: {str(e)}")
            return False
    
    @staticmethod
    def extract_audio(
        video_path: Path,
        output_path: Path,
        format: str = 'mp3'
    ) -> bool:
        """提取音频"""
        try:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            (
                ffmpeg
                .input(str(video_path))
                .output(str(output_path), acodec='libmp3lame', audio_bitrate='192k')
                .overwrite_output()
                .run(capture_stdout=True, capture_stderr=True)
            )
            
            log_info(f"Extracted audio to {output_path}")
            return True
            
        except Exception as e:
            log_error(f"Failed to extract audio: {str(e)}")
            return False
    
    @staticmethod
    def extract_frame_at_time(
        video_path: Path,
        output_path: Optional[Path] = None,
        timestamp: float = 2.0,
        quality: int = 2
    ) -> Dict[str, Any]:
        """
        在指定时间点截取视频帧
        
        Args:
            video_path: 视频文件路径
            output_path: 输出图片路径，如果为None则自动生成
            timestamp: 时间点（秒），默认第2秒
            quality: 图片质量，1-31，值越小质量越高，默认2
        
        Returns:
            包含图片信息的字典
        """
        try:
            if output_path is None:
                # 自动生成输出路径
                output_dir = video_path.parent / "thumbnails"
                output_dir.mkdir(parents=True, exist_ok=True)
                
                timestamp_str = f"{timestamp:.1f}".replace('.', '_')
                output_path = output_dir / f"{video_path.stem}_at_{timestamp_str}s.jpg"
            else:
                output_path.parent.mkdir(parents=True, exist_ok=True)
            
            # 使用ffmpeg截取指定时间点的帧
            (
                ffmpeg
                .input(str(video_path), ss=timestamp)  # ss参数指定时间点
                .output(str(output_path), vframes=1, qscale=quality)  # vframes=1表示只取一帧
                .overwrite_output()
                .run(capture_stdout=True, capture_stderr=True)
            )
            
            # 获取视频信息以知道图片尺寸
            video_info = FFmpegWrapper.get_video_info(video_path)
            
            # 获取图片文件信息
            import os
            file_size = os.path.getsize(output_path)
            
            result = {
                'success': True,
                'timestamp': timestamp,
                'image_path': str(output_path),
                'image_name': output_path.name,
                'video_name': video_path.name,
                'width': video_info['width'],
                'height': video_info['height'],
                'file_size': file_size,
                'format': 'jpg',
                'created_at': datetime.now().isoformat()
            }
            
            log_info(f"Extracted frame at {timestamp}s from {video_path.name} to {output_path.name}")
            return result
            
        except Exception as e:
            log_error(f"Failed to extract frame at {timestamp}s from {video_path}: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'timestamp': timestamp,
                'video_name': video_path.name
            }
    
    @staticmethod
    def extract_multiple_frames(
        video_path: Path,
        timestamps: List[float],
        output_dir: Optional[Path] = None,
        quality: int = 2
    ) -> List[Dict[str, Any]]:
        """
        在多个时间点截取视频帧
        
        Args:
            video_path: 视频文件路径
            timestamps: 时间点列表（秒）
            output_dir: 输出目录，如果为None则自动生成
            quality: 图片质量，1-31，值越小质量越高，默认2
        
        Returns:
            图片信息字典列表
        """
        results = []
        
        if output_dir is None:
            output_dir = video_path.parent / "thumbnails"
        
        output_dir.mkdir(parents=True, exist_ok=True)
        
        for timestamp in timestamps:
            timestamp_str = f"{timestamp:.1f}".replace('.', '_')
            output_path = output_dir / f"{video_path.stem}_at_{timestamp_str}s.jpg"
            
            result = FFmpegWrapper.extract_frame_at_time(
                video_path=video_path,
                output_path=output_path,
                timestamp=timestamp,
                quality=quality
            )
            
            results.append(result)
            
        log_info(f"Extracted {len([r for r in results if r['success']])} frames from {video_path.name}")
        return results