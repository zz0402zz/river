"""
特征匹配模块
支持LoFTR和传统特征匹配方法
"""

import cv2
import numpy as np
import torch
from typing import Tuple
import warnings


def check_gpu_availability(verbose=True):
    """检查GPU可用性"""
    if not verbose:
        return torch.cuda.is_available()
    
    print(f"\nPyTorch: {torch.__version__} | CUDA: {torch.cuda.is_available()}")
    if torch.cuda.is_available():
        print(f"GPU: {torch.cuda.get_device_name(0)} ({torch.cuda.get_device_properties(0).total_memory / 1024**3:.1f} GB)")
    return torch.cuda.is_available()


class FeatureMatcher:
    """特征匹配器基类"""
    def match(self, img1: np.ndarray, img2: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        raise NotImplementedError


class LoFTRMatcher(FeatureMatcher):
    """基于LoFTR的深度学习特征匹配器"""

    def __init__(self, model_type='outdoor', device='auto', verbose=True, max_image_size=1024):
        super().__init__()
        self.max_image_size = max_image_size
        
        # 设备选择
        has_gpu = check_gpu_availability(verbose)
        self.device = torch.device('cuda' if (device == 'auto' and has_gpu) or device == 'cuda' else 'cpu')
        if device == 'cuda' and not has_gpu:
            warnings.warn("CUDA不可用，回退到CPU")
            self.device = torch.device('cpu')

        # 加载模型
        try:
            from kornia.feature import LoFTR
            self.matcher = LoFTR(pretrained=model_type).to(self.device).eval()
            self.use_loftr = True
            print(f"✓ LoFTR加载成功 (device: {self.device})")
        except Exception as e:
            warnings.warn(f"LoFTR加载失败: {e}，使用AKAZE")
            self.use_loftr = False
            self.fallback_matcher = AKAZEMatcher()

    def _resize_if_needed(self, img: np.ndarray) -> Tuple[np.ndarray, float]:
        """缩放大图像"""
        h, w = img.shape[:2]
        if max(h, w) <= self.max_image_size:
            return img, 1.0
        scale = self.max_image_size / max(h, w)
        new_size = (max(8, int(w * scale)), max(8, int(h * scale)))
        return cv2.resize(img, new_size, interpolation=cv2.INTER_AREA), new_size[0] / w

    def match(self, img1: np.ndarray, img2: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        if not self.use_loftr:
            return self.fallback_matcher.match(img1, img2)

        # 统一缩放
        max_dim = max(img1.shape[:2] + img2.shape[:2])
        if max_dim > self.max_image_size:
            scale = self.max_image_size / max_dim
            img1_r = cv2.resize(img1, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
            img2_r = cv2.resize(img2, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        else:
            img1_r, img2_r, scale = img1, img2, 1.0

        # 转灰度张量
        def to_tensor(img):
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if len(img.shape) == 3 else img
            return torch.from_numpy(gray).float().unsqueeze(0).unsqueeze(0).to(self.device) / 255.0

        if self.device.type == 'cuda':
            torch.cuda.empty_cache()

        with torch.no_grad():
            result = self.matcher({'image0': to_tensor(img1_r), 'image1': to_tensor(img2_r)})
            mkpts0 = result['keypoints0'].cpu().numpy() / scale
            mkpts1 = result['keypoints1'].cpu().numpy() / scale
            mconf = result.get('confidence', torch.ones(len(mkpts0))).cpu().numpy()

        if self.device.type == 'cuda':
            torch.cuda.empty_cache()

        print(f"LoFTR: {len(mkpts0)} 匹配点")
        return mkpts0, mkpts1, mconf

    def filter_matches_by_confidence(self, mkpts0, mkpts1, mconf, threshold=0.5):
        mask = mconf > threshold
        return mkpts0[mask], mkpts1[mask]


class AKAZEMatcher(FeatureMatcher):
    """基于AKAZE的传统特征匹配器"""

    def __init__(self, ratio_threshold=0.75):
        super().__init__()
        self.detector = cv2.AKAZE_create()
        self.bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=False)
        self.ratio = ratio_threshold

    def match(self, img1: np.ndarray, img2: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        gray1 = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY) if len(img1.shape) == 3 else img1
        gray2 = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY) if len(img2.shape) == 3 else img2

        kp1, des1 = self.detector.detectAndCompute(gray1, None)
        kp2, des2 = self.detector.detectAndCompute(gray2, None)

        if des1 is None or des2 is None or len(kp1) < 4 or len(kp2) < 4:
            return np.array([]), np.array([]), np.array([])

        raw_matches = self.bf.knnMatch(des1, des2, k=2)
        matches = []
        for pair in raw_matches:
            if len(pair) < 2:
                continue
            m, n = pair
            if m.distance < self.ratio * n.distance:
                matches.append(m)

        if len(matches) < 4:
            return np.array([]), np.array([]), np.array([])

        pts1 = np.float32([kp1[m.queryIdx].pt for m in matches])
        pts2 = np.float32([kp2[m.trainIdx].pt for m in matches])
        dists = np.array([m.distance for m in matches])
        conf = 1.0 - dists / (dists.max() + 1e-6)

        print(f"AKAZE: {len(matches)} 匹配点")
        return pts1, pts2, conf


def create_matcher(method='loftr', **kwargs) -> FeatureMatcher:
    """创建特征匹配器"""
    if method == 'loftr':
        return LoFTRMatcher(**kwargs)
    elif method == 'akaze':
        return AKAZEMatcher()
    else:
        raise ValueError(f"未知匹配方法: {method}")
