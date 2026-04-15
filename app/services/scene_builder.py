from typing import List, Dict, Any
from datetime import datetime
from typing import List, Dict, Any, Optional

from app.core.logger import log_info, log_error, log_debug
from app.models.schema import Scene, SceneFrame, ScriptSection
from app.services.cluster import FrameCluster


class SceneBuilder:
    """场景构建服务"""
    
    def __init__(self):
        self.cluster_service = FrameCluster()
    
    def build_scenes_from_frames(
        self, 
        scene_frames: List[SceneFrame],
        min_scene_duration: float = 2.0,
        max_scene_duration: float = 30.0
    ) -> List[Scene]:
        """从帧构建场景"""
        try:
            # 按时间窗口分组帧
            scene_groups = self.cluster_service.group_frames_by_scene(
                scene_frames, 
                time_window=3.0
            )
            
            scenes = []
            
            for scene_id, scene_group in enumerate(scene_groups):
                try:
                    # 计算场景边界
                    start_time, end_time, duration = self.cluster_service.calculate_scene_boundaries(scene_group)
                    
                    # 过滤太短或太长的场景
                    if duration < min_scene_duration:
                        log_debug(f"Scene {scene_id} too short ({duration:.1f}s), skipping")
                        continue
                    
                    if duration > max_scene_duration:
                        # 分割长场景
                        split_scenes = self._split_long_scene(scene_group, max_scene_duration)
                        for split_scene in split_scenes:
                            scenes.append(split_scene)
                        continue
                    
                    # 分析场景内容
                    scene_analysis = self.cluster_service.analyze_scene_content(scene_group)
                    
                    # 选择关键帧（最多3帧）
                    key_frames = self._select_key_frames_for_scene(scene_group, max_frames=3)
                    
                    # 构建场景对象
                    scene = Scene(
                        scene_id=scene_id,
                        start_time=start_time,
                        end_time=end_time,
                        duration=duration,
                        key_frames=key_frames,
                        summary=scene_analysis["summary"],
                        dominant_objects=scene_analysis["dominant_objects"],
                        dominant_colors=scene_analysis["dominant_colors"],
                        emotion_score=scene_analysis["emotion_score"]
                    )
                    
                    scenes.append(scene)
                    log_debug(f"Built scene {scene_id}: {duration:.1f}s, {len(key_frames)} key frames")
                    
                except Exception as e:
                    log_error(f"Failed to build scene {scene_id}: {str(e)}")
                    continue
            
            # 重新编号场景ID
            for i, scene in enumerate(scenes):
                scene.scene_id = i
            
            log_info(f"Built {len(scenes)} scenes from {len(scene_frames)} frames")
            return scenes
            
        except Exception as e:
            log_error(f"Failed to build scenes: {str(e)}")
            return []
    
    def _split_long_scene(
        self, 
        scene_group: List[SceneFrame], 
        max_duration: float
    ) -> List[Scene]:
        """分割长场景"""
        scenes = []
        
        # 按时间排序
        sorted_frames = sorted(scene_group, key=lambda x: x.frame.timestamp)
        
        current_group = []
        scene_id = 0
        
        for frame in sorted_frames:
            current_group.append(frame)
            
            # 检查当前组的时间跨度
            if current_group:
                start_time = min(f.frame.timestamp for f in current_group)
                end_time = max(f.frame.timestamp for f in current_group)
                duration = end_time - start_time
                
                if duration >= max_duration:
                    # 构建场景
                    scene_analysis = self.cluster_service.analyze_scene_content(current_group)
                    key_frames = self._select_key_frames_for_scene(current_group, max_frames=2)
                    
                    scene = Scene(
                        scene_id=scene_id,
                        start_time=start_time,
                        end_time=end_time,
                        duration=duration,
                        key_frames=key_frames,
                        summary=scene_analysis["summary"],
                        dominant_objects=scene_analysis["dominant_objects"],
                        dominant_colors=scene_analysis["dominant_colors"],
                        emotion_score=scene_analysis["emotion_score"]
                    )
                    
                    scenes.append(scene)
                    scene_id += 1
                    current_group = []
        
        # 处理剩余帧
        if current_group:
            start_time = min(f.frame.timestamp for f in current_group)
            end_time = max(f.frame.timestamp for f in current_group)
            duration = end_time - start_time
            
            if duration >= 1.0:  # 至少1秒
                scene_analysis = self.cluster_service.analyze_scene_content(current_group)
                key_frames = self._select_key_frames_for_scene(current_group, max_frames=2)
                
                scene = Scene(
                    scene_id=scene_id,
                    start_time=start_time,
                    end_time=end_time,
                    duration=duration,
                    key_frames=key_frames,
                    summary=scene_analysis["summary"],
                    dominant_objects=scene_analysis["dominant_objects"],
                    dominant_colors=scene_analysis["dominant_colors"],
                    emotion_score=scene_analysis["emotion_score"]
                )
                
                scenes.append(scene)
        
        return scenes
    
    def _select_key_frames_for_scene(
        self, 
        scene_frames: List[SceneFrame], 
        max_frames: int = 3
    ) -> List[SceneFrame]:
        """为场景选择关键帧"""
        if len(scene_frames) <= max_frames:
            return scene_frames
        
        # 按分析置信度排序
        sorted_frames = sorted(scene_frames, key=lambda x: x.analysis.confidence, reverse=True)
        
        # 选择高置信度的帧
        key_frames = sorted_frames[:max_frames]
        
        # 确保时间分布
        if len(key_frames) > 1:
            # 按时间排序
            key_frames.sort(key=lambda x: x.frame.timestamp)
            
            # 如果时间太集中，添加时间上分散的帧
            timestamps = [f.frame.timestamp for f in key_frames]
            time_span = max(timestamps) - min(timestamps)
            
            if time_span < 2.0 and len(scene_frames) > max_frames:
                # 找时间上分散的帧
                all_timestamps = [f.frame.timestamp for f in scene_frames]
                time_step = (max(all_timestamps) - min(all_timestamps)) / (max_frames + 1)
                
                key_frames = []
                for i in range(max_frames):
                    target_time = min(all_timestamps) + (i + 1) * time_step
                    
                    # 找最接近目标时间的帧
                    closest_frame = min(
                        scene_frames, 
                        key=lambda x: abs(x.frame.timestamp - target_time)
                    )
                    key_frames.append(closest_frame)
                
                # 按时间排序
                key_frames.sort(key=lambda x: x.frame.timestamp)
        
        return key_frames
    
    def generate_script_sections(
        self, 
        scenes: List[Scene],
        style: str = "detailed"
    ) -> List[ScriptSection]:
        """生成分镜脚本"""
        script_sections = []
        
        for scene in scenes:
            try:
                # 格式化时间范围
                start_str = self._format_timestamp(scene.start_time)
                end_str = self._format_timestamp(scene.end_time)
                time_range = f"{start_str}-{end_str}"
                
                # 生成视觉描述
                visual_description = self._generate_visual_description(scene, style)
                
                # 生成音频描述
                audio_description = self._generate_audio_description(scene)
                
                # 提取角色
                characters = self._extract_characters(scene)
                
                # 推断位置
                location = self._infer_location(scene)
                
                # 推断情绪
                mood = self._infer_mood(scene)
                
                # 构建分镜段落
                script_section = ScriptSection(
                    scene_id=scene.scene_id,
                    time_range=time_range,
                    visual_description=visual_description,
                    audio_description=audio_description,
                    characters=characters,
                    location=location,
                    mood=mood,
                    duration=scene.duration
                )
                
                script_sections.append(script_section)
                
            except Exception as e:
                log_error(f"Failed to generate script section for scene {scene.scene_id}: {str(e)}")
                continue
        
        log_info(f"Generated {len(script_sections)} script sections")
        return script_sections
    
    def _format_timestamp(self, seconds: float) -> str:
        """格式化时间戳"""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    
    def _generate_visual_description(self, scene: Scene, style: str) -> str:
        """生成视觉描述"""
        if style == "brief":
            return f"{scene.summary}，主要物体：{'、'.join(scene.dominant_objects[:3])}"
        
        elif style == "detailed":
            # 使用关键帧分析
            descriptions = []
            for i, key_frame in enumerate(scene.key_frames[:2]):
                frame_desc = key_frame.analysis.description
                if frame_desc:
                    time_pos = scene.start_time + (i / len(scene.key_frames)) * scene.duration
                    time_str = self._format_timestamp(time_pos)
                    descriptions.append(f"{time_str}: {frame_desc}")
            
            if descriptions:
                return " | ".join(descriptions)
            else:
                return scene.summary
        
        else:
            return scene.summary
    
    def _generate_audio_description(self, scene: Scene) -> str:
        """生成音频描述"""
        # 基于场景内容推断可能的音频
        emotions = list(scene.emotion_score.keys())
        
        if "欢快" in emotions or "活泼" in emotions:
            return "轻快的背景音乐，可能有人声或环境声"
        elif "沉重" in emotions or "阴暗" in emotions:
            return "低沉的背景音乐，紧张的音效"
        elif "平静" in emotions:
            return "柔和的背景音乐，自然的环境声"
        else:
            return "适当的背景音乐和环境声"
    
    def _extract_characters(self, scene: Scene) -> List[str]:
        """提取角色"""
        characters = []
        
        for obj in scene.dominant_objects:
            if any(keyword in obj.lower() for keyword in ["人", "人物", "角色", "演员", "主角"]):
                characters.append(obj)
            elif "face" in obj.lower() or "person" in obj.lower():
                characters.append("人物")
        
        if not characters:
            characters = ["未识别到明确角色"]
        
        return characters[:3]  # 最多返回3个
    
    def _infer_location(self, scene: Scene) -> str:
        """推断位置"""
        objects = scene.dominant_objects
        
        location_keywords = {
            "室内": ["房间", "室内", "客厅", "卧室", "办公室", "厨房", "建筑"],
            "室外": ["户外", "天空", "云", "太阳", "月亮", "星星", "自然"],
            "城市": ["街道", "建筑", "车辆", "城市", "高楼", "交通"],
            "自然": ["树木", "花草", "山水", "河流", "海洋", "森林", "山脉"],
        }
        
        for location, keywords in location_keywords.items():
            for obj in objects:
                obj_lower = obj.lower()
                for keyword in keywords:
                    if keyword in obj_lower:
                        return location
        
        return "未明确位置"
    
    def _infer_mood(self, scene: Scene) -> str:
        """推断情绪"""
        if not scene.emotion_score:
            return "中性"
        
        # 获取最高分的情绪
        top_emotion = max(scene.emotion_score.items(), key=lambda x: x[1])
        
        emotion_map = {
            "欢快": "愉快",
            "活泼": "活泼",
            "明亮": "明亮",
            "温暖": "温暖",
            "冷静": "冷静",
            "柔和": "柔和",
            "平静": "平静",
            "阴暗": "阴暗",
            "沉重": "沉重",
        }
        
        return emotion_map.get(top_emotion[0], "中性")