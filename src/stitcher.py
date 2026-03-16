"""核心拼接模块"""

import cv2
import numpy as np
from typing import List, Tuple, Optional

from .preprocessor import create_preprocessor
from .matcher import create_matcher


class TidalStitcher:
    """涌潮图像拼接器"""

    VALID_BLEND_MODES = {'none', 'linear', 'multiband'}

    def __init__(self, matcher_type='loftr', preprocess_mode='standard',
                 confidence_threshold=0.5, ransac_threshold=5.0,
                 blend_mode='multiband', max_image_size=1024):
        self.matcher = create_matcher(matcher_type, max_image_size=max_image_size)
        self.preprocessor = create_preprocessor(preprocess_mode)
        self.confidence_threshold = confidence_threshold
        self.ransac_threshold = ransac_threshold
        self.blend_mode = blend_mode if blend_mode in self.VALID_BLEND_MODES else 'multiband'
        print(f"拼接器: {matcher_type} | {self.blend_mode} | max_size={max_image_size}")

    def estimate_transform(self, img1, img2, enhance=True) -> Tuple[Optional[np.ndarray], int]:
        """估计单应性变换"""
        if enhance:
            img1 = self.preprocessor.preprocess(img1, return_edges=False)
            img2 = self.preprocessor.preprocess(img2, return_edges=False)

        mkpts0, mkpts1, mconf = self.matcher.match(img1, img2)
        if len(mkpts0) < 4:
            return None, 0

        if hasattr(self.matcher, 'filter_matches_by_confidence'):
            mkpts0, mkpts1 = self.matcher.filter_matches_by_confidence(
                mkpts0, mkpts1, mconf, self.confidence_threshold)
        if len(mkpts0) < 4:
            return None, 0

        H, mask = cv2.findHomography(mkpts1, mkpts0, cv2.RANSAC, self.ransac_threshold)
        inliers = int(mask.sum()) if H is not None and mask is not None else 0
        print(f"RANSAC: {inliers}/{len(mkpts0)} 内点")
        return H, inliers

    def is_simple_translation(self, H, threshold=0.1) -> bool:
        """检测是否为简单平移"""
        diff = np.abs(H[:2, :2] - np.eye(2))
        persp = np.abs(H[2, :2])
        is_trans = np.max(diff) < threshold and np.max(persp) < threshold and abs(H[2, 2] - 1.0) < threshold
        if is_trans:
            print(f"简单平移: tx={H[0, 2]:.1f}, ty={H[1, 2]:.1f}")
        return is_trans

    def stitch_simple_translation(self, img1, img2, tx, ty) -> np.ndarray:
        """简单平移拼接 (支持任意方向)"""
        h1, w1 = img1.shape[:2]
        h2, w2 = img2.shape[:2]
        tx, ty = int(round(tx)), int(round(ty))

        # 计算画布边界 (支持负坐标)
        x_min = min(0, tx)
        y_min = min(0, ty)
        x_max = max(w1, tx + w2)
        y_max = max(h1, ty + h2)
        
        out_w = x_max - x_min
        out_h = y_max - y_min

        # 初始化画布
        result = np.zeros((out_h, out_w, 3), dtype=np.uint8)
        
        # 计算偏移量 (将坐标平移到正数范围)
        ox, oy = -x_min, -y_min
        
        # 放置 img1
        result[oy:oy+h1, ox:ox+w1] = img1
        
        # 放置 img2
        x2, y2 = ox + tx, oy + ty
        result[y2:y2+h2, x2:x2+w2] = img2
        
        # 计算重叠区域并融合
        ix1, iy1 = max(ox, x2), max(oy, y2)
        ix2, iy2 = min(ox+w1, x2+w2), min(oy+h1, y2+h2)
        
        if ix2 > ix1 and iy2 > iy1:
            roi1 = img1[iy1-oy:iy2-oy, ix1-ox:ix2-ox]
            roi2 = img2[iy1-y2:iy2-y2, ix1-x2:ix2-x2]
            result[iy1:iy2, ix1:ix2] = self._blend_overlap_roi(roi1, roi2, tx, ty)

        print(f"拼接完成: {out_w}x{out_h}")
        return result

    def _blend_overlap_roi(self, roi1, roi2, tx, ty) -> np.ndarray:
        """对简单平移场景中的重叠区域执行快速融合。"""
        if self.blend_mode == 'none':
            return roi2.copy()

        if self.blend_mode == 'multiband':
            return self._multiband_blend_roi(roi1, roi2, tx, ty)

        alpha = self._build_directional_alpha(roi1.shape[:2], tx, ty)
        blended = roi1.astype(np.float32) * alpha + roi2.astype(np.float32) * (1.0 - alpha)
        return np.clip(blended, 0, 255).astype(np.uint8)

    def _build_directional_alpha(self, shape, tx, ty) -> np.ndarray:
        """根据主平移方向生成线性融合权重。"""
        height, width = shape
        horizontal = abs(tx) >= abs(ty)

        if horizontal:
            alpha = np.linspace(1.0, 0.0, width, dtype=np.float32).reshape(1, width, 1)
            if tx < 0:
                alpha = 1.0 - alpha
            return np.broadcast_to(alpha, (height, width, 1))

        alpha = np.linspace(1.0, 0.0, height, dtype=np.float32).reshape(height, 1, 1)
        if ty < 0:
            alpha = 1.0 - alpha
        return np.broadcast_to(alpha, (height, width, 1))

    def _multiband_blend_roi(self, roi1, roi2, tx, ty, levels=4) -> np.ndarray:
        """对规则重叠区域使用多频段融合，减少明显接缝。"""
        min_size = min(roi1.shape[0], roi1.shape[1])
        if min_size < 32:
            alpha = self._build_directional_alpha(roi1.shape[:2], tx, ty)
            blended = roi1.astype(np.float32) * alpha + roi2.astype(np.float32) * (1.0 - alpha)
            return np.clip(blended, 0, 255).astype(np.uint8)

        levels = max(1, min(levels, int(np.log2(min_size)) - 1))
        mask = self._build_directional_alpha(roi1.shape[:2], tx, ty)[:, :, 0].astype(np.float32)
        gp1 = [roi1.astype(np.float32)]
        gp2 = [roi2.astype(np.float32)]
        gp_mask = [mask]

        for _ in range(levels):
            gp1.append(cv2.pyrDown(gp1[-1]))
            gp2.append(cv2.pyrDown(gp2[-1]))
            gp_mask.append(cv2.pyrDown(gp_mask[-1]))

        lp1 = [gp1[-1]]
        lp2 = [gp2[-1]]
        for i in range(levels, 0, -1):
            size = (gp1[i - 1].shape[1], gp1[i - 1].shape[0])
            lp1.append(gp1[i - 1] - cv2.pyrUp(gp1[i], dstsize=size))
            lp2.append(gp2[i - 1] - cv2.pyrUp(gp2[i], dstsize=size))

        blended = lp1[0] * gp_mask[-1][:, :, None] + lp2[0] * (1.0 - gp_mask[-1][:, :, None])
        for i in range(1, len(lp1)):
            size = (lp1[i].shape[1], lp1[i].shape[0])
            blended = cv2.pyrUp(blended, dstsize=size)
            mask_level = gp_mask[-1 - i]
            blended = blended + lp1[i] * mask_level[:, :, None] + lp2[i] * (1.0 - mask_level[:, :, None])

        return np.clip(blended, 0, 255).astype(np.uint8)

    def stitch_pair(self, img1, img2, enhance=True) -> Optional[np.ndarray]:
        """拼接两张图像"""
        print(f"\n拼接: {img1.shape[:2]} + {img2.shape[:2]}")
        H, inliers = self.estimate_transform(img1, img2, enhance)
        
        if H is None or inliers < 4:
            print("拼接失败")
            return None

        # 内点太少或简单平移时使用简单拼接
        if inliers < 20 or self.is_simple_translation(H, 0.15):
            tx, ty = H[0, 2], H[1, 2]
            return self.stitch_simple_translation(img1, img2, tx, ty)

        # 透视变换拼接
        h1, w1 = img1.shape[:2]
        h2, w2 = img2.shape[:2]
        
        corners2 = np.float32([[0, 0], [w2, 0], [w2, h2], [0, h2]]).reshape(-1, 1, 2)
        corners2_t = cv2.perspectiveTransform(corners2, H)
        all_corners = np.vstack([corners2_t.reshape(-1, 2), [[0, 0], [w1, 0], [w1, h1], [0, h1]]])
        
        x_min, y_min = np.int32(all_corners.min(axis=0) - 0.5)
        x_max, y_max = np.int32(all_corners.max(axis=0) + 0.5)
        out_w, out_h = x_max - x_min, y_max - y_min

        # 检查尺寸
        if out_w * out_h > 200_000_000 or max(out_w, out_h) > 30000:
            print(f"⚠️ 尺寸异常 ({out_w}x{out_h})，使用简单平移")
            return self.stitch_simple_translation(img1, img2, H[0, 2], H[1, 2])

        T = np.array([[1, 0, -x_min], [0, 1, -y_min], [0, 0, 1]], dtype=np.float64)
        img2_w = cv2.warpPerspective(img2, T @ H, (out_w, out_h))
        img1_w = cv2.warpPerspective(img1, T, (out_w, out_h))

        mask1 = (img1_w.sum(axis=2) > 0).astype(np.uint8) * 255
        mask2 = (img2_w.sum(axis=2) > 0).astype(np.uint8) * 255

        return self._blend(img1_w, img2_w, mask1, mask2, H)

    def _blend(self, img1, img2, mask1, mask2, H=None) -> np.ndarray:
        """图像融合"""
        m1 = mask1 > 0
        m2 = mask2 > 0
        overlap = m1 & m2
        if self.blend_mode == 'none':
            result = img1.copy()
            result[m2] = img2[m2]
            return result

        result = np.zeros_like(img1, dtype=np.uint8)
        
        result[m1 & ~overlap] = img1[m1 & ~overlap]
        result[m2 & ~overlap] = img2[m2 & ~overlap]

        if not np.any(overlap):
            return result

        if self.blend_mode == 'linear':
            y_coords, x_coords = np.where(overlap)
            y_min, y_max = y_coords.min(), y_coords.max() + 1
            x_min, x_max = x_coords.min(), x_coords.max() + 1
            tx = float(H[0, 2]) if H is not None else float(x_max - x_min)
            ty = float(H[1, 2]) if H is not None else 0.0
            alpha = self._build_directional_alpha((y_max - y_min, x_max - x_min), tx, ty)
            roi1 = img1[y_min:y_max, x_min:x_max].astype(np.float32)
            roi2 = img2[y_min:y_max, x_min:x_max].astype(np.float32)
            roi_overlap = overlap[y_min:y_max, x_min:x_max]
            blended_roi = roi1 * alpha + roi2 * (1.0 - alpha)
            roi_result = result[y_min:y_max, x_min:x_max]
            roi_result[roi_overlap] = np.clip(blended_roi, 0, 255).astype(np.uint8)[roi_overlap]
            result[y_min:y_max, x_min:x_max] = roi_result
            return result

        d1 = cv2.distanceTransform(m1.astype(np.uint8), cv2.DIST_L2, 5)
        d2 = cv2.distanceTransform(m2.astype(np.uint8), cv2.DIST_L2, 5)
        w1 = d1 / (d1 + d2 + 1e-6)
        for c in range(3):
            result[:, :, c][overlap] = (w1[overlap] * img1[:, :, c][overlap] +
                                        (1-w1[overlap]) * img2[:, :, c][overlap]).astype(np.uint8)
        return result

    def stitch_multiple(self, images: List[np.ndarray], enhance=True) -> Optional[np.ndarray]:
        """拼接多张图像"""
        if len(images) < 2:
            return images[0] if images else None

        result = images[0]
        for i, img in enumerate(images[1:], 2):
            print(f"\n--- 拼接 {i}/{len(images)} ---")
            result = self.stitch_pair(result, img, enhance)
            if result is None:
                return None
        
        print(f"\n完成! 尺寸: {result.shape[:2]}")
        return result


PRESET_CONFIGS = {
    'fast': {
        'matcher_type': 'akaze',
        'preprocess_mode': 'standard',
        'blend_mode': 'linear',
    },
    'balanced': {
        'matcher_type': 'loftr',
        'preprocess_mode': 'standard',
        'blend_mode': 'linear',
    },
    'quality': {
        'matcher_type': 'loftr',
        'preprocess_mode': 'aggressive',
        'blend_mode': 'multiband',
    },
}


def resolve_stitcher_config(preset='balanced', **overrides) -> dict:
    """按预设生成拼接器参数，并允许用显式参数覆盖。"""
    config = dict(PRESET_CONFIGS.get(preset, PRESET_CONFIGS['balanced']))
    for key, value in overrides.items():
        if value is not None:
            config[key] = value
    return config


def create_stitcher(preset='balanced', max_image_size=1024) -> TidalStitcher:
    """创建拼接器"""
    config = resolve_stitcher_config(preset, max_image_size=max_image_size)
    return TidalStitcher(**config)
