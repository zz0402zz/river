"""
高级使用示例
演示如何自定义参数和拼接多张图像
"""

import sys
import os
import cv2
import glob

# 添加父目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.stitcher import TidalStitcher
from src.preprocessor import create_preprocessor
from src.matcher import create_matcher


def example1_custom_parameters():
    """示例1: 自定义参数"""
    print("\n" + "="*60)
    print("示例1: 使用自定义参数")
    print("="*60)

    # 读取图像
    img1 = cv2.imread('../data/1.1.jpg')
    img2 = cv2.imread('../data/1.2.jpg')

    if img1 is None or img2 is None:
        print("跳过: 图像文件不存在")
        return

    # 创建自定义拼接器
    stitcher = TidalStitcher(
        matcher_type='loftr',           # 使用LoFTR匹配
        preprocess_mode='aggressive',    # 激进的预处理
        confidence_threshold=0.6,        # 提高置信度阈值
        ransac_threshold=3.0,            # 降低RANSAC阈值以提高精度
        blend_mode='multiband'           # 多频段融合
    )

    # 拼接
    result = stitcher.stitch_pair(img1, img2)

    if result is not None:
        cv2.imwrite('../output/result_custom.jpg', result)
        print("结果已保存到: output/result_custom.jpg")


def example2_multiple_images():
    """示例2: 拼接多张图像"""
    print("\n" + "="*60)
    print("示例2: 拼接多张图像")
    print("="*60)

    # 读取data目录下的所有图像
    image_files = sorted(glob.glob('../data/*.jpg'))

    if len(image_files) < 2:
        print("跳过: 图像数量不足")
        return

    # 加载图像
    images = []
    for file in image_files:
        img = cv2.imread(file)
        if img is not None:
            images.append(img)
            print(f"已加载: {file}")

    if len(images) < 2:
        print("跳过: 成功加载的图像少于2张")
        return

    # 创建拼接器
    stitcher = TidalStitcher(
        matcher_type='loftr',
        preprocess_mode='standard',
        blend_mode='linear'
    )

    # 拼接多张图像
    result = stitcher.stitch_multiple(images)

    if result is not None:
        os.makedirs('../output', exist_ok=True)
        cv2.imwrite('../output/result_multiple.jpg', result)
        print(f"\n拼接成功！共拼接 {len(images)} 张图像")
        print("结果已保存到: output/result_multiple.jpg")


def example3_preprocessing():
    """示例3: 测试不同的预处理方法"""
    print("\n" + "="*60)
    print("示例3: 测试不同的预处理方法")
    print("="*60)

    # 读取图像
    img = cv2.imread('../data/image1.jpg')

    if img is None:
        print("跳过: 图像文件不存在")
        return

    # 测试不同的预处理模式
    modes = ['gentle', 'standard', 'aggressive']

    for mode in modes:
        preprocessor = create_preprocessor(mode)
        enhanced, edges = preprocessor.preprocess(img)

        # 保存结果
        os.makedirs('../output', exist_ok=True)
        cv2.imwrite(f'../output/preprocess_{mode}.jpg', enhanced)
        cv2.imwrite(f'../output/edges_{mode}.jpg', edges)
        print(f"已保存 {mode} 模式的预处理结果")


def example4_matcher_comparison():
    """示例4: 比较不同的匹配方法"""
    print("\n" + "="*60)
    print("示例4: 比较LoFTR和AKAZE匹配方法")
    print("="*60)

    # 读取图像
    img1 = cv2.imread('../data/1.1.jpg')
    img2 = cv2.imread('../data/1.2.jpg')

    if img1 is None or img2 is None:
        print("跳过: 图像文件不存在")
        return

    # 测试LoFTR
    print("\n测试LoFTR...")
    stitcher_loftr = TidalStitcher(matcher_type='loftr')
    result_loftr = stitcher_loftr.stitch_pair(img1, img2)

    if result_loftr is not None:
        cv2.imwrite('../output/result_loftr.jpg', result_loftr)
        print("LoFTR结果已保存")

    # 测试AKAZE
    print("\n测试AKAZE...")
    stitcher_akaze = TidalStitcher(matcher_type='akaze')
    result_akaze = stitcher_akaze.stitch_pair(img1, img2)

    if result_akaze is not None:
        cv2.imwrite('../output/result_akaze.jpg', result_akaze)
        print("AKAZE结果已保存")


def main():
    """运行所有示例"""
    print("涌潮图像拼接 - 高级示例")

    # 创建输出目录
    os.makedirs('../output', exist_ok=True)

    # 运行示例
    example1_custom_parameters()
    example2_multiple_images()
    example3_preprocessing()
    example4_matcher_comparison()

    print("\n" + "="*60)
    print("所有示例运行完成！")
    print("请查看 output/ 目录中的结果")
    print("="*60)


if __name__ == '__main__':
    main()
