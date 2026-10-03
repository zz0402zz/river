"""
图像拼接质量评估模块
用于评估拼接结果的质量，并与原始图像对比
"""

import cv2
import numpy as np
from typing import Dict, Optional
from skimage.metrics import structural_similarity as ssim
from skimage.metrics import peak_signal_noise_ratio as psnr
from .image_io import save_image


class StitchingEvaluator:
    """拼接质量评估器"""

    def calculate_psnr(self, img1: np.ndarray, img2: np.ndarray) -> float:
        """
        计算PSNR (Peak Signal-to-Noise Ratio)

        Args:
            img1: 参考图像
            img2: 对比图像

        Returns:
            PSNR值 (dB)，值越高越好
        """
        if img1.shape != img2.shape:
            # 如果尺寸不同，调整到相同尺寸
            h = min(img1.shape[0], img2.shape[0])
            w = min(img1.shape[1], img2.shape[1])
            img1 = img1[:h, :w]
            img2 = img2[:h, :w]

        try:
            return psnr(img1, img2, data_range=255)
        except Exception as e:
            print(f"PSNR计算失败: {e}")
            return 0.0

    def calculate_ssim(self, img1: np.ndarray, img2: np.ndarray) -> float:
        """
        计算SSIM (Structural Similarity Index)

        Args:
            img1: 参考图像
            img2: 对比图像

        Returns:
            SSIM值 (0-1)，值越高越好
        """
        if img1.shape != img2.shape:
            h = min(img1.shape[0], img2.shape[0])
            w = min(img1.shape[1], img2.shape[1])
            img1 = img1[:h, :w]
            img2 = img2[:h, :w]

        try:
            # 转换为灰度图计算
            if len(img1.shape) == 3:
                img1_gray = cv2.cvtColor(img1, cv2.COLOR_BGR2GRAY)
                img2_gray = cv2.cvtColor(img2, cv2.COLOR_BGR2GRAY)
            else:
                img1_gray = img1
                img2_gray = img2

            return ssim(img1_gray, img2_gray, data_range=255)
        except Exception as e:
            print(f"SSIM计算失败: {e}")
            return 0.0

    def calculate_mse(self, img1: np.ndarray, img2: np.ndarray) -> float:
        """
        计算MSE (Mean Squared Error)

        Args:
            img1: 参考图像
            img2: 对比图像

        Returns:
            MSE值，值越小越好
        """
        if img1.shape != img2.shape:
            h = min(img1.shape[0], img2.shape[0])
            w = min(img1.shape[1], img2.shape[1])
            img1 = img1[:h, :w]
            img2 = img2[:h, :w]

        mse = np.mean((img1.astype(float) - img2.astype(float)) ** 2)
        return float(mse)

    def evaluate_overlap_consistency(
        self,
        img1: np.ndarray,
        img2: np.ndarray,
        overlap_ratio: float = 0.3
    ) -> Dict[str, float]:
        """
        仅用于水平切片的辅助评估；不代表实际配准后的重叠区质量。

        Args:
            img1: 第一张图像
            img2: 第二张图像
            overlap_ratio: 假设的重叠比例

        Returns:
            包含各项指标的字典
        """
        h1, w1 = img1.shape[:2]
        h2, w2 = img2.shape[:2]

        # 假设水平拼接，提取重叠区域
        overlap_width = int(w1 * overlap_ratio)

        if overlap_width > 0 and overlap_width < w1 and overlap_width < w2:
            overlap1 = img1[:, -overlap_width:]
            overlap2 = img2[:, :overlap_width]

            # 调整到相同高度
            h = min(overlap1.shape[0], overlap2.shape[0])
            overlap1 = overlap1[:h, :]
            overlap2 = overlap2[:h, :]

            return {
                'overlap_psnr': self.calculate_psnr(overlap1, overlap2),
                'overlap_ssim': self.calculate_ssim(overlap1, overlap2),
                'overlap_mse': self.calculate_mse(overlap1, overlap2)
            }

        return {
            'overlap_psnr': 0.0,
            'overlap_ssim': 0.0,
            'overlap_mse': 999999.0
        }

    def compare_with_ground_truth(
        self,
        stitched: np.ndarray,
        ground_truth: np.ndarray
    ) -> Dict[str, float]:
        """
        将拼接结果与原始完整图像对比

        Args:
            stitched: 拼接结果
            ground_truth: 原始完整图像（Ground Truth）

        Returns:
            包含各项评估指标的字典
        """
        print("\n" + "="*60)
        print("质量评估 - 与原图对比")
        print("="*60)

        # 调整尺寸以匹配
        h_s, w_s = stitched.shape[:2]
        h_gt, w_gt = ground_truth.shape[:2]

        print(f"拼接结果尺寸: {w_s}x{h_s}")
        print(f"原始图像尺寸: {w_gt}x{h_gt}")

        # 将ground truth调整到与stitched相同的尺寸
        ground_truth_resized = cv2.resize(ground_truth, (w_s, h_s),
                                         interpolation=cv2.INTER_LINEAR)

        # 计算各项指标
        metrics = {
            'psnr': self.calculate_psnr(ground_truth_resized, stitched),
            'ssim': self.calculate_ssim(ground_truth_resized, stitched),
            'mse': self.calculate_mse(ground_truth_resized, stitched)
        }

        print(f"\nPSNR: {metrics['psnr']:.2f} dB (越高越好, >30dB为良好)")
        print(f"SSIM: {metrics['ssim']:.4f} (越接近1越好, >0.9为优秀)")
        print(f"MSE:  {metrics['mse']:.2f} (越小越好)")

        # 评估等级
        if metrics['ssim'] > 0.95:
            grade = "优秀"
        elif metrics['ssim'] > 0.90:
            grade = "良好"
        elif metrics['ssim'] > 0.80:
            grade = "中等"
        else:
            grade = "需要改进"

        print(f"\n综合评价: {grade}")

        return metrics

    def create_comparison_visualization(
        self,
        stitched: np.ndarray,
        ground_truth: np.ndarray,
        output_path: str,
        *,
        timestamp: bool = False
    ):
        """
        创建对比可视化图

        Args:
            stitched: 拼接结果
            ground_truth: 原始图像
            output_path: 输出路径
        """
        # 调整尺寸
        h_s, w_s = stitched.shape[:2]
        ground_truth_resized = cv2.resize(ground_truth, (w_s, h_s))

        # 计算差异图
        diff = cv2.absdiff(ground_truth_resized, stitched)

        # 增强差异可视化
        diff_enhanced = cv2.convertScaleAbs(diff, alpha=3.0)

        # 创建热力图
        diff_gray = cv2.cvtColor(diff_enhanced, cv2.COLOR_BGR2GRAY)
        heatmap = cv2.applyColorMap(diff_gray, cv2.COLORMAP_JET)

        # 垂直拼接：原图 | 拼接结果 | 差异图 | 热力图
        comparison = np.vstack([
            ground_truth_resized,
            stitched,
            diff_enhanced,
            heatmap
        ])

        # 添加标签
        font = cv2.FONT_HERSHEY_SIMPLEX
        cv2.putText(comparison, 'Original (Ground Truth)', (10, 30),
                   font, 1, (0, 255, 0), 2)
        cv2.putText(comparison, 'Stitched Result', (10, h_s + 30),
                   font, 1, (0, 255, 0), 2)
        cv2.putText(comparison, 'Difference (Enhanced)', (10, 2*h_s + 30),
                   font, 1, (0, 255, 0), 2)
        cv2.putText(comparison, 'Heatmap', (10, 3*h_s + 30),
                   font, 1, (0, 255, 0), 2)

        return save_image(comparison, output_path, timestamp=timestamp)

    def evaluate_stitching_quality(
        self,
        stitched: np.ndarray,
        img1: Optional[np.ndarray] = None,
        img2: Optional[np.ndarray] = None
    ) -> Dict[str, float]:
        """
        评估拼接质量（不需要原图）

        Args:
            stitched: 拼接结果
            img1: 输入图像1（可选）
            img2: 输入图像2（可选）

        Returns:
            质量指标字典
        """
        metrics = {}

        # 检测拼接缝隙
        gray = cv2.cvtColor(stitched, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        seam_density = np.sum(edges > 0) / (gray.shape[0] * gray.shape[1])
        metrics['seam_density'] = float(seam_density)

        # 计算图像清晰度（使用Laplacian方差）
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        sharpness = laplacian.var()
        metrics['sharpness'] = float(sharpness)

        # 计算对比度
        contrast = gray.std()
        metrics['contrast'] = float(contrast)

        print("\n" + "="*60)
        print("拼接质量评估")
        print("="*60)
        print(f"拼接缝密度: {seam_density:.6f} (越小越好)")
        print(f"图像清晰度: {sharpness:.2f} (越高越好)")
        print(f"对比度:     {contrast:.2f}")

        return metrics


def create_evaluator() -> StitchingEvaluator:
    """创建评估器实例"""
    return StitchingEvaluator()
