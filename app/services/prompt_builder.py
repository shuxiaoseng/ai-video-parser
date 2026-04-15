from typing import List, Dict, Any

from app.core.logger import log_info, log_debug
from app.models.schema import Scene, ScriptSection, CopywritingStyle


class PromptBuilder:
    """Prompt构建服务"""
    
    @staticmethod
    def build_scene_analysis_prompt(scene: Scene) -> str:
        """构建场景分析Prompt"""
        prompt = f"""请分析以下视频场景：

场景信息：
- 时间范围：{scene.start_time:.1f}s - {scene.end_time:.1f}s
- 时长：{scene.duration:.1f}秒
- 场景摘要：{scene.summary}
- 主要物体：{', '.join(scene.dominant_objects[:5])}
- 主要颜色：{', '.join(scene.dominant_colors[:3])}
- 情绪分布：{', '.join([f'{k}:{v:.2f}' for k, v in scene.emotion_score.items()][:3])}

请提供：
1. 详细的场景描述
2. 可能的情节发展
3. 适合的背景音乐建议
4. 3-5个关键词标签
"""
        return prompt
    
    @staticmethod
    def build_script_generation_prompt(script_sections: List[ScriptSection]) -> str:
        """构建脚本生成Prompt"""
        prompt = "请根据以下分镜信息生成完整的视频脚本：\n\n"
        
        for section in script_sections:
            prompt += f"""分镜 {section.scene_id + 1}：
- 时间：{section.time_range}
- 视觉：{section.visual_description}
- 音频：{section.audio_description}
- 角色：{', '.join(section.characters)}
- 地点：{section.location}
- 情绪：{section.mood}
- 时长：{section.duration:.1f}秒
\n"""
        
        prompt += """请生成：
1. 完整的叙述性脚本
2. 镜头运动建议（如：推、拉、摇、移）
3. 转场效果建议
4. 音频设计要点
"""
        return prompt
    
    @staticmethod
    def build_copywriting_prompt(
        scenes: List[Scene],
        script_sections: List[ScriptSection],
        style: CopywritingStyle,
        target_audience: str = "普通观众"
    ) -> str:
        """构建文案生成Prompt"""
        # 视频总时长
        total_duration = sum(scene.duration for scene in scenes)
        
        # 场景数量
        scene_count = len(scenes)
        
        # 主要主题
        main_themes = []
        for scene in scenes[:3]:  # 前3个场景
            main_themes.extend(scene.dominant_objects[:2])
        main_themes = list(set(main_themes))[:5]
        
        # 风格特定的指导
        style_guides = {
            CopywritingStyle.MARKETING: "营销推广风格，突出产品卖点，吸引购买",
            CopywritingStyle.EDUCATIONAL: "教育讲解风格，知识性强，逻辑清晰",
            CopywritingStyle.ENTERTAINMENT: "娱乐搞笑风格，轻松幽默，吸引眼球",
            CopywritingStyle.NEWS: "新闻报道风格，客观严谨，信息准确",
            CopywritingStyle.DOCUMENTARY: "纪录片风格，真实自然，有深度",
            CopywritingStyle.SOCIAL_MEDIA: "社交媒体风格，简短有力，易于传播"
        }
        
        style_guide = style_guides.get(style, "通用风格")
        
        prompt = f"""请根据以下视频内容生成{style_guide}的文案：

视频概况：
- 总时长：{total_duration:.1f}秒
- 分镜数量：{scene_count}个
- 主要主题：{', '.join(main_themes)}
- 目标受众：{target_audience}

分镜摘要：
"""
        
        # 添加前3个分镜的摘要
        for i, section in enumerate(script_sections[:3]):
            prompt += f"{i+1}. {section.visual_description[:50]}...\n"
        
        if len(script_sections) > 3:
            prompt += f"... 以及{len(script_sections) - 3}个其他分镜\n"
        
        prompt += f"""
请生成以下内容：
1. 吸引人的视频标题（1-2个）
2. 详细的视频描述（100-200字）
3. 相关的标签（5-10个）
4. 亮点总结（3-5个要点）
5. 行动号召（如果需要）

要求：
- 符合{style_guide}
- 针对{target_audience}优化
- 语言生动，有感染力
- 包含关键词优化
"""
        
        return prompt
    
    @staticmethod
    def build_social_media_prompt(
        copywriting_data: Dict[str, Any],
        platform: str = "通用"
    ) -> str:
        """构建社交媒体发布Prompt"""
        platform_guides = {
            "微博": "适合微博的短文案，带话题标签，@相关账号",
            "抖音": "抖音风格，简短有力，带热门话题，有互动引导",
            "B站": "B站风格，有梗有料，吸引二次元/年轻人",
            "小红书": "小红书风格，生活化，有实用价值，带关键词",
            "YouTube": "YouTube风格，国际化，有SEO优化，有章节标记",
            "通用": "通用社交媒体风格"
        }
        
        platform_guide = platform_guides.get(platform, "通用风格")
        
        prompt = f"""请将以下视频文案优化为{platform_guide}：

原标题：{copywriting_data.get('title', '')}
原描述：{copywriting_data.get('description', '')[:100]}...
标签：{', '.join(copywriting_data.get('hashtags', [])[:5])}

请生成：
1. 平台优化的标题
2. 适合平台发布的描述
3. 平台特定的标签/话题
4. 发布时间建议
5. 互动引导话术
"""
        return prompt
    
    @staticmethod
    def build_summary_prompt(
        video_analysis: Dict[str, Any],
        summary_type: str = "brief"
    ) -> str:
        """构建摘要生成Prompt"""
        if summary_type == "brief":
            return "请用一句话总结这个视频的主要内容。"
        
        elif summary_type == "detailed":
            prompt = "请为以下视频生成详细摘要：\n\n"
            
            if "video_info" in video_analysis:
                info = video_analysis["video_info"]
                prompt += f"视频信息：{info.get('filename', '')}，时长{info.get('duration', 0):.1f}秒\n"
            
            if "scenes" in video_analysis:
                scenes = video_analysis["scenes"]
                prompt += f"共{len(scenes)}个场景\n"
                
                for i, scene in enumerate(scenes[:3]):
                    prompt += f"场景{i+1}：{scene.get('summary', '')[:50]}...\n"
            
            prompt += """\n请生成：
1. 视频主题总结
2. 主要内容概述
3. 关键看点
4. 适合的观众群体
"""
            return prompt
        
        else:
            return "请总结这个视频的内容。"
    
    @staticmethod
    def build_translation_prompt(
        text: str,
        target_language: str = "英语",
        context: str = "视频文案"
    ) -> str:
        """构建翻译Prompt"""
        return f"""请将以下{context}翻译成{target_language}：

原文：
{text}

要求：
1. 保持原意，语言自然流畅
2. 符合{target_language}的表达习惯
3. 专业术语准确
4. 保留原有格式和风格
"""