import numpy as np
from typing import List, Dict, Any, Tuple, Optional
from sklearn.cluster import DBSCAN, AgglomerativeClustering
from sklearn.metrics.pairwise import cosine_similarity
import cv2

from app.core.logger import log_info, log_error, log_debug, log_warning
from app.core.config import settings
from app.models.schema import FrameInfo, SceneFrame
from app.services.feature_extractor import FeatureExtractor


class FrameCluster:
    """帧聚类服务"""
    
    def __init__(self, feature_types: Optional[list] = None):
        """
        初始化帧聚类服务
        
        Args:
            feature_types: 特征类型列表，可选 ['color', 'texture', 'edge', 'keypoint']
        """
        self.feature_extractor = FeatureExtractor(feature_types)
        self.similarity_threshold = settings.SIMILARITY_THRESHOLD
    
    def extract_features_batch(self, frames: List[FrameInfo]) -> np.ndarray:
        """批量提取帧特征"""
        try:
            frame_paths = [Path(frame.filepath) for frame in frames]
            features = self.feature_extractor.extract_features_batch(frame_paths)
            return features
        except Exception as e:
            log_error(f"批量提取特征失败: {str(e)}")
            # 返回简单的颜色特征作为降级
            return self._extract_simple_color_features(frames)
    
    def _extract_simple_color_features(self, frames: List[FrameInfo]) -> np.ndarray:
        """提取简单的颜色特征（降级方案）"""
        features = []
        
        for frame in frames:
            try:
                frame_path = Path(frame.filepath)
                image = cv2.imread(str(frame_path))
                if image is None:
                    raise ValueError(f"无法读取图像: {frame_path}")
                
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
                feature = np.concatenate([
                    hist_hue.flatten(), 
                    hist_sat.flatten(), 
                    hist_val.flatten()
                ])
                features.append(feature)
                
            except Exception as e:
                log_error(f"提取简单颜色特征失败 {frame.frame_id}: {str(e)}")
                # 添加零向量作为占位符
                if features:
                    features.append(np.zeros_like(features[0]))
                else:
                    features.append(np.zeros(32))
        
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
        threshold: Optional[float] = None,
        method: str = 'greedy'
    ) -> List[FrameInfo]:
        """
        移除相似帧
        
        Args:
            frames: 帧列表
            threshold: 相似度阈值
            method: 去重方法，可选 'greedy', 'clustering', 'hybrid'
        
        Returns:
            去重后的帧列表
        """
        try:
            if len(frames) <= 1:
                return frames
            
            if threshold is None:
                threshold = self.similarity_threshold
            
            if method == 'greedy':
                return self._remove_similar_frames_greedy(frames, threshold)
            elif method == 'clustering':
                return self._remove_similar_frames_clustering(frames, threshold)
            elif method == 'hybrid':
                return self._remove_similar_frames_hybrid(frames, threshold)
            else:
                log_warning(f"未知去重方法: {method}, 使用默认贪婪算法")
                return self._remove_similar_frames_greedy(frames, threshold)
                
        except Exception as e:
            log_error(f"移除相似帧失败: {str(e)}")
            return frames
    
    def _remove_similar_frames_greedy(
        self, 
        frames: List[FrameInfo], 
        threshold: float
    ) -> List[FrameInfo]:
        """贪婪算法去重"""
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
        
        log_info(f"贪婪算法去重: {len(frames)} -> {len(selected_frames)} 帧")
        return selected_frames
    
    def _remove_similar_frames_clustering(
        self, 
        frames: List[FrameInfo], 
        threshold: float
    ) -> List[FrameInfo]:
        """聚类算法去重"""
        # 使用DBSCAN聚类
        clusters = self.cluster_frames_by_similarity(frames, method='dbscan')
        
        # 从每个聚类中选择代表性帧
        selected_frames = []
        
        for cluster in clusters:
            if cluster:
                # 选择每个聚类的中心帧
                cluster_features = self.extract_features_batch(cluster)
                
                # 计算聚类中心
                cluster_center = np.mean(cluster_features, axis=0)
                
                # 找到最接近中心的帧
                distances = np.linalg.norm(cluster_features - cluster_center, axis=1)
                center_idx = np.argmin(distances)
                
                selected_frames.append(cluster[center_idx])
        
        # 按时间排序
        selected_frames.sort(key=lambda x: x.timestamp)
        
        log_info(f"聚类算法去重: {len(frames)} -> {len(selected_frames)} 帧")
        return selected_frames
    
    def _remove_similar_frames_hybrid(
        self, 
        frames: List[FrameInfo], 
        threshold: float
    ) -> List[FrameInfo]:
        """混合算法去重（结合时间和内容）"""
        if len(frames) <= 10:
            # 帧数较少时使用贪婪算法
            return self._remove_similar_frames_greedy(frames, threshold)
        
        # 首先按时间分割成片段
        time_segments = self._split_by_time_gap(frames, max_gap=2.0)
        
        selected_frames = []
        
        for segment in time_segments:
            if len(segment) <= 3:
                # 小片段直接保留所有帧
                selected_frames.extend(segment)
            else:
                # 大片段使用聚类去重
                segment_selected = self._remove_similar_frames_clustering(segment, threshold)
                selected_frames.extend(segment_selected)
        
        # 按时间排序
        selected_frames.sort(key=lambda x: x.timestamp)
        
        log_info(f"混合算法去重: {len(frames)} -> {len(selected_frames)} 帧")
        return selected_frames
    
    def _split_by_time_gap(
        self, 
        frames: List[FrameInfo], 
        max_gap: float = 2.0
    ) -> List[List[FrameInfo]]:
        """按时间间隔分割帧"""
        if not frames:
            return []
        
        # 按时间排序
        sorted_frames = sorted(frames, key=lambda x: x.timestamp)
        
        segments = []
        current_segment = [sorted_frames[0]]
        
        for i in range(1, len(sorted_frames)):
            time_gap = sorted_frames[i].timestamp - sorted_frames[i-1].timestamp
            
            if time_gap <= max_gap:
                current_segment.append(sorted_frames[i])
            else:
                segments.append(current_segment)
                current_segment = [sorted_frames[i]]
        
        if current_segment:
            segments.append(current_segment)
        
        return segments
    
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