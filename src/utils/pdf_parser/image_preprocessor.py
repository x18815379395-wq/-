"""
图像预处理模块
用于PDF转换为图像后的优化处理，包括去斜、去噪、二值化、页边裁切和透视矫正
"""

import cv2
import numpy as np
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

class ImagePreprocessor:
    """图像预处理类，用于优化PDF转换后的图像"""
    
    def __init__(self, dpi: int = 300):
        """
        初始化图像预处理类
        
        :param dpi: 目标DPI，用于后续处理的参考
        """
        self.dpi = dpi
    
    def preprocess_image(self, image: np.ndarray, page_num: int = 1) -> np.ndarray:
        """
        完整的图像预处理流水线
        
        :param image: 输入图像（RGB格式）
        :param page_num: 页码，用于日志记录
        :return: 预处理后的图像
        """
        logger.info(f"开始处理第 {page_num} 页图像，原始尺寸: {image.shape}")
        
        # 1. 转换为灰度图
        gray = self._convert_to_gray(image)
        
        # 2. 去噪
        denoised = self._denoise_image(gray)
        
        # 3. 去斜
        deskewed = self._deskew_image(denoised)
        
        # 4. 自适应二值化
        binarized = self._binarize_image(deskewed)
        
        # 5. 页边裁切
        cropped = self._crop_page_margins(binarized)
        
        logger.info(f"第 {page_num} 页图像预处理完成，处理后尺寸: {cropped.shape}")
        
        return cropped
    
    def _convert_to_gray(self, image: np.ndarray) -> np.ndarray:
        """
        将RGB图像转换为灰度图
        
        :param image: 输入RGB图像
        :return: 灰度图
        """
        if len(image.shape) == 3 and image.shape[2] == 3:
            return cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        return image
    
    def _denoise_image(self, gray: np.ndarray) -> np.ndarray:
        """
        对灰度图进行去噪处理
        
        :param gray: 输入灰度图
        :return: 去噪后的图像
        """
        # 使用高斯模糊去噪
        return cv2.GaussianBlur(gray, (5, 5), 0)
    
    def _deskew_image(self, gray: np.ndarray) -> np.ndarray:
        """
        对图像进行去斜处理
        
        :param gray: 输入灰度图
        :return: 去斜后的图像
        """
        # 边缘检测
        edges = cv2.Canny(gray, 50, 150, apertureSize=3)
        
        # 霍夫变换检测直线
        lines = cv2.HoughLines(edges, 1, np.pi / 180, 200)
        
        if lines is None:
            return gray
        
        # 计算平均角度
        angles = []
        for line in lines:
            rho, theta = line[0]
            if theta < np.pi / 2:
                theta += np.pi
            angle = (theta - np.pi / 2) * 180 / np.pi
            angles.append(angle)
        
        avg_angle = np.mean(angles)
        
        # 旋转图像
        if abs(avg_angle) > 0.1:  # 只有角度超过0.1度才进行旋转
            height, width = gray.shape
            center = (width // 2, height // 2)
            M = cv2.getRotationMatrix2D(center, avg_angle, 1.0)
            rotated = cv2.warpAffine(gray, M, (width, height), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            return rotated
        
        return gray
    
    def _binarize_image(self, gray: np.ndarray) -> np.ndarray:
        """
        对灰度图进行自适应二值化
        
        :param gray: 输入灰度图
        :return: 二值化后的图像
        """
        # 使用自适应阈值二值化，适合不同光照条件
        return cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
                                     cv2.THRESH_BINARY, 11, 2)
    
    def _crop_page_margins(self, binary: np.ndarray, margin_ratio: float = 0.05) -> np.ndarray:
        """
        裁剪页边，去除页眉页脚等干扰
        
        :param binary: 二值化图像
        :param margin_ratio: 边缘裁剪比例，默认5%
        :return: 裁剪后的图像
        """
        # 计算图像尺寸
        height, width = binary.shape
        
        # 计算裁剪边界
        left_margin = int(width * margin_ratio)
        right_margin = width - left_margin
        top_margin = int(height * margin_ratio * 1.5)  # 顶部多裁剪一些，去除页眉
        bottom_margin = height - int(height * margin_ratio * 1.5)  # 底部多裁剪一些，去除页脚
        
        # 裁剪图像
        cropped = binary[top_margin:bottom_margin, left_margin:right_margin]
        
        # 如果裁剪后的图像太小，返回原始图像
        if cropped.shape[0] < height * 0.5 or cropped.shape[1] < width * 0.5:
            return binary
        
        return cropped
    
    def _perspective_correction(self, binary: np.ndarray) -> np.ndarray:
        """
        透视矫正（可选）
        
        :param binary: 二值化图像
        :return: 透视矫正后的图像
        """
        # 寻找轮廓
        contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        if not contours:
            return binary
        
        # 寻找最大轮廓
        max_contour = max(contours, key=cv2.contourArea)
        
        # 计算轮廓面积
        area = cv2.contourArea(max_contour)
        height, width = binary.shape
        
        # 如果最大轮廓面积小于图像的一半，不进行透视矫正
        if area < (height * width * 0.5):
            return binary
        
        # 寻找轮廓的外接矩形
        rect = cv2.minAreaRect(max_contour)
        box = cv2.boxPoints(rect)
        box = np.int0(box)
        
        # 计算变换矩阵并进行透视变换
        # 这里简化处理，只进行旋转矫正，完整的透视矫正需要更复杂的逻辑
        angle = rect[2]
        if abs(angle) > 0.1:
            center = (width // 2, height // 2)
            M = cv2.getRotationMatrix2D(center, angle, 1.0)
            corrected = cv2.warpAffine(binary, M, (width, height), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            return corrected
        
        return binary
    
    def process_images_batch(self, images: List[np.ndarray]) -> List[np.ndarray]:
        """
        批量处理图像
        
        :param images: 图像列表（RGB格式）
        :return: 预处理后的图像列表
        """
        return [self.preprocess_image(img, i+1) for i, img in enumerate(images)]
