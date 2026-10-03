"""可手动调用的调试可视化工具，主拼接入口尚未接入。"""

import cv2
import numpy as np
from pathlib import Path


class StitchingVisualizer:
    """拼接过程可视化"""
    
    def __init__(self, output_dir: str = 'output/debug'):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.step = 0
    
    def save_step(self, img: np.ndarray, name: str):
        """保存中间步骤图像"""
        self.step += 1
        path = self.output_dir / f"{self.step:02d}_{name}.jpg"
        cv2.imwrite(str(path), img)
        print(f"  [Debug] 保存: {path}")
    
    def draw_matches(
        self,
        img1: np.ndarray,
        img2: np.ndarray,
        pts1: np.ndarray,
        pts2: np.ndarray,
        inliers_mask: np.ndarray = None
    ) -> np.ndarray:
        """绘制匹配点对"""
        h1, w1 = img1.shape[:2]
        h2, w2 = img2.shape[:2]
        
        # 创建并排图像
        h = max(h1, h2)
        result = np.zeros((h, w1 + w2, 3), dtype=np.uint8)
        result[:h1, :w1] = img1
        result[:h2, w1:] = img2
        
        # 绘制匹配线
        for i, (p1, p2) in enumerate(zip(pts1, pts2)):
            x1, y1 = int(p1[0]), int(p1[1])
            x2, y2 = int(p2[0]) + w1, int(p2[1])
            
            if inliers_mask is not None and inliers_mask[i]:
                color = (0, 255, 0)  # 绿色 = 内点
            else:
                color = (0, 0, 255)  # 红色 = 外点
            
            cv2.line(result, (x1, y1), (x2, y2), color, 1)
            cv2.circle(result, (x1, y1), 3, color, -1)
            cv2.circle(result, (x2, y2), 3, color, -1)
        
        return result
    
    def draw_overlap_region(
        self,
        img1: np.ndarray,
        img2: np.ndarray,
        mask1: np.ndarray,
        mask2: np.ndarray
    ) -> np.ndarray:
        """可视化重叠区域"""
        h = max(img1.shape[0], img2.shape[0])
        w = max(img1.shape[1], img2.shape[1])
        
        result = np.zeros((h, w, 3), dtype=np.uint8)
        
        # img1区域标蓝
        if len(mask1.shape) == 2:
            result[mask1 > 0] = [255, 0, 0]
        
        # img2区域标绿
        if len(mask2.shape) == 2:
            result[mask2 > 0] = [0, 255, 0]
        
        # 重叠区域标黄
        overlap = (mask1 > 0) & (mask2 > 0)
        result[overlap] = [0, 255, 255]
        
        # 添加图例
        cv2.putText(result, 'Blue: Img1', (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)
        cv2.putText(result, 'Green: Img2', (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
        cv2.putText(result, 'Yellow: Overlap', (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        
        return result
