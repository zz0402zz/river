"""
涌潮图像拼接 - 主程序
命令行工具用于拼接涌潮图像
"""

import sys
import argparse
import cv2
from pathlib import Path
from datetime import datetime

from src.stitcher import TidalStitcher, resolve_stitcher_config


def load_images(paths):
    """读取输入图像并保留清晰的错误信息。"""
    images = []
    for path in paths:
        img = cv2.imread(path)
        if img is None:
            print(f"警告: 无法读取 {path}")
            continue
        images.append(img)
        print(f"加载: {path} ({img.shape[1]}x{img.shape[0]})")
    return images


def main():
    parser = argparse.ArgumentParser(description='涌潮图像拼接工具')
    parser.add_argument('images', nargs='+', help='输入图像路径')
    parser.add_argument('-o', '--output', default='output/result.jpg', help='输出路径')
    parser.add_argument('--preset', choices=['fast', 'balanced', 'quality'], default='balanced')
    parser.add_argument('--matcher', choices=['loftr', 'akaze'])
    parser.add_argument('--blend', choices=['none', 'linear', 'multiband'])
    parser.add_argument('--preprocess', choices=['gentle', 'standard', 'aggressive'])
    parser.add_argument('--confidence', type=float, help='匹配置信度阈值')
    parser.add_argument('--ransac-threshold', type=float, help='RANSAC阈值')
    parser.add_argument('--max-size', type=int, default=1024, help='最大图像尺寸')
    parser.add_argument('--no-enhance', action='store_true', help='禁用预处理')
    args = parser.parse_args()

    if len(args.images) < 2:
        print("错误: 至少需要2张图像")
        return 1

    print("=" * 50)
    print("涌潮图像拼接工具 v1.0")
    print("=" * 50)

    # 加载图像
    images = load_images(args.images)
    if len(images) < 2:
        print("错误: 有效图像少于2张")
        return 1

    if args.max_size <= 0:
        print("错误: --max-size 必须大于 0")
        return 1

    if args.confidence is not None and not 0.0 <= args.confidence <= 1.0:
        print("错误: --confidence 必须在 0 到 1 之间")
        return 1

    if args.ransac_threshold is not None and args.ransac_threshold <= 0:
        print("错误: --ransac-threshold 必须大于 0")
        return 1

    config = resolve_stitcher_config(
        args.preset,
        matcher_type=args.matcher,
        preprocess_mode=args.preprocess,
        blend_mode=args.blend,
        confidence_threshold=args.confidence,
        ransac_threshold=args.ransac_threshold,
        max_image_size=args.max_size,
    )
    stitcher = TidalStitcher(**config)

    # 执行拼接
    result = stitcher.stitch_multiple(images, enhance=not args.no_enhance)

    # 保存结果
    if result is not None:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        final_path = output_path.parent / f"{output_path.stem}_{timestamp}{output_path.suffix}"
        cv2.imwrite(str(final_path), result)
        print(f"\n✓ 保存: {final_path} ({result.shape[1]}x{result.shape[0]})")
        return 0
    
    print("\n拼接失败!")
    return 1


if __name__ == '__main__':
    sys.exit(main())
