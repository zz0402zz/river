"""
拼接结果验证脚本
用于评估拼接质量并与原始图像对比
"""

import sys
import os
import argparse
import cv2
from datetime import datetime
from pathlib import Path

from src.stitcher import TidalStitcher, resolve_stitcher_config
from src.evaluator import create_evaluator


def load_images(paths):
    """读取待拼接图像，跳过损坏文件。"""
    images = []
    for path in paths:
        img = cv2.imread(path)
        if img is None:
            print(f"警告: 无法读取 {path}")
            continue
        images.append(img)
        print(f"  - {path}: {img.shape[1]}x{img.shape[0]}")
    return images


def main():
    parser = argparse.ArgumentParser(
        description='拼接验证工具 - 评估拼接质量并与原图对比',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  # 拼接并与原图对比
  python validate.py original.jpg cut1.jpg cut2.jpg -o output/validated.jpg

  # 指定preset模式
  python validate.py original.jpg cut1.jpg cut2.jpg --preset quality

  # 只评估现有拼接结果
  python validate.py original.jpg --stitched result.jpg
        """
    )

    parser.add_argument(
        'original',
        help='原始完整图像路径（Ground Truth）'
    )

    parser.add_argument(
        'images',
        nargs='*',
        help='切割的图像文件路径（如果不提供则使用--stitched）'
    )

    parser.add_argument(
        '-o', '--output',
        default='output/validated.jpg',
        help='输出文件路径 (默认: output/validated.jpg)'
    )

    parser.add_argument(
        '--stitched',
        help='已有的拼接结果图像（跳过拼接步骤）'
    )

    parser.add_argument(
        '--preset',
        choices=['fast', 'balanced', 'quality'],
        default='balanced',
        help='拼接预设配置 (默认: balanced)'
    )

    parser.add_argument(
        '--max-size',
        type=int,
        default=1024,
        help='特征匹配前允许的最大图像尺寸 (默认: 1024)'
    )

    parser.add_argument(
        '--no-enhance',
        action='store_true',
        help='禁用预处理增强'
    )

    parser.add_argument(
        '--comparison',
        default='output/comparison.jpg',
        help='对比可视化输出路径 (默认: output/comparison.jpg)'
    )

    parser.add_argument(
        '--save-metrics',
        help='保存评估指标到JSON文件'
    )

    args = parser.parse_args()

    print("=" * 60)
    print("拼接验证工具")
    print("=" * 60)

    # 读取原始图像
    print(f"\n读取原始图像: {args.original}")
    original = cv2.imread(args.original)
    if original is None:
        print(f"错误: 无法读取原始图像 {args.original}")
        return 1

    print(f"原始图像尺寸: {original.shape[1]}x{original.shape[0]}")

    if args.max_size <= 0:
        print("错误: --max-size 必须大于 0")
        return 1

    # 获取或创建拼接结果
    if args.stitched:
        # 使用已有的拼接结果
        print(f"\n读取拼接结果: {args.stitched}")
        stitched = cv2.imread(args.stitched)
        if stitched is None:
            print(f"错误: 无法读取拼接结果 {args.stitched}")
            return 1
    else:
        # 执行拼接
        if len(args.images) < 2:
            print("错误: 需要至少2张切割图像或使用--stitched指定已有结果")
            return 1

        print(f"\n读取 {len(args.images)} 张切割图像...")
        images = load_images(args.images)
        if len(images) < 2:
            print("错误: 成功读取的图像少于2张")
            return 1

        # 创建拼接器并执行拼接
        print(f"\n执行拼接 (preset: {args.preset})...")
        config = resolve_stitcher_config(args.preset, max_image_size=args.max_size)
        stitcher = TidalStitcher(**config)

        if len(images) == 2:
            stitched = stitcher.stitch_pair(images[0], images[1], enhance=not args.no_enhance)
        else:
            stitched = stitcher.stitch_multiple(images, enhance=not args.no_enhance)

        if stitched is None:
            print("错误: 拼接失败")
            return 1

        # 保存拼接结果（添加时间戳）
        output_path = Path(args.output)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        new_filename = f"{output_path.stem}_{timestamp}{output_path.suffix}"
        final_output = output_path.parent / new_filename
        
        os.makedirs(final_output.parent, exist_ok=True)
        cv2.imwrite(str(final_output), stitched)
        print(f"\n✓ 拼接结果已保存: {final_output}")

    # 创建评估器
    evaluator = create_evaluator()

    # 与原图对比
    metrics = evaluator.compare_with_ground_truth(stitched, original)

    # 评估拼接质量
    quality_metrics = evaluator.evaluate_stitching_quality(stitched)
    metrics.update(quality_metrics)

    # 创建对比可视化（也添加时间戳）
    comparison_path = Path(args.comparison)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    comparison_filename = f"{comparison_path.stem}_{timestamp}{comparison_path.suffix}"
    final_comparison = comparison_path.parent / comparison_filename
    
    os.makedirs(final_comparison.parent, exist_ok=True)
    evaluator.create_comparison_visualization(stitched, original, str(final_comparison))

    # 保存评估指标
    if args.save_metrics:
        import json
        os.makedirs(os.path.dirname(args.save_metrics) or '.', exist_ok=True)
        with open(args.save_metrics, 'w', encoding='utf-8') as f:
            json.dump(metrics, f, indent=2, ensure_ascii=False)
        print(f"\n评估指标已保存: {args.save_metrics}")

    print("\n" + "=" * 60)
    print("验证完成！")
    print("=" * 60)

    return 0


if __name__ == '__main__':
    sys.exit(main())
