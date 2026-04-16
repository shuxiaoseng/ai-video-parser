import json
from typing import List, Dict, Any, Optional
from openai import OpenAI

from app.core.logger import log_info, log_error, log_debug
from app.core.config import settings
from app.models.schema import Copywriting, CopywritingStyle, Scene, ScriptSection
from app.services.prompt_builder import PromptBuilder


class Copywriter:
    """文案生成服务"""
    
    def __init__(self):
        try:
            from openai import OpenAI
            # 使用最小化参数初始化
            init_params = {
                "api_key": settings.OPENAI_API_KEY
            }
            self.client = OpenAI(**init_params)
            self.model = settings.OPENAI_MODEL
            self.max_tokens = settings.OPENAI_MAX_TOKENS
        except Exception as e:
            log_error(f"初始化Copywriter失败: {str(e)}")
            # 设置默认值，即使初始化失败也允许使用默认文案
            self.client = None
            self.model = ""
            self.max_tokens = 0
    
    def generate_copywriting(
        self,
        scenes: List[Scene],
        script_sections: List[ScriptSection],
        style: CopywritingStyle = CopywritingStyle.MARKETING,
        target_audience: str = "普通观众",
        call_to_action: Optional[str] = None
    ) -> Copywriting:
        """生成文案"""
        try:
            # 检查OpenAI客户端是否可用
            if not self.client or not settings.OPENAI_API_KEY:
                log_warning("OpenAI客户端不可用，使用默认文案生成")
                return self._create_default_copywriting(scenes, style, target_audience)
            
            # 构建Prompt
            prompt = PromptBuilder.build_copywriting_prompt(
                scenes=scenes,
                script_sections=script_sections,
                style=style,
                target_audience=target_audience
            )
            
            # 调用OpenAI
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "你是一个专业的视频文案写手，擅长根据视频内容创作各种风格的文案。"
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                max_tokens=self.max_tokens,
                temperature=0.7,
                response_format={ "type": "json_object" }
            )
            
            # 解析响应
            content = response.choices[0].message.content
            result = json.loads(content)
            
            # 提取文案内容
            title = result.get("title", "")
            if isinstance(title, list):
                title = title[0] if title else ""
            
            description = result.get("description", "")
            hashtags = result.get("hashtags", [])
            highlights = result.get("highlights", [])
            
            # 构建Copywriting对象
            copywriting = Copywriting(
                title=title,
                description=description,
                hashtags=hashtags,
                highlights=highlights,
                style=style,
                target_audience=target_audience,
                call_to_action=call_to_action
            )
            
            log_info(f"Generated copywriting with title: {title[:50]}...")
            return copywriting
            
        except Exception as e:
            log_error(f"Failed to generate copywriting: {str(e)}")
            # 返回默认文案
            return self._create_default_copywriting(scenes, style, target_audience)
    
    def _create_default_copywriting(
        self,
        scenes: List[Scene],
        style: CopywritingStyle,
        target_audience: str
    ) -> Copywriting:
        """创建默认文案"""
        # 基于场景生成简单文案
        scene_count = len(scenes)
        
        if scene_count == 0:
            title = "精彩视频"
            description = "这是一个精彩的视频内容。"
        else:
            # 使用第一个场景的信息
            first_scene = scenes[0]
            main_objects = first_scene.dominant_objects[:3]
            main_colors = first_scene.dominant_colors[:2]
            
            title = f"{'、'.join(main_objects)}的{style.value}视频"
            description = f"这个视频展示了{'、'.join(main_objects)}，色彩以{'、'.join(main_colors)}为主，共{scene_count}个场景。"
        
        # 根据风格调整
        style_hashtags = {
            CopywritingStyle.MARKETING: ["#营销", "#推广", "#商业"],
            CopywritingStyle.EDUCATIONAL: ["#教育", "#学习", "#知识"],
            CopywritingStyle.ENTERTAINMENT: ["#娱乐", "#搞笑", "#休闲"],
            CopywritingStyle.NEWS: ["#新闻", "#资讯", "#时事"],
            CopywritingStyle.DOCUMENTARY: ["#纪录片", "#纪实", "#真实"],
            CopywritingStyle.SOCIAL_MEDIA: ["#社交媒体", "#热门", "#分享"]
        }
        
        hashtags = style_hashtags.get(style, ["#视频", "#内容"]) + ["#AI生成", "#视频解析"]
        
        highlights = [
            f"{scene_count}个精彩场景",
            "AI智能分析生成",
            "专业文案优化"
        ]
        
        return Copywriting(
            title=title,
            description=description,
            hashtags=hashtags,
            highlights=highlights,
            style=style,
            target_audience=target_audience
        )
    
    def generate_social_media_posts(
        self,
        copywriting: Copywriting,
        platforms: List[str] = ["微博", "抖音", "B站"]
    ) -> Dict[str, Dict[str, Any]]:
        """生成社交媒体帖子"""
        posts = {}
        
        for platform in platforms:
            try:
                # 构建平台特定的Prompt
                prompt = PromptBuilder.build_social_media_prompt(
                    copywriting_data={
                        "title": copywriting.title,
                        "description": copywriting.description,
                        "hashtags": copywriting.hashtags,
                        "highlights": copywriting.highlights
                    },
                    platform=platform
                )
                
                # 调用OpenAI
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {
                            "role": "system",
                            "content": f"你是一个{platform}运营专家，擅长创作平台特定的内容。"
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    max_tokens=800,
                    temperature=0.7
                )
                
                content = response.choices[0].message.content
                
                # 解析内容
                platform_post = self._parse_social_media_content(content, platform)
                posts[platform] = platform_post
                
                log_debug(f"Generated {platform} post")
                
            except Exception as e:
                log_error(f"Failed to generate {platform} post: {str(e)}")
                posts[platform] = {
                    "title": copywriting.title,
                    "content": copywriting.description,
                    "hashtags": copywriting.hashtags,
                    "error": str(e)
                }
        
        return posts
    
    def _parse_social_media_content(self, content: str, platform: str) -> Dict[str, Any]:
        """解析社交媒体内容"""
        # 简单的解析逻辑
        lines = content.split('\n')
        
        post = {
            "title": "",
            "content": "",
            "hashtags": [],
            "recommendations": {}
        }
        
        current_section = ""
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # 检测标题
            if line.startswith("标题：") or line.startswith("1."):
                post["title"] = line.replace("标题：", "").replace("1.", "").strip()
                
            # 检测内容
            elif line.startswith("描述：") or line.startswith("2."):
                post["content"] = line.replace("描述：", "").replace("2.", "").strip()
                
            # 检测标签
            elif line.startswith("标签：") or line.startswith("3."):
                tags_text = line.replace("标签：", "").replace("3.", "").strip()
                post["hashtags"] = [tag.strip() for tag in tags_text.split(",") if tag.strip()]
                
            # 检测其他建议
            elif line.startswith("建议：") or line.startswith("4.") or line.startswith("5."):
                if "recommendations" not in post:
                    post["recommendations"] = {}
                
                # 简单的键值提取
                if ":" in line:
                    key, value = line.split(":", 1)
                    key = key.replace("建议：", "").replace("4.", "").replace("5.", "").strip()
                    post["recommendations"][key] = value.strip()
                
            # 如果是普通内容行，添加到内容中
            elif not current_section and line and not line.startswith("-"):
                if not post["content"]:
                    post["content"] = line
                else:
                    post["content"] += "\n" + line
        
        # 如果没有解析出内容，使用原始内容
        if not post["content"]:
            post["content"] = content[:500]  # 限制长度
        
        return post
    
    def translate_copywriting(
        self,
        copywriting: Copywriting,
        target_language: str = "英语"
    ) -> Copywriting:
        """翻译文案"""
        try:
            # 构建翻译文本
            text_to_translate = f"标题：{copywriting.title}\n\n描述：{copywriting.description}"
            
            # 构建Prompt
            prompt = PromptBuilder.build_translation_prompt(
                text=text_to_translate,
                target_language=target_language,
                context="视频文案"
            )
            
            # 调用OpenAI
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": f"你是一个专业的翻译，擅长将中文内容翻译成{target_language}。"
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                max_tokens=self.max_tokens,
                temperature=0.3
            )
            
            translated_text = response.choices[0].message.content
            
            # 解析翻译结果
            lines = translated_text.split('\n')
            translated_title = ""
            translated_description = ""
            
            for line in lines:
                if line.startswith("标题："):
                    translated_title = line.replace("标题：", "").strip()
                elif line.startswith("描述："):
                    translated_description = line.replace("描述：", "").strip()
                elif not translated_title and line:
                    translated_title = line
                elif not translated_description and line:
                    translated_description = line
            
            # 创建翻译后的文案对象
            translated_copywriting = Copywriting(
                title=translated_title or copywriting.title,
                description=translated_description or copywriting.description,
                hashtags=copywriting.hashtags,  # 标签通常不需要翻译
                highlights=copywriting.highlights,
                style=copywriting.style,
                target_audience=f"{target_language}观众",
                call_to_action=copywriting.call_to_action
            )
            
            log_info(f"Translated copywriting to {target_language}")
            return translated_copywriting
            
        except Exception as e:
            log_error(f"Failed to translate copywriting: {str(e)}")
            return copywriting  # 返回原始文案
    
    def optimize_copywriting(
        self,
        copywriting: Copywriting,
        optimization_goal: str = "SEO优化"
    ) -> Copywriting:
        """优化文案"""
        try:
            prompt = f"""请优化以下视频文案，目标：{optimization_goal}

原标题：{copywriting.title}
原描述：{copywriting.description}
原标签：{', '.join(copywriting.hashtags)}

请提供优化后的：
1. 标题（更吸引人）
2. 描述（更优化）
3. 标签（更相关）
4. 优化说明
"""
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "你是一个文案优化专家，擅长优化各种文案内容。"
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                max_tokens=self.max_tokens,
                temperature=0.5
            )
            
            content = response.choices[0].message.content
            
            # 解析优化结果
            lines = content.split('\n')
            optimized_title = copywriting.title
            optimized_description = copywriting.description
            optimized_hashtags = copywriting.hashtags
            
            for line in lines:
                if line.startswith("1.") or line.startswith("标题："):
                    optimized_title = line.replace("1.", "").replace("标题：", "").strip()
                elif line.startswith("2.") or line.startswith("描述："):
                    optimized_description = line.replace("2.", "").replace("描述：", "").strip()
                elif line.startswith("3.") or line.startswith("标签："):
                    tags_text = line.replace("3.", "").replace("标签：", "").strip()
                    optimized_hashtags = [tag.strip() for tag in tags_text.split(",") if tag.strip()]
            
            optimized_copywriting = Copywriting(
                title=optimized_title,
                description=optimized_description,
                hashtags=optimized_hashtags,
                highlights=copywriting.highlights,
                style=copywriting.style,
                target_audience=copywriting.target_audience,
                call_to_action=copywriting.call_to_action
            )
            
            log_info(f"Optimized copywriting for {optimization_goal}")
            return optimized_copywriting
            
        except Exception as e:
            log_error(f"Failed to optimize copywriting: {str(e)}")
            return copywriting  # 返回原始文案