"""
基础使用示例
演示如何使用TidalStitcher拼接两张图像
"""

import sys
import os
import cv2

# 添加父目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.stitcher import create_stitcher


def main():
    """基础拼接示例"""

    # 1. 读取图像
    print("读取图像...")
    img1 = cv2.imread('../data/1.1.jpg')  # 替换为你的图像路径
    img2 = cv2.imread('../data/1.2.jpg')

    if img1 is None or img2 is None:
        print("错误: 无法读取图像")
        print("请将图像文件放在 data/ 目录下")
        return

    print(f"图像1尺寸: {img1.shape}")
    print(f"图像2尺寸: {img2.shape}")

    # 2. 创建拼接器（使用平衡模式）
    print("\n创建拼接器...")
    stitcher = create_stitcher(preset='balanced')

    # 3. 拼接图像
    print("\n开始拼接...")
    result = stitcher.stitch_pair(img1, img2)

    # 4. 保存结果
    if result is not None:
        output_path = '../output/result_basic.jpg'
        os.makedirs('../output', exist_ok=True)
        cv2.imwrite(output_path, result)
        print(f"\n拼接成功！结果已保存到: {output_path}")
        print(f"结果尺寸: {result.shape}")
    else:
        print("\n拼接失败！")


if __name__ == '__main__':
    main()
