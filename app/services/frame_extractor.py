import concurrent.futures
from pathlib import Path
from typing import List, Dict, Any, Optional
import cv2
import numpy as np

from app.core.logger import log_info, log_error, log_debug
from app.core.config import settings
from app.utils.ffmpeg import FFmpegWrapper
from app.models.schema import FrameInfo


class FrameExtractor:
    """帧提取服务"""
    
    def __init__(self):
        self.max_workers = 4  # 并发线程数
    
    def extract_frames_from_video(
        self,
        video_path: Path,
        output_dir: Optional[Path] = None,
        interval: Optional[float] = None,
        max_frames: Optional[int] = None
    ) -> List[FrameInfo]:
        """从视频提取帧"""
        try:
            if output_dir is None:
                output_dir = settings.FRAME_DIR / video_path.stem
            
            if interval is None:
                interval = settings.FRAME_EXTRACT_INTERVAL
            
            if max_frames is None:
                max_frames = settings.MAX_FRAMES
            
            log_info(f"Extracting frames from {video_path.name} with interval {interval}s")
            
            # 使用FFmpeg提取帧
            frames_data = FFmpegWrapper.extract_frames(
                video_path=video_path,
                output_dir=output_dir,
                interval=interval,
                max_frames=max_frames
            )
            
            # 转换为FrameInfo对象
            frames = []
            for frame_data in frames_data:
                frame_info = FrameInfo(
                    frame_id=frame_data['frame_id'],
                    timestamp=frame_data['timestamp'],
                    filepath=frame_data['filepath'],
                    width=frame_data['width'],
                    height=frame_data['height']
                )
                frames.append(frame_info)
            
            log_info(f"Successfully extracted {len(frames)} frames")
            return frames
            
        except Exception as e:
            log_error(f"Failed to extract frames from {video_path}: {str(e)}")
            raise
    
    def extract_keyframes(
        self,
        video_path: Path,
        output_dir: Optional[Path] = None,
        method: str = 'diff'
    ) -> List[FrameInfo]:
        """提取关键帧（基于内容变化）"""
        try:
            if output_dir is None:
                output_dir = settings.FRAME_DIR / video_path.stem / "keyframes"
            
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # 使用OpenCV读取视频
            cap = cv2.VideoCapture(str(video_path))
            if not cap.isOpened():
                raise ValueError(f"Cannot open video file: {video_path}")
            
            fps = cap.get(cv2.CAP_PROP_FPS)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            duration = total_frames / fps if fps > 0 else 0
            
            log_info(f"Video: {video_path.name}, FPS: {fps}, Total frames: {total_frames}")
            
            frames = []
            prev_frame = None
            frame_count = 0
            keyframe_count = 0
            
            # 关键帧检测阈值
            diff_threshold = 30.0  # 帧间差异阈值
            min_interval = int(fps * 1.0)  # 最小关键帧间隔（1秒）
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                frame_count += 1
                timestamp = frame_count / fps if fps > 0 else 0
                
                # 转换为灰度图
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                
                # 计算帧间差异
                if prev_frame is not None:
                    frame_diff = cv2.absdiff(gray, prev_frame)
                    diff_score = np.mean(frame_diff)
                    
                    # 如果差异超过阈值且满足最小间隔，保存为关键帧
                    if diff_score > diff_threshold and (keyframe_count == 0 or 
                                                       frame_count - frames[-1].frame_count > min_interval):
                        # 保存关键帧
                        frame_file = output_dir / f"keyframe_{keyframe_count:04d}_{timestamp:.1f}s.jpg"
                        cv2.imwrite(str(frame_file), frame)
                        
                        frame_info = FrameInfo(
                            frame_id=f"keyframe_{keyframe_count:04d}",
                            timestamp=timestamp,
                            filepath=str(frame_file),
                            width=frame.shape[1],
                            height=frame.shape[0]
                        )
                        frames.append(frame_info)
                        keyframe_count += 1
                        
                        log_debug(f"Keyframe detected at {timestamp:.1f}s, diff: {diff_score:.2f}")
                
                prev_frame = gray
                
                # 进度显示
                if frame_count % 100 == 0:
                    log_debug(f"Processed {frame_count}/{total_frames} frames")
            
            cap.release()
            
            log_info(f"Extracted {len(frames)} keyframes from {video_path.name}")
            return frames
            
        except Exception as e:
            log_error(f"Failed to extract keyframes from {video_path}: {str(e)}")
            raise
    
    def get_frame_features(self, frame_path: Path) -> np.ndarray:
        """获取帧特征向量"""
        try:
            # 读取图像
            image = cv2.imread(str(frame_path))
            if image is None:
                raise ValueError(f"Cannot read image: {frame_path}")
            
            # 调整大小
            image = cv2.resize(image, (224, 224))
            
            # 转换为HSV颜色空间
            hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
            
            # 计算颜色直方图
            hist_hue = cv2.calcHist([hsv], [0], None, [16], [0, 180])
            hist_sat = cv2.calcHist([hsv], [1], None, [8], [0, 256])
            hist_val = cv2.calcHist([hsv], [2], None, [8], [0, 256])
            
            # 归一化
            cv2.normalize(hist_hue, hist_hue, 0, 1, cv2.NORM_MINMAX)
            cv2.normalize(hist_sat, hist_sat, 0, 1, cv2.NORM_MINMAX)
            cv2.normalize(hist_val, hist_val, 0, 1, cv2.NORM_MINMAX)
            
            # 合并特征
            features = np.concatenate([hist_hue.flatten(), hist_sat.flatten(), hist_val.flatten()])
            
            return features
            
        except Exception as e:
            log_error(f"Failed to extract features from {frame_path}: {str(e)}")
            raise


# 导入Optional（需要在类定义后导入）
from typing import Optional