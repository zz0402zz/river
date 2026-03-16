import cv2
import numpy as np
from datetime import datetime
import os

class ImageStitcher:
    def __init__(self, matcher_type='loftr', preset='balanced', device='cpu'):
        # ...existing code...
        self.original_images = []  # 保存原始图像用于配准
        self.output_dir = 'output'  # 默认输出目录
        
        # 确保输出目录存在
        os.makedirs(self.output_dir, exist_ok=True)
    
    def stitch_images(self, images):
        """拼接多张图像"""
        if len(images) < 2:
            raise ValueError("至少需要2张图像进行拼接")
        
        print(f"\n开始拼接 {len(images)} 张图像...\n")
        
        # 保存原始图像
        self.original_images = [img.copy() for img in images]
        
        # 从第一张开始
        panorama = images[0].copy()
        
        # 依次拼接每张图像
        for i in range(1, len(images)):
            print(f"--- 拼接第 {i+1}/{len(images)} 张图像 ---\n")
            
            # 关键修改：用上一张原图（而非累积的全景）做配准
            prev_img = self.original_images[i-1]
            curr_img = images[i]
            
            # 先尝试局部ROI匹配（针对窄条）
            result = self._stitch_with_roi(prev_img, curr_img, panorama, i)
            
            if result is None:
                print(f"错误: 第{i+1}张图像拼接失败（ROI匹配失败）\n")
                return None
            
            panorama = result
            print("拼接完成！\n")
        
        return panorama
    
    def _stitch_with_roi(self, prev_img, curr_img, panorama, idx):
        """使用ROI策略拼接窄条图像"""
        h1, w1 = prev_img.shape[:2]
        h2, w2 = curr_img.shape[:2]
        
        # 如果当前图很窄（宽度<150px），使用ROI策略
        if w2 < 150:
            print(f"  检测到窄条图像(宽={w2}px)，使用ROI匹配策略")
            
            # 提取上一张图右侧256px作为ROI
            roi_width = min(256, w1)
            roi1 = prev_img[:, -roi_width:]
            
            # 提取当前图左侧全部或256px
            roi2_width = min(w2, 256)
            roi2 = curr_img[:, :roi2_width]
            
            print(f"  ROI尺寸: prev={roi1.shape}, curr={roi2.shape}")
            
            # 对ROI做配准
            matches = self.matcher.match(roi1, roi2)
            
            if matches is None or len(matches) < 4:
                print(f"  ROI匹配失败，回退到全图匹配")
                return None
            
            # 修复：正确调整匹配点坐标
            pts1, pts2 = matches
            pts1 = pts1.copy()
            pts2 = pts2.copy()
            
            # ROI1的坐标需要加上左偏移
            pts1[:, 0] += (w1 - roi_width)
            
            print(f"  ROI匹配点数: {len(pts1)}")
            
            # 优先尝试仿射变换（适合条带拼接）
            H, inliers_mask = cv2.estimateAffinePartial2D(
                pts1, pts2,
                method=cv2.RANSAC,
                ransacReprojThreshold=8.0,
                maxIters=5000,
                confidence=0.85
            )
            
            if H is None:
                print(f"  仿射变换估计失败，尝试完整仿射")
                H, inliers_mask = cv2.estimateAffine2D(
                    pts1, pts2,
                    method=cv2.RANSAC,
                    ransacReprojThreshold=10.0,
                    maxIters=5000,
                    confidence=0.85
                )
            
            if H is None or inliers_mask is None:
                print(f"  仿射变换估计失败")
                return None
            
            inliers = np.sum(inliers_mask)
            print(f"  仿射变换: {inliers}/{len(pts1)} 个内点")
            
            if inliers < 3:
                print(f"  内点数过少")
                return None
            
            # 转换为3x3矩阵
            H_3x3 = np.vstack([H, [0, 0, 1]])
            
            # 将curr_img拼到panorama上
            return self._warp_and_blend_roi(panorama, curr_img, H_3x3, prev_img)
        
        return None
    
    def _warp_and_blend_roi(self, panorama, new_img, H, prev_img):
        """针对ROI策略的变换和融合"""
        h_pano, w_pano = panorama.shape[:2]
        h_new, w_new = new_img.shape[:2]
        h_prev, w_prev = prev_img.shape[:2]
        
        # 计算新图在全景中的位置
        offset_x = w_pano - w_prev if w_pano >= w_prev else 0
        
        # 调整变换矩阵
        translation = np.array([
            [1, 0, offset_x],
            [0, 1, 0],
            [0, 0, 1]
        ], dtype=np.float32)
        
        H_adjusted = translation @ H
        
        # 计算变换后的四个角点
        corners = np.float32([
            [0, 0],
            [w_new, 0],
            [w_new, h_new],
            [0, h_new]
        ]).reshape(-1, 1, 2)
        
        corners_transformed = cv2.perspectiveTransform(corners, H_adjusted)
        
        # 计算最终画布尺寸
        all_corners = np.concatenate([
            corners_transformed,
            np.float32([[0,0], [w_pano,0], [w_pano,h_pano], [0,h_pano]]).reshape(-1,1,2)
        ])
        
        [x_min, y_min] = np.int32(all_corners.min(axis=0).ravel() - 0.5)
        [x_max, y_max] = np.int32(all_corners.max(axis=0).ravel() + 0.5)
        
        # 平移矩阵
        final_translation = np.array([
            [1, 0, -x_min],
            [0, 1, -y_min],
            [0, 0, 1]
        ], dtype=np.float32)
        
        canvas_w = x_max - x_min
        canvas_h = y_max - y_min
        
        print(f"  全景图尺寸: ({canvas_w}, {canvas_h})")
        
        # 变换新图
        H_final = final_translation @ H_adjusted
        warped = cv2.warpPerspective(
            new_img, H_final, (canvas_w, canvas_h),
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=0
        )
        
        # 平移全景
        panorama_shifted = cv2.warpPerspective(
            panorama, final_translation, (canvas_w, canvas_h),
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=0
        )
        
        # 融合
        mask_pano = (panorama_shifted.sum(axis=2) > 0).astype(np.float32)
        mask_new = (warped.sum(axis=2) > 0).astype(np.float32)
        overlap = (mask_pano * mask_new) > 0
        
        result = panorama_shifted.copy()
        
        if overlap.any():
            # 重叠区线性融合
            result[overlap] = (
                panorama_shifted[overlap] * 0.5 + 
                warped[overlap] * 0.5
            ).astype(np.uint8)
        
        # 非重叠区覆盖
        result[mask_pano == 0] = warped[mask_pano == 0]
        
        return result
    
    def save_result(self, result, prefix='stitched'):
        """
        保存拼接结果，使用时间戳命名避免覆盖
        
        Args:
            result: 拼接后的图像
            prefix: 文件名前缀，默认为'stitched'
            
        Returns:
            str: 保存的文件路径
        """
        if result is None:
            print("错误: 没有可保存的结果")
            return None
        
        # 生成时间戳文件名
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{prefix}_{timestamp}.jpg"
        filepath = os.path.join(self.output_dir, filename)
        
        # 保存图像
        cv2.imwrite(filepath, result)
        print(f"\n✓ 结果已保存到: {filepath}")
        
        return filepath
