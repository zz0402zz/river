"""
诊断脚本 - 分析切割图与原图的关系
"""

import cv2
import numpy as np
import sys

def analyze_images(cut1_path, cut2_path, orig_path):
    """分析切割图与原图的关系"""

    # 读取图像
    cut1 = cv2.imread(cut1_path)
    cut2 = cv2.imread(cut2_path)
    orig = cv2.imread(orig_path)

    if cut1 is None or cut2 is None or orig is None:
        print("错误: 无法读取图像")
        return

    print("=" * 60)
    print("图像尺寸分析")
    print("=" * 60)
    print(f"切割图1: {cut1.shape[1]}x{cut1.shape[0]}")
    print(f"切割图2: {cut2.shape[1]}x{cut2.shape[0]}")
    print(f"原始图: {orig.shape[1]}x{orig.shape[0]}")
    print(f"\n切割图宽度之和: {cut1.shape[1] + cut2.shape[1]}")
    print(f"差异: {(cut1.shape[1] + cut2.shape[1]) - orig.shape[1]} 像素")

    # 尝试在原图中找到切割图1
    print("\n" + "=" * 60)
    print("切割图1在原图中的位置分析")
    print("=" * 60)

    # 尝试不同的起始位置
    best_match_x = 0
    best_score = float('inf')

    h1, w1 = cut1.shape[:2]
    h_orig, w_orig = orig.shape[:2]

    # 只搜索原图左半部分
    for x in range(0, w_orig - w1 + 1, 10):
        # 提取原图对应区域
        region = orig[:h1, x:x+w1]

        # 计算差异
        if region.shape == cut1.shape:
            diff = np.mean(np.abs(region.astype(float) - cut1.astype(float)))

            if diff < best_score:
                best_score = diff
                best_match_x = x

    print(f"最佳匹配位置: x={best_match_x}, 平均差异={best_score:.2f}")

    # 尝试在原图中找到切割图2
    print("\n" + "=" * 60)
    print("切割图2在原图中的位置分析")
    print("=" * 60)

    best_match_x2 = 0
    best_score2 = float('inf')

    h2, w2 = cut2.shape[:2]

    # 只搜索原图右半部分
    for x in range(w_orig // 2, w_orig - w2 + 1, 10):
        # 提取原图对应区域
        region = orig[:h2, x:x+w2]

        # 计算差异
        if region.shape == cut2.shape:
            diff = np.mean(np.abs(region.astype(float) - cut2.astype(float)))

            if diff < best_score2:
                best_score2 = diff
                best_match_x2 = x

    print(f"最佳匹配位置: x={best_match_x2}, 平均差异={best_score2:.2f}")

    # 分析重叠情况
    print("\n" + "=" * 60)
    print("重叠分析")
    print("=" * 60)
    cut1_end = best_match_x + w1
    cut2_start = best_match_x2

    if cut1_end > cut2_start:
        overlap = cut1_end - cut2_start
        print(f"检测到重叠: {overlap} 像素")
        print(f"切割图1范围: [{best_match_x}, {cut1_end})")
        print(f"切割图2范围: [{cut2_start}, {cut2_start + w2})")
    else:
        gap = cut2_start - cut1_end
        print(f"检测到间隙: {gap} 像素")
        print(f"切割图1范围: [{best_match_x}, {cut1_end})")
        print(f"切割图2范围: [{cut2_start}, {cut2_start + w2})")

    # 理想的拼接尺寸
    print("\n" + "=" * 60)
    print("理想拼接尺寸分析")
    print("=" * 60)

    if cut1_end > cut2_start:
        # 有重叠
        overlap = cut1_end - cut2_start
        ideal_width = w1 + w2 - overlap
        print(f"有重叠的情况:")
        print(f"  重叠区域: {overlap} 像素")
        print(f"  理想拼接宽度: {w1} + {w2} - {overlap} = {ideal_width}")
    else:
        # 有间隙
        gap = cut2_start - cut1_end
        ideal_width = w1 + gap + w2
        print(f"有间隙的情况:")
        print(f"  间隙: {gap} 像素")
        print(f"  理想拼接宽度: {w1} + {gap} + {w2} = {ideal_width}")

    print(f"  原图宽度: {w_orig}")
    print(f"  差异: {abs(ideal_width - w_orig)}")

    # 建议
    print("\n" + "=" * 60)
    print("诊断建议")
    print("=" * 60)

    if best_score < 10 and best_score2 < 10:
        print("✓ 切割图与原图匹配良好")
        print(f"✓ 建议平移量: {best_match_x2 - best_match_x - w1}")
    else:
        print("✗ 切割图与原图匹配度较差")
        print("  可能原因:")
        print("  1. 切割图经过了压缩或处理")
        print("  2. 切割方式不是简单的水平切割")
        print("  3. 图像本身有变形")


def analyze_multiple_images(cut_paths, orig_path, step=10):
    """分析多个切片与原图关系 (>=2 个切片)
    Args:
        cut_paths: 切片图像路径列表
        orig_path: 原图路径
        step: 滑窗步长
    """
    orig = cv2.imread(orig_path)
    if orig is None:
        print("错误: 无法读取原图")
        return
    h_orig, w_orig = orig.shape[:2]

    cuts = []
    for p in cut_paths:
        img = cv2.imread(p)
        if img is None:
            print(f"警告: 无法读取切片 {p}, 跳过")
            continue
        cuts.append((p, img))
    if len(cuts) < 2:
        print("错误: 有效切片少于2个")
        return

    print("="*60)
    print("多切片定位分析")
    print("="*60)
    print(f"原图尺寸: {w_orig}x{h_orig}")

    placement_info = []
    for idx, (path, cut) in enumerate(cuts, 1):
        h,w = cut.shape[:2]
        print(f"\n切片{idx}: {path} 尺寸 {w}x{h}")
        best_x = 0
        best_score = float('inf')
        h_search = min(h, h_orig)
        # 仅比较重叠的上部区域（与原逻辑一致，只用高度对齐部分）
        for x in range(0, w_orig - w + 1, step):
            region = orig[:h_search, x:x+w]
            if region.shape[:2] != (h_search, w):
                continue
            score = np.mean(np.abs(region.astype(float) - cut[:h_search, :].astype(float)))
            if score < best_score:
                best_score = score
                best_x = x
        print(f"  最佳匹配位置 x={best_x}, 平均差异={best_score:.2f}")
        placement_info.append({
            'path': path,
            'width': w,
            'height': h,
            'best_x': best_x,
            'score': best_score
        })

    # 按位置排序
    placement_info.sort(key=lambda d: d['best_x'])

    print("\n"+"="*60)
    print("重叠/间隙分析")
    print("="*60)
    total_overlap = 0
    for i in range(len(placement_info)-1):
        a = placement_info[i]
        b = placement_info[i+1]
        a_end = a['best_x'] + a['width']
        b_start = b['best_x']
        if a_end > b_start:  # overlap
            overlap = a_end - b_start
            total_overlap += overlap
            print(f"切片{i+1} 与 切片{i+2} 重叠 {overlap} 像素 (区间 [{b_start}, {a_end}))")
        else:
            gap = b_start - a_end
            print(f"切片{i+1} 与 切片{i+2} 间隙 {gap} 像素 (间隙区间 [{a_end}, {b_start}))")

    sum_widths = sum(c['width'] for c in placement_info)
    ideal_width = sum_widths - total_overlap
    leftmost = placement_info[0]['best_x']
    rightmost_end = placement_info[-1]['best_x'] + placement_info[-1]['width']
    union_width = rightmost_end - leftmost

    print("\n"+"="*60)
    print("理想拼接尺寸")
    print("="*60)
    print(f"所有切片宽度之和: {sum_widths}")
    print(f"累计重叠: {total_overlap}")
    print(f"理想去重后宽度: {ideal_width}")
    print(f"位置区间并集宽度: {union_width}")
    print(f"原图宽度: {w_orig}")
    print(f"与原图宽度差异: {abs(w_orig - ideal_width)}")

    print("\n"+"="*60)
    print("诊断建议")
    print("="*60)
    avg_score = np.mean([c['score'] for c in placement_info])
    if avg_score < 10:
        print("✓ 切片与原图整体匹配良好")
    else:
        print("✗ 切片与原图匹配差异较大，建议检查切片来源或是否经过压缩/变形")
    if total_overlap == 0:
        print("• 未检测到重叠，可能需要扩大切片范围以保证拼接过渡质量")
    print("• 可据理想宽度与原图差异调整切片裁剪策略")

if __name__ == '__main__':
    if len(sys.argv) < 4:
        print("使用方法: python diagnose.py <切片1> <切片2> [切片3 ...] <原图>")
        print("示例: python diagnose.py data/1.1.jpg data/1.2.jpg data/original.jpg")
        sys.exit(1)
    # 最后一个参数视为原图，其余为切片
    orig_path = sys.argv[-1]
    cut_paths = sys.argv[1:-1]
    if len(cut_paths) == 2:
        analyze_images(cut_paths[0], cut_paths[1], orig_path)
    else:
        analyze_multiple_images(cut_paths, orig_path)
