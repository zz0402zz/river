"""
参数自动优化工具
通过网格搜索找到最佳拼接参数
"""

import sys
import os
import argparse
import cv2
import json
from itertools import product

from src.stitcher import TidalStitcher
from src.evaluator import create_evaluator


def optimize_parameters(
    images,
    ground_truth,
    param_grid,
    output_dir='output/optimization'
):
    """
    参数优化函数

    Args:
        images: 输入图像列表
        ground_truth: 原始完整图像
        param_grid: 参数网格
        output_dir: 输出目录

    Returns:
        最佳参数和对应的评估指标
    """
    os.makedirs(output_dir, exist_ok=True)
    evaluator = create_evaluator()

    print("\n" + "=" * 60)
    print("开始参数优化")
    print("=" * 60)

    # 生成所有参数组合
    param_names = list(param_grid.keys())
    param_values = list(param_grid.values())
    combinations = list(product(*param_values))

    print(f"\n总共 {len(combinations)} 种参数组合")
    print(f"参数空间: {param_grid}\n")

    best_score = -1
    best_params = None
    best_metrics = None
    results = []

    for idx, combo in enumerate(combinations):
        params = dict(zip(param_names, combo))
        print(f"\n[{idx+1}/{len(combinations)}] 测试参数组合:")
        for key, value in params.items():
            print(f"  {key}: {value}")

        try:
            # 创建拼接器
            stitcher = TidalStitcher(**params)

            # 执行拼接
            if len(images) == 2:
                result = stitcher.stitch_pair(images[0], images[1], enhance=True)
            else:
                result = stitcher.stitch_multiple(images, enhance=True)

            if result is None:
                print("  拼接失败，跳过")
                continue

            # 评估质量
            metrics = evaluator.compare_with_ground_truth(result, ground_truth)

            # 计算综合得分 (SSIM权重0.7, PSNR权重0.3)
            score = metrics['ssim'] * 0.7 + min(metrics['psnr'] / 50.0, 1.0) * 0.3

            print(f"  综合得分: {score:.4f}")

            # 保存结果
            result_path = os.path.join(output_dir, f'result_{idx:03d}_score_{score:.4f}.jpg')
            cv2.imwrite(result_path, result)

            # 记录结果
            result_info = {
                'index': idx,
                'params': params,
                'metrics': metrics,
                'score': score,
                'result_path': result_path
            }
            results.append(result_info)

            # 更新最佳结果
            if score > best_score:
                best_score = score
                best_params = params
                best_metrics = metrics
                print(f"  ★ 新的最佳结果！")

        except Exception as e:
            print(f"  错误: {e}")
            continue

    # 保存优化结果
    optimization_report = {
        'total_combinations': len(combinations),
        'successful_runs': len(results),
        'best_score': best_score,
        'best_params': best_params,
        'best_metrics': best_metrics,
        'all_results': results
    }

    report_path = os.path.join(output_dir, 'optimization_report.json')
    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(optimization_report, f, indent=2, ensure_ascii=False)

    print("\n" + "=" * 60)
    print("优化完成！")
    print("=" * 60)
    if best_params is None or best_metrics is None:
        print("\n没有找到有效的拼接结果，请缩小参数范围或改用更稳定的匹配器。")
        print(f"\n优化报告已保存: {report_path}")
        return None, None

    print(f"\n最佳综合得分: {best_score:.4f}")
    print(f"\n最佳参数:")
    for key, value in best_params.items():
        print(f"  {key}: {value}")
    print(f"\n最佳指标:")
    print(f"  PSNR: {best_metrics['psnr']:.2f} dB")
    print(f"  SSIM: {best_metrics['ssim']:.4f}")
    print(f"  MSE:  {best_metrics['mse']:.2f}")
    print(f"\n优化报告已保存: {report_path}")

    return best_params, best_metrics


def main():
    parser = argparse.ArgumentParser(
        description='参数自动优化工具 - 找到最佳拼接参数',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  # 基础优化
  python optimize.py original.jpg cut1.jpg cut2.jpg

  # 自定义参数范围
  python optimize.py original.jpg cut1.jpg cut2.jpg --matcher loftr akaze

  # 快速模式（较少参数组合）
  python optimize.py original.jpg cut1.jpg cut2.jpg --mode fast
        """
    )

    parser.add_argument(
        'original',
        help='原始完整图像路径'
    )

    parser.add_argument(
        'images',
        nargs='+',
        help='切割的图像文件路径'
    )

    parser.add_argument(
        '--mode',
        choices=['fast', 'standard', 'exhaustive'],
        default='standard',
        help='优化模式 (默认: standard)'
    )

    parser.add_argument(
        '--matcher',
        nargs='+',
        choices=['loftr', 'akaze'],
        help='要测试的匹配器类型'
    )

    parser.add_argument(
        '--blend',
        nargs='+',
        choices=['none', 'linear', 'multiband'],
        help='要测试的融合模式'
    )

    parser.add_argument(
        '--output-dir',
        default='output/optimization',
        help='输出目录 (默认: output/optimization)'
    )

    args = parser.parse_args()

    print("=" * 60)
    print("参数自动优化工具")
    print("=" * 60)

    # 读取原始图像
    print(f"\n读取原始图像: {args.original}")
    original = cv2.imread(args.original)
    if original is None:
        print(f"错误: 无法读取原始图像")
        return 1

    # 读取切割图像
    print(f"\n读取切割图像...")
    images = []
    for path in args.images:
        img = cv2.imread(path)
        if img is None:
            print(f"警告: 无法读取 {path}")
            continue
        images.append(img)
        print(f"  - {path}")

    if len(images) < 2:
        print("错误: 需要至少2张图像")
        return 1

    # 构建参数网格
    if args.mode == 'fast':
        param_grid = {
            'matcher_type': args.matcher or ['loftr'],
            'preprocess_mode': ['standard'],
            'confidence_threshold': [0.5],
            'ransac_threshold': [5.0],
            'blend_mode': args.blend or ['linear']
        }
    elif args.mode == 'standard':
        param_grid = {
            'matcher_type': args.matcher or ['loftr', 'akaze'],
            'preprocess_mode': ['gentle', 'standard', 'aggressive'],
            'confidence_threshold': [0.3, 0.5, 0.7],
            'ransac_threshold': [3.0, 5.0, 7.0],
            'blend_mode': args.blend or ['linear', 'multiband']
        }
    else:  # exhaustive
        param_grid = {
            'matcher_type': args.matcher or ['loftr', 'akaze'],
            'preprocess_mode': ['gentle', 'standard', 'aggressive'],
            'confidence_threshold': [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8],
            'ransac_threshold': [2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0],
            'blend_mode': args.blend or ['none', 'linear', 'multiband']
        }

    # 执行优化
    best_params, best_metrics = optimize_parameters(
        images, original, param_grid, args.output_dir
    )

    if best_params is None:
        return 1

    print(f"\n所有优化结果已保存到: {args.output_dir}")

    return 0


if __name__ == '__main__':
    sys.exit(main())
