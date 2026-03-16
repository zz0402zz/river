"""
验证与优化示例
演示如何使用评估器验证拼接质量
"""

import sys
import os

# 添加父目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import cv2
from src.stitcher import create_stitcher
from src.evaluator import create_evaluator


def example_basic_validation():
    """示例1: 基础验证 - 拼接并与原图对比"""
    print("\n" + "="*60)
    print("示例1: 基础验证")
    print("="*60)

    # 读取切割的图像
    img1 = cv2.imread('../data/1.1.jpg')
    img2 = cv2.imread('../data/1.2.jpg')

    if img1 is None or img2 is None:
        print("提示: 请将切割的图像放在 data/ 目录下")
        print("  - data/1.1.jpg (左半部分)")
        print("  - data/1.2.jpg (右半部分)")
        return

    # 执行拼接
    print("\n执行拼接...")
    stitcher = create_stitcher('balanced')
    result = stitcher.stitch_pair(img1, img2)

    if result is None:
        print("拼接失败")
        return

    # 如果有原始完整图像，进行对比
    original_path = '../data/original.jpg'
    if os.path.exists(original_path):
        print(f"\n发现原始图像: {original_path}")
        original = cv2.imread(original_path)

        # 创建评估器
        evaluator = create_evaluator()

        # 与原图对比
        metrics = evaluator.compare_with_ground_truth(result, original)

        # 创建可视化对比
        os.makedirs('../output', exist_ok=True)
        evaluator.create_comparison_visualization(
            result, original, '../output/comparison.jpg'
        )

        print(f"\n可以在 output/comparison.jpg 中查看详细对比")
    else:
        print(f"\n提示: 如需与原图对比，请将原始完整图像保存为:")
        print(f"  {original_path}")

        # 只评估拼接质量
        evaluator = create_evaluator()
        metrics = evaluator.evaluate_stitching_quality(result)

    # 保存结果
    os.makedirs('../output', exist_ok=True)
    cv2.imwrite('../output/validated_result.jpg', result)
    print(f"\n拼接结果已保存: output/validated_result.jpg")


def example_compare_methods():
    """示例2: 比较不同方法的拼接质量"""
    print("\n" + "="*60)
    print("示例2: 比较不同拼接方法")
    print("="*60)

    # 读取图像
    img1 = cv2.imread('../data/1.1.jpg')
    img2 = cv2.imread('../data/1.2.jpg')
    original = cv2.imread('../data/original.jpg')

    if img1 is None or img2 is None:
        print("跳过: 图像文件不存在")
        return

    if original is None:
        print("跳过: 需要原始图像进行对比")
        return

    evaluator = create_evaluator()
    results = {}

    # 测试不同预设
    presets = ['fast', 'balanced', 'quality']

    for preset in presets:
        print(f"\n测试 {preset} 模式...")
        stitcher = create_stitcher(preset)
        result = stitcher.stitch_pair(img1, img2)

        if result is not None:
            metrics = evaluator.compare_with_ground_truth(result, original)
            results[preset] = metrics

            # 保存结果
            os.makedirs('../output', exist_ok=True)
            cv2.imwrite(f'../output/result_{preset}.jpg', result)

    # 比较结果
    print("\n" + "="*60)
    print("对比总结")
    print("="*60)
    print(f"\n{'模式':<12} {'PSNR (dB)':<12} {'SSIM':<12} {'MSE':<12}")
    print("-" * 50)

    for preset, metrics in results.items():
        print(f"{preset:<12} {metrics['psnr']:<12.2f} {metrics['ssim']:<12.4f} {metrics['mse']:<12.2f}")

    # 找出最佳方法
    best_preset = max(results.items(), key=lambda x: x[1]['ssim'])[0]
    print(f"\n推荐使用: {best_preset} 模式")


def example_quality_assessment():
    """示例3: 详细质量评估"""
    print("\n" + "="*60)
    print("示例3: 详细质量评估")
    print("="*60)

    # 读取已有的拼接结果
    result_path = '../output/result.jpg'
    if not os.path.exists(result_path):
        print(f"跳过: 请先运行拼接生成 {result_path}")
        return

    result = cv2.imread(result_path)
    evaluator = create_evaluator()

    # 评估拼接质量（不需要原图）
    print("\n拼接质量评估（无需原图）:")
    quality_metrics = evaluator.evaluate_stitching_quality(result)

    # 如果有原图，进行完整评估
    original_path = '../data/original.jpg'
    if os.path.exists(original_path):
        original = cv2.imread(original_path)
        print("\n与原图对比:")
        comparison_metrics = evaluator.compare_with_ground_truth(result, original)

        # 综合所有指标
        all_metrics = {**quality_metrics, **comparison_metrics}

        # 保存指标到JSON
        import json
        metrics_path = '../output/metrics.json'
        with open(metrics_path, 'w', encoding='utf-8') as f:
            json.dump(all_metrics, f, indent=2, ensure_ascii=False)
        print(f"\n所有评估指标已保存到: {metrics_path}")


def main():
    """运行所有示例"""
    print("=" * 60)
    print("拼接验证与评估示例")
    print("=" * 60)

    # 运行示例
    example_basic_validation()

    input("\n按Enter继续下一个示例...")
    example_compare_methods()

    input("\n按Enter继续下一个示例...")
    example_quality_assessment()

    print("\n" + "="*60)
    print("所有示例运行完成！")
    print("="*60)


if __name__ == '__main__':
    main()
