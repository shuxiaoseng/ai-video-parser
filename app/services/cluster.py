import numpy as np
from typing import List, Dict, Any, Tuple, Optional
from sklearn.cluster import DBSCAN, AgglomerativeClustering
from sklearn.metrics.pairwise import cosine_similarity
import cv2

from app.core.logger import log_info, log_error, log_debug
from app.core.config import settings
from app.models.schema import FrameInfo, SceneFrame
from app.services.frame_extractor import FrameExtractor


class FrameCluster:
    """帧聚类服务"""
    
    def __init__(self):
        self.frame_extractor = FrameExtractor()
        self.similarity_threshold = settings.SIMILARITY_THRESHOLD
    
    def extract_features_batch(self, frames: List[FrameInfo]) -> np.ndarray:
        """批量提取帧特征"""
        features = []
        
        for frame in frames:
            try:
                frame_path = Path(frame.filepath)
                feature = self.frame_extractor.get_frame_features(frame_path)
                features.append(feature)
            except Exception as e:
                log_error(f"Failed to extract features for frame {frame.frame_id}: {str(e)}")
                # 添加零向量作为占位符
                features.append(np.zeros(32))  # 假设特征维度为32
        
        return np.array(features)
    
    def cluster_frames_by_similarity(
        self, 
        frames: List[FrameInfo], 
        method: str = 'dbscan'
    ) -> List[List[FrameInfo]]:
        """基于相似度聚类帧"""
        try:
            if len(frames) <= 1:
                return [frames]
            
            # 提取特征
            features = self.extract_features_batch(frames)
            
            if method == 'dbscan':
                # 使用DBSCAN聚类
                clustering = DBSCAN(
                    eps=1.0 - self.similarity_threshold,  # 将相似度阈值转换为距离
                    min_samples=2,
                    metric='cosine'
                ).fit(features)
                
                labels = clustering.labels_
                
            elif method == 'hierarchical':
                # 使用层次聚类
                clustering = AgglomerativeClustering(
                    n_clusters=None,
                    distance_threshold=1.0 - self.similarity_threshold,
                    metric='cosine',
                    linkage='average'
                ).fit(features)
                
                labels = clustering.labels_
                
            else:
                raise ValueError(f"Unknown clustering method: {method}")
            
            # 组织聚类结果
            clusters = {}
            for frame, label in zip(frames, labels):
                if label not in clusters:
                    clusters[label] = []
                clusters[label].append(frame)
            
            # 转换为列表并排序
            cluster_list = list(clusters.values())
            
            # 按时间顺序排序每个聚类中的帧
            for cluster in cluster_list:
                cluster.sort(key=lambda x: x.timestamp)
            
            # 按聚类大小排序
            cluster_list.sort(key=lambda x: len(x), reverse=True)
            
            log_info(f"Clustered {len(frames)} frames into {len(cluster_list)} clusters")
            return cluster_list
            
        except Exception as e:
            log_error(f"Failed to cluster frames: {str(e)}")
            # 返回单个聚类（所有帧）
            return [frames]
    
    def remove_similar_frames(
        self, 
        frames: List[FrameInfo], 
        threshold: Optional[float] = None
    ) -> List[FrameInfo]:
        """移除相似帧"""
        try:
            if len(frames) <= 1:
                return frames
            
            if threshold is None:
                threshold = self.similarity_threshold
            
            # 提取特征
            features = self.extract_features_batch(frames)
            
            # 计算相似度矩阵
            similarity_matrix = cosine_similarity(features)
            
            # 选择代表性帧
            selected_indices = []
            visited = set()
            
            for i in range(len(frames)):
                if i in visited:
                    continue
                    
                selected_indices.append(i)
                visited.add(i)
                
                # 找到与当前帧相似的帧
                similar_indices = np.where(similarity_matrix[i] > threshold)[0]
                for idx in similar_indices:
                    if idx != i:
                        visited.add(idx)
            
            # 获取选中的帧
            selected_frames = [frames[i] for i in selected_indices]
            
            # 按时间排序
            selected_frames.sort(key=lambda x: x.timestamp)
            
            log_info(f"Reduced {len(frames)} frames to {len(selected_frames)} unique frames")
            return selected_frames
            
        except Exception as e:
            log_error(f"Failed to remove similar frames: {str(e)}")
            return frames
    
    def find_key_frames_from_cluster(
        self, 
        cluster: List[FrameInfo], 
        n_frames: int = 3
    ) -> List[FrameInfo]:
        """从聚类中找关键帧"""
        try:
            if len(cluster) <= n_frames:
                return cluster
            
            # 提取特征
            features = self.extract_features_batch(cluster)
            
            # 计算每帧与其他帧的平均相似度
            similarity_matrix = cosine_similarity(features)
            avg_similarities = np.mean(similarity_matrix, axis=1)
            
            # 选择最具代表性的帧（平均相似度最高）
            representative_indices = np.argsort(avg_similarities)[-n_frames:][::-1]
            
            # 确保时间分布均匀
            selected_frames = []
            for idx in representative_indices:
                selected_frames.append(cluster[idx])
            
            # 按时间排序
            selected_frames.sort(key=lambda x: x.timestamp)
            
            return selected_frames
            
        except Exception as e:
            log_error(f"Failed to find key frames: {str(e)}")
            # 返回聚类中的前n帧
            return cluster[:n_frames]
    
    def group_frames_by_scene(
        self, 
        frames: List[SceneFrame], 
        time_window: float = 5.0
    ) -> List[List[SceneFrame]]:
        """按时间窗口分组帧为场景"""
        try:
            if not frames:
                return []
            
            # 按时间戳排序
            sorted_frames = sorted(frames, key=lambda x: x.frame.timestamp)
            
            scenes = []
            current_scene = []
            
            for frame in sorted_frames:
                if not current_scene:
                    current_scene.append(frame)
                else:
                    # 检查时间间隔
                    last_timestamp = current_scene[-1].frame.timestamp
                    time_gap = frame.frame.timestamp - last_timestamp
                    
                    if time_gap <= time_window:
                        current_scene.append(frame)
                    else:
                        # 新场景
                        scenes.append(current_scene)
                        current_scene = [frame]
            
            # 添加最后一个场景
            if current_scene:
                scenes.append(current_scene)
            
            log_info(f"Grouped {len(frames)} frames into {len(scenes)} scenes")
            return scenes
            
        except Exception as e:
            log_error(f"Failed to group frames by scene: {str(e)}")
            # 返回单个场景
            return [frames]
    
    def calculate_scene_boundaries(
        self, 
        scene_frames: List[SceneFrame]
    ) -> Tuple[float, float, float]:
        """计算场景边界和时间"""
        if not scene_frames:
            return 0.0, 0.0, 0.0
        
        timestamps = [frame.frame.timestamp for frame in scene_frames]
        start_time = min(timestamps)
        end_time = max(timestamps)
        duration = end_time - start_time
        
        return start_time, end_time, duration
    
    def analyze_scene_content(
        self, 
        scene_frames: List[SceneFrame]
    ) -> Dict[str, Any]:
        """分析场景内容"""
        try:
            if not scene_frames:
                return {
                    "summary": "空场景",
                    "dominant_objects": [],
                    "dominant_colors": [],
                    "emotion_score": {}
                }
            
            # 收集所有分析结果
            all_objects = []
            all_colors = []
            all_emotions = []
            all_keywords = []
            
            for frame in scene_frames:
                analysis = frame.analysis
                all_objects.extend(analysis.objects)
                all_colors.extend(analysis.colors)
                all_emotions.extend(analysis.emotions)
                all_keywords.extend(analysis.keywords)
            
            # 计算频率
            from collections import Counter
            
            object_counter = Counter(all_objects)
            color_counter = Counter(all_colors)
            emotion_counter = Counter(all_emotions)
            keyword_counter = Counter(all_keywords)
            
            # 获取主要元素
            dominant_objects = [obj for obj, count in object_counter.most_common(5)]
            dominant_colors = [color for color, count in color_counter.most_common(3)]
            
            # 计算情绪分数
            total_emotions = sum(emotion_counter.values())
            emotion_score = {}
            for emotion, count in emotion_counter.items():
                if total_emotions > 0:
                    emotion_score[emotion] = count / total_emotions
                else:
                    emotion_score[emotion] = 0.0
            
            # 生成场景摘要
            summary_keywords = [kw for kw, count in keyword_counter.most_common(3)]
            summary = f"包含{dominant_objects[0] if dominant_objects else '多种元素'}的{dominant_colors[0] if dominant_colors else '彩色'}场景"
            
            return {
                "summary": summary,
                "dominant_objects": dominant_objects,
                "dominant_colors": dominant_colors,
                "emotion_score": emotion_score
            }
            
        except Exception as e:
            log_error(f"Failed to analyze scene content: {str(e)}")
            return {
                "summary": "分析失败",
                "dominant_objects": [],
                "dominant_colors": [],
                "emotion_score": {}
            }


# 导入Path和Optional
from pathlib import Path
from typing import Optional