"""图像预处理模块"""

import cv2
import numpy as np
from typing import Tuple, Union


class ImagePreprocessor:
    """图像预处理器"""

    def __init__(self, clahe_clip_limit=2.0, clahe_tile_size=(8, 8)):
        self.clahe = cv2.createCLAHE(clipLimit=clahe_clip_limit, tileGridSize=clahe_tile_size)

    def preprocess(
        self,
        img: np.ndarray,
        return_edges: bool = True
    ) -> Union[np.ndarray, Tuple[np.ndarray, np.ndarray]]:
        """默认返回增强图与边缘图；主拼接流程显式禁用边缘输出。"""
        lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        enhanced = cv2.cvtColor(cv2.merge([self.clahe.apply(l), a, b]), cv2.COLOR_LAB2BGR)

        if not return_edges:
            return enhanced

        edges = cv2.Canny(cv2.cvtColor(enhanced, cv2.COLOR_BGR2GRAY), 50, 150)
        return enhanced, edges


def create_preprocessor(mode='standard') -> ImagePreprocessor:
    """创建预处理器"""
    configs = {
        'aggressive': (3.0, (6, 6)),
        'gentle': (1.5, (10, 10)),
        'standard': (2.0, (8, 8)),
    }
    clip, tile = configs.get(mode, configs['standard'])
    return ImagePreprocessor(clip, tile)
