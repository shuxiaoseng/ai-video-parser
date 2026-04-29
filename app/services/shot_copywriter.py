"""
镜头文案生成服务

核心流程：
1. 接收一组帧图片
2. 调用第三方API逐帧分析
3. 将分析结果整合
4. 生成完整的镜头文案
"""
import json
import time
from pathlib import Path
from typing import List, Dict, Any, Optional

from app.core.logger import log_info, log_error, log_debug, log_warning
from app.core.config import settings
from app.models.schema import (
    FrameInfo, SceneAnalysis, SceneFrame,
    ShotCopy, ShotCopyResult
)
from app.services.image_analyzer import ImageAnalyzer


class ShotCopywriter:
    """镜头文案生成器"""
    
    def __init__(self, provider: Optional[str] = None):
        """
        初始化镜头文案生成器
        
        Args:
            provider: 指定AI提供商，None则自动选择
        """
        self.image_analyzer = ImageAnalyzer()
        self.provider = provider
    
    def analyze_frames(
        self,
        frame_paths: List[Path],
        use_ai: bool = True
    ) -> List[Dict[str, Any]]:
        """
        分析一组帧图片
        
        Args:
            frame_paths: 帧图片路径列表
            use_ai: 是否使用AI分析
            
        Returns:
            每帧的分析结果列表
        """
        results = []
        
        log_info(f"开始分析 {len(frame_paths)} 帧图片, AI模式: {use_ai}")
        
        for i, frame_path in enumerate(frame_paths):
            try:
                if not frame_path.exists():
                    log_warning(f"帧图片不存在: {frame_path}")
                    results.append(self._empty_analysis(str(frame_path), f"文件不存在"))
                    continue
                
                # 调用图像分析
                if self.provider:
                    analysis = self.image_analyzer.analyze_with_provider(frame_path, self.provider)
                else:
                    analysis = self.image_analyzer.analyze_frame(frame_path, use_ai=use_ai)
                
                result = {
                    "frame_path": str(frame_path),
                    "frame_name": frame_path.name,
                    "index": i,
                    "description": analysis.description,
                    "objects": analysis.objects,
                    "actions": analysis.actions,
                    "emotions": analysis.emotions,
                    "colors": analysis.colors,
                    "keywords": analysis.keywords,
                    "confidence": analysis.confidence,
                    "success": True
                }
                
                results.append(result)
                log_debug(f"分析帧 {i+1}/{len(frame_paths)}: {frame_path.name} - {analysis.description[:30]}...")
                
                # API调用间隔，避免速率限制
                if use_ai and i < len(frame_paths) - 1:
                    time.sleep(0.5)
                    
            except Exception as e:
                log_error(f"分析帧失败 {frame_path}: {str(e)}")
                results.append(self._empty_analysis(str(frame_path), str(e)))
        
        successful = sum(1 for r in results if r.get("success", False))
        log_info(f"帧分析完成: {successful}/{len(frame_paths)} 成功")
        
        return results
    
    def generate_shot_copy(
        self,
        frame_analyses: List[Dict[str, Any]],
        style: str = "detailed",
        language: str = "zh"
    ) -> ShotCopyResult:
        """
        根据帧分析结果生成镜头文案
        
        Args:
            frame_analyses: 帧分析结果列表
            style: 文案风格 (brief/detailed/creative)
            language: 语言 (zh/en)
            
        Returns:
            镜头文案结果
        """
        log_info(f"开始生成镜头文案, 风格: {style}, 帧数: {len(frame_analyses)}")
        
        # 1. 过滤有效分析结果
        valid_analyses = [a for a in frame_analyses if a.get("success", False)]
        
        if not valid_analyses:
            log_warning("没有有效的帧分析结果，返回空文案")
            return self._empty_shot_copy_result(len(frame_analyses))
        
        # 2. 为每帧生成镜头描述
        shot_copies = []
        for i, analysis in enumerate(valid_analyses):
            shot_copy = self._generate_single_shot(analysis, i, style)
            shot_copies.append(shot_copy)
        
        # 3. 生成整体视频概述
        overview = self._generate_overview(valid_analyses, style)
        
        # 4. 生成整体文案
        full_copy = self._generate_full_copy(shot_copies, overview, style)
        
        result = ShotCopyResult(
            total_frames=len(frame_analyses),
            analyzed_frames=len(valid_analyses),
            overview=overview,
            shot_copies=shot_copies,
            full_copy=full_copy,
            style=style
        )
        
        log_info(f"镜头文案生成完成: {len(shot_copies)} 个镜头")
        return result
    
    def _generate_single_shot(
        self,
        analysis: Dict[str, Any],
        index: int,
        style: str
    ) -> ShotCopy:
        """为单帧生成镜头文案"""
        description = analysis.get("description", "")
        objects = analysis.get("objects", [])
        actions = analysis.get("actions", [])
        emotions = analysis.get("emotions", [])
        colors = analysis.get("colors", [])
        keywords = analysis.get("keywords", [])
        confidence = analysis.get("confidence", 0.0)
        
        # 根据风格生成不同详细程度的文案
        if style == "brief":
            shot_description = self._brief_shot_description(description, objects, emotions)
            narration = self._brief_narration(description, objects)
        elif style == "creative":
            shot_description = self._creative_shot_description(description, objects, emotions, colors)
            narration = self._creative_narration(description, objects, emotions)
        else:  # detailed
            shot_description = self._detailed_shot_description(description, objects, actions, emotions, colors)
            narration = self._detailed_narration(description, objects, actions, emotions)
        
        # 镜头运动建议
        camera_movement = self._suggest_camera_movement(analysis)
        
        # 转场建议
        transition = self._suggest_transition(analysis, index)
        
        return ShotCopy(
            shot_index=index,
            frame_path=analysis.get("frame_path", ""),
            frame_name=analysis.get("frame_name", ""),
            shot_description=shot_description,
            narration=narration,
            camera_movement=camera_movement,
            transition=transition,
            objects=objects,
            emotions=emotions,
            colors=colors,
            keywords=keywords,
            confidence=confidence
        )
    
    def _brief_shot_description(self, description: str, objects: List[str], emotions: List[str]) -> str:
        """简洁镜头描述"""
        parts = []
        if objects:
            parts.append(f"画面中{'有' + '、'.join(objects[:3])}")
        if emotions:
            parts.append(f"氛围{'、'.join(emotions[:2])}")
        if not parts:
            parts.append(description[:50] if description else "画面内容")
        return "，".join(parts)
    
    def _detailed_shot_description(
        self, description: str, objects: List[str], 
        actions: List[str], emotions: List[str], colors: List[str]
    ) -> str:
        """详细镜头描述"""
        parts = []
        
        # 场景描述
        if description:
            parts.append(description)
        
        # 物体描述
        if objects:
            obj_str = "、".join(objects[:5])
            parts.append(f"画面主体为{obj_str}")
        
        # 动作描述
        if actions:
            act_str = "、".join(actions[:3])
            parts.append(f"动作：{act_str}")
        
        # 情绪氛围
        if emotions:
            emo_str = "、".join(emotions[:3])
            parts.append(f"氛围{emo_str}")
        
        # 色彩描述
        if colors:
            color_str = "、".join(colors[:3])
            parts.append(f"色调以{color_str}为主")
        
        return "。".join(parts) if parts else "画面内容待分析"
    
    def _creative_shot_description(
        self, description: str, objects: List[str], 
        emotions: List[str], colors: List[str]
    ) -> str:
        """创意镜头描述"""
        # 基于元素构建更有画面感的描述
        parts = []
        
        if colors and emotions:
            color_str = "、".join(colors[:2])
            emo_str = "、".join(emotions[:2])
            parts.append(f"在{color_str}的色调中，{emo_str}的气息弥漫")
        elif colors:
            parts.append(f"{', '.join(colors[:2])}交织的画面")
        
        if objects:
            obj_str = "、".join(objects[:3])
            parts.append(f"{obj_str}映入眼帘")
        
        if description and not parts:
            parts.append(description)
        
        return "，".join(parts) if parts else "画面流转"
    
    def _brief_narration(self, description: str, objects: List[str]) -> str:
        """简洁旁白"""
        if objects:
            return f"展示{'、'.join(objects[:3])}的画面。"
        return f"{description[:30]}。" if description else "画面展示。"
    
    def _detailed_narration(
        self, description: str, objects: List[str], 
        actions: List[str], emotions: List[str]
    ) -> str:
        """详细旁白"""
        parts = []
        
        if objects:
            parts.append(f"画面中可以看到{'、'.join(objects[:4])}")
        
        if actions:
            parts.append(f"正在发生{'、'.join(actions[:3])}")
        
        if emotions:
            parts.append(f"整体氛围{'、'.join(emotions[:2])}")
        
        if not parts and description:
            parts.append(description)
        
        return "，".join(parts) + "。" if parts else "画面内容展示。"
    
    def _creative_narration(
        self, description: str, objects: List[str], emotions: List[str]
    ) -> str:
        """创意旁白"""
        if objects and emotions:
            return f"当{'与'.join(emotions[:2])}相遇，{'、'.join(objects[:3])}诉说着不同的故事。"
        elif objects:
            return f"{'、'.join(objects[:3])}，在光影中静静绽放。"
        return f"{description[:40]}。" if description else "画面如诗。"
    
    def _suggest_camera_movement(self, analysis: Dict[str, Any]) -> str:
        """根据画面内容建议镜头运动"""
        objects = analysis.get("objects", [])
        actions = analysis.get("actions", [])
        emotions = analysis.get("emotions", [])
        
        # 简单规则：根据内容推荐镜头运动
        if any(a in str(actions) for a in ["移动", "行走", "奔跑", "飞行"]):
            return "跟镜头"
        elif any(a in str(actions) for a in ["展示", "呈现", "出现"]):
            return "推镜头"
        elif any(e in str(emotions) for e in ["紧张", "悬疑", "阴暗"]):
            return "手持晃动"
        elif any(e in str(emotions) for e in ["平静", "柔和", "温暖"]):
            return "缓慢平移"
        elif len(objects) > 5:
            return "全景摇镜头"
        else:
            return "固定镜头"
    
    def _suggest_transition(self, analysis: Dict[str, Any], index: int) -> str:
        """建议转场方式"""
        if index == 0:
            return "淡入"
        
        emotions = analysis.get("emotions", [])
        
        if any(e in str(emotions) for e in ["紧张", "悬疑"]):
            return "硬切"
        elif any(e in str(emotions) for e in ["平静", "柔和"]):
            return "叠化"
        else:
            return "直切"
    
    def _generate_overview(self, analyses: List[Dict[str, Any]], style: str) -> str:
        """生成视频整体概述"""
        # 收集所有物体和情绪
        all_objects = []
        all_emotions = []
        all_keywords = []
        
        for a in analyses:
            all_objects.extend(a.get("objects", []))
            all_emotions.extend(a.get("emotions", []))
            all_keywords.extend(a.get("keywords", []))
        
        # 统计频率
        from collections import Counter
        obj_counter = Counter(all_objects)
        emo_counter = Counter(all_emotions)
        kw_counter = Counter(all_keywords)
        
        top_objects = [obj for obj, _ in obj_counter.most_common(5)]
        top_emotions = [emo for emo, _ in emo_counter.most_common(3)]
        top_keywords = [kw for kw, _ in kw_counter.most_common(5)]
        
        if style == "brief":
            overview = f"视频共{len(analyses)}个镜头"
            if top_objects:
                overview += f"，主要展示{'、'.join(top_objects[:3])}"
            overview += "。"
        elif style == "creative":
            overview = f"一段{len(analyses)}个镜头的视觉旅程"
            if top_emotions:
                overview += f"，{'与'.join(top_emotions)}交织"
            if top_objects:
                overview += f"，{'、'.join(top_objects[:3])}贯穿始终"
            overview += "。"
        else:  # detailed
            overview = f"视频共{len(analyses)}个镜头"
            if top_objects:
                overview += f"，主要元素包括{'、'.join(top_objects)}"
            if top_emotions:
                overview += f"，整体氛围{'、'.join(top_emotions)}"
            if top_keywords:
                overview += f"，关键词：{'、'.join(top_keywords)}"
            overview += "。"
        
        return overview
    
    def _generate_full_copy(
        self,
        shot_copies: List[ShotCopy],
        overview: str,
        style: str
    ) -> str:
        """生成完整镜头文案"""
        lines = []
        
        # 标题
        lines.append("=" * 40)
        lines.append("镜头文案")
        lines.append("=" * 40)
        lines.append("")
        
        # 概述
        lines.append(f"【概述】{overview}")
        lines.append("")
        
        # 每个镜头
        for shot in shot_copies:
            lines.append(f"--- 镜头 {shot.shot_index + 1} ---")
            lines.append(f"【画面】{shot.shot_description}")
            lines.append(f"【旁白】{shot.narration}")
            lines.append(f"【运镜】{shot.camera_movement}")
            lines.append(f"【转场】{shot.transition}")
            
            if shot.keywords:
                lines.append(f"【标签】{'、'.join(shot.keywords[:5])}")
            lines.append("")
        
        # 结尾
        lines.append("=" * 40)
        lines.append(f"共 {len(shot_copies)} 个镜头")
        lines.append("=" * 40)
        
        return "\n".join(lines)
    
    def _empty_analysis(self, frame_path: str, error: str) -> Dict[str, Any]:
        """返回空的分析结果"""
        return {
            "frame_path": frame_path,
            "frame_name": Path(frame_path).name if frame_path else "",
            "index": 0,
            "description": f"分析失败: {error}",
            "objects": [],
            "actions": [],
            "emotions": [],
            "colors": [],
            "keywords": [],
            "confidence": 0.0,
            "success": False
        }
    
    def _empty_shot_copy_result(self, total_frames: int) -> ShotCopyResult:
        """返回空的镜头文案结果"""
        return ShotCopyResult(
            total_frames=total_frames,
            analyzed_frames=0,
            overview="无有效分析结果",
            shot_copies=[],
            full_copy="无法生成镜头文案，请检查帧图片是否有效。",
            style="detailed"
        )
    
    def process_frames_to_copy(
        self,
        frame_paths: List[Path],
        use_ai: bool = True,
        style: str = "detailed",
        language: str = "zh"
    ) -> ShotCopyResult:
        """
        一站式处理：帧图片 → 分析 → 镜头文案
        
        Args:
            frame_paths: 帧图片路径列表
            use_ai: 是否使用AI分析
            style: 文案风格
            language: 语言
            
        Returns:
            镜头文案结果
        """
        log_info(f"一站式处理: {len(frame_paths)} 帧图片 → 镜头文案")
        
        # Step 1: 分析帧
        frame_analyses = self.analyze_frames(frame_paths, use_ai=use_ai)
        
        # Step 2: 生成镜头文案
        result = self.generate_shot_copy(frame_analyses, style=style, language=language)
        
        log_info(f"一站式处理完成: {result.analyzed_frames} 帧已分析, {len(result.shot_copies)} 个镜头文案")
        return result
