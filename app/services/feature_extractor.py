import cv2
import numpy as np
from pathlib import Path
from typing import Optional, Tuple

from app.core.logger import log_info, log_error, log_debug


class FeatureExtractor:
    """
    图像特征提取器
    支持多种特征类型：
    1. 颜色特征（HSV直方图）
    2. 纹理特征（LBP）
    3. 边缘特征（Canny + HOG）
    4. 关键点特征（ORB）
    """
    
    def __init__(self, feature_types: Optional[list] = None):
        """
        初始化特征提取器
        
        Args:
            feature_types: 特征类型列表，可选 ['color', 'texture', 'edge', 'keypoint']
        """
        if feature_types is None:
            feature_types = ['color', 'texture', 'edge']
        self.feature_types = feature_types
        
        # 初始化ORB检测器（用于关键点特征）
        if 'keypoint' in feature_types:
            self.orb = cv2.ORB_create(nfeatures=500)
    
    def extract_features(self, image_path: Path) -> np.ndarray:
        """
        从图像中提取多种特征
        
        Args:
            image_path: 图像文件路径
            
        Returns:
            合并的特征向量
        """
        try:
            # 读取图像
            image = cv2.imread(str(image_path))
            if image is None:
                raise ValueError(f"无法读取图像: {image_path}")
            
            # 调整大小到标准尺寸
            image = cv2.resize(image, (224, 224))
            
            # 提取各种特征
            features_list = []
            
            if 'color' in self.feature_types:
                color_features = self._extract_color_features(image)
                features_list.append(color_features)
                
            if 'texture' in self.feature_types:
                texture_features = self._extract_texture_features(image)
                features_list.append(texture_features)
                
            if 'edge' in self.feature_types:
                edge_features = self._extract_edge_features(image)
                features_list.append(edge_features)
                
            if 'keypoint' in self.feature_types:
                keypoint_features = self._extract_keypoint_features(image)
                features_list.append(keypoint_features)
            
            # 合并所有特征
            if features_list:
                combined_features = np.concatenate(features_list)
            else:
                combined_features = np.array([])
            
            log_debug(f"提取特征: {image_path.name}, 维度: {combined_features.shape}")
            return combined_features
            
        except Exception as e:
            log_error(f"提取特征失败 {image_path}: {str(e)}")
            raise
    
    def _extract_color_features(self, image: np.ndarray) -> np.ndarray:
        """提取颜色特征（HSV直方图）"""
        # 转换为HSV颜色空间
        hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
        
        # 计算HSV三个通道的直方图
        hist_hue = cv2.calcHist([hsv], [0], None, [16], [0, 180])
        hist_sat = cv2.calcHist([hsv], [1], None, [8], [0, 256])
        hist_val = cv2.calcHist([hsv], [2], None, [8], [0, 256])
        
        # 归一化
        cv2.normalize(hist_hue, hist_hue, 0, 1, cv2.NORM_MINMAX)
        cv2.normalize(hist_sat, hist_sat, 0, 1, cv2.NORM_MINMAX)
        cv2.normalize(hist_val, hist_val, 0, 1, cv2.NORM_MINMAX)
        
        # 合并特征
        color_features = np.concatenate([
            hist_hue.flatten(), 
            hist_sat.flatten(), 
            hist_val.flatten()
        ])
        
        return color_features
    
    def _extract_texture_features(self, image: np.ndarray) -> np.ndarray:
        """提取纹理特征（LBP + 灰度共生矩阵）"""
        # 转换为灰度图
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # 1. LBP纹理特征
        lbp_features = self._compute_lbp_features(gray)
        
        # 2. 简单的统计特征（均值、方差、偏度、峰度）
        stat_features = self._compute_statistical_features(gray)
        
        # 合并纹理特征
        texture_features = np.concatenate([lbp_features, stat_features])
        
        return texture_features
    
    def _compute_lbp_features(self, gray_image: np.ndarray) -> np.ndarray:
        """计算LBP特征"""
        # 简单的LBP实现
        height, width = gray_image.shape
        lbp_image = np.zeros_like(gray_image)
        
        for i in range(1, height-1):
            for j in range(1, width-1):
                center = gray_image[i, j]
                code = 0
                code |= (gray_image[i-1, j-1] > center) << 7
                code |= (gray_image[i-1, j] > center) << 6
                code |= (gray_image[i-1, j+1] > center) << 5
                code |= (gray_image[i, j+1] > center) << 4
                code |= (gray_image[i+1, j+1] > center) << 3
                code |= (gray_image[i+1, j] > center) << 2
                code |= (gray_image[i+1, j-1] > center) << 1
                code |= (gray_image[i, j-1] > center) << 0
                lbp_image[i, j] = code
        
        # 计算LBP直方图
        hist, _ = np.histogram(lbp_image[1:-1, 1:-1].flatten(), 
                              bins=256, range=(0, 256))
        
        # 归一化
        hist = hist.astype(np.float32)
        if hist.sum() > 0:
            hist /= hist.sum()
        
        return hist
    
    def _compute_statistical_features(self, gray_image: np.ndarray) -> np.ndarray:
        """计算统计特征"""
        pixels = gray_image.flatten()
        
        mean = np.mean(pixels)
        std = np.std(pixels)
        skewness = np.mean(((pixels - mean) / std) ** 3) if std > 0 else 0
        kurtosis = np.mean(((pixels - mean) / std) ** 4) if std > 0 else 0
        
        return np.array([mean, std, skewness, kurtosis])
    
    def _extract_edge_features(self, image: np.ndarray) -> np.ndarray:
        """提取边缘特征"""
        # 转换为灰度图
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # 边缘检测
        edges = cv2.Canny(gray, 100, 200)
        
        # 计算边缘密度
        edge_density = np.sum(edges > 0) / edges.size
        
        # 计算边缘方向直方图
        sobel_x = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
        sobel_y = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
        
        magnitude = np.sqrt(sobel_x**2 + sobel_y**2)
        direction = np.arctan2(sobel_y, sobel_x) * 180 / np.pi
        direction = direction[magnitude > 50]  # 只考虑强边缘
        
        if len(direction) > 0:
            hist, _ = np.histogram(direction, bins=8, range=(-180, 180))
            hist = hist.astype(np.float32)
            hist /= hist.sum() if hist.sum() > 0 else 1
        else:
            hist = np.zeros(8)
        
        # 合并边缘特征
        edge_features = np.concatenate([[edge_density], hist])
        
        return edge_features
    
    def _extract_keypoint_features(self, image: np.ndarray) -> np.ndarray:
        """提取关键点特征（ORB描述符）"""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        
        # 检测关键点和计算描述符
        keypoints, descriptors = self.orb.detectAndCompute(gray, None)
        
        if descriptors is not None and len(descriptors) > 0:
            # 使用描述符的统计特征
            mean_desc = np.mean(descriptors, axis=0)
            std_desc = np.std(descriptors, axis=0)
            
            # 限制维度，避免特征过大
            max_features = 64
            if len(mean_desc) > max_features:
                mean_desc = mean_desc[:max_features]
                std_desc = std_desc[:max_features]
            
            keypoint_features = np.concatenate([mean_desc, std_desc])
        else:
            # 如果没有关键点，返回零向量
            keypoint_features = np.zeros(128)  # 假设描述符维度为64
        
        return keypoint_features
    
    def extract_features_batch(self, image_paths: list) -> np.ndarray:
        """批量提取特征"""
        features_list = []
        
        for i, image_path in enumerate(image_paths):
            try:
                features = self.extract_features(image_path)
                features_list.append(features)
                
                if i % 10 == 0:
                    log_debug(f"批量提取进度: {i+1}/{len(image_paths)}")
                    
            except Exception as e:
                log_error(f"批量提取失败 {image_path}: {str(e)}")
                # 添加零向量作为占位符
                if features_list:
                    features_list.append(np.zeros_like(features_list[0]))
                else:
                    # 如果这是第一个特征，我们不知道维度，使用默认值
                    features_list.append(np.zeros(32))
        
        return np.array(features_list)
    
    def compute_similarity_matrix(self, features: np.ndarray) -> np.ndarray:
        """计算特征相似度矩阵"""
        from sklearn.metrics.pairwise import cosine_similarity
        
        if len(features) <= 1:
            return np.array([[1.0]])
        
        similarity_matrix = cosine_similarity(features)
        return similarity_matrix


# 创建默认特征提取器
_default_extractor = FeatureExtractor()

def extract_features(image_path: Path) -> np.ndarray:
    """使用默认特征提取器提取特征"""
    return _default_extractor.extract_features(image_path)

def extract_features_batch(image_paths: list) -> np.ndarray:
    """使用默认特征提取器批量提取特征"""
    return _default_extractor.extract_features_batch(image_paths)
