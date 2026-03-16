"""
随机切片脚本
将一张原始图像沿水平方向随机切成多段（可选重叠），用于后续拼接测试。

使用示例:
  python slice_random.py input.jpg --num 3 -o output/slices
  python slice_random.py input.jpg --num 5 --min-width-px 200 --max-overlap-px 50 --seed 42

参数说明:
  --num              切片数量 (>=2)
  --min-width-px     每个切片最小宽度 (默认 50)
  --max-overlap-px   相邻切片最大随机重叠宽度 (默认 0 表示无重叠)
  --seed             随机种子 (可复现)
  -o/--output        输出目录 (默认 output/slices)

输出:
  output/slices/part_01.jpg ... part_N.jpg
  同时在控制台打印每个切片的起止范围与实际宽度。
"""
import cv2
import os
import sys
import argparse
import random

def generate_widths(total_width: int, num: int, min_width: int, rng: random.Random):
    """生成满足最小宽度约束的随机分段宽度列表(无重叠)。"""
    widths = []
    remaining = total_width
    remaining_segments = num
    for i in range(num - 1):
        # 可分配的最大宽度，需保证剩余段至少有最小宽度
        max_w = remaining - (remaining_segments - 1) * min_width
        if max_w < min_width:
            # 约束不满足，回退均分
            avg = remaining // remaining_segments
            widths.extend([avg] * (remaining_segments - 1))
            remaining -= avg * (remaining_segments - 1)
            break
        w = rng.randint(min_width, max_w)
        widths.append(w)
        remaining -= w
        remaining_segments -= 1
    widths.append(remaining)  # 最后一个段
    return widths

def apply_overlap(widths, max_overlap: int, rng: random.Random):
    """根据最大重叠生成重叠后的起止坐标。返回 [(start,end), ...]。"""
    # 初始无重叠位置累积
    positions = []
    cur = 0
    for w in widths:
        positions.append(cur)
        cur += w
    positions.append(cur)  # 终点
    # 为每个内部边界生成重叠
    intervals = []
    for i in range(len(widths)):
        start = positions[i]
        end = positions[i+1]
        # 左侧扩展
        if i > 0 and max_overlap > 0:
            left_ol = rng.randint(0, max_overlap)
            start = max(0, start - left_ol)
        # 右侧扩展
        if i < len(widths) - 1 and max_overlap > 0:
            right_ol = rng.randint(0, max_overlap)
            end = min(positions[-1], end + right_ol)
        intervals.append((start, end))
    return intervals

def main():
    parser = argparse.ArgumentParser(
        description='随机水平切片工具 - 生成用于拼接测试的图像片段',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='示例: python slice_random.py input.jpg --num 4 --max-overlap-px 40'
    )
    parser.add_argument('image', help='输入原始图像路径')
    parser.add_argument('--num', type=int, default=3, help='切片数量 (>=2)')
    parser.add_argument('--min-width-px', type=int, default=50, help='最小切片宽度')
    parser.add_argument('--max-overlap-px', type=int, default=0, help='相邻最大重叠宽度')
    parser.add_argument('--seed', type=int, help='随机种子')
    parser.add_argument('-o', '--output', default='output/slices', help='输出目录')
    args = parser.parse_args()

    if args.num < 2:
        print('错误: --num 必须 >= 2')
        return 1

    if not os.path.exists(args.image):
        print(f'错误: 图像文件不存在: {args.image}')
        return 1

    img = cv2.imread(args.image)
    if img is None:
        print('错误: 无法读取图像')
        return 1

    h, w = img.shape[:2]
    print('='*60)
    print('随机切片工具')
    print('='*60)
    print(f'输入图像尺寸: {w}x{h}')

    rng = random.Random(args.seed) if args.seed is not None else random.Random()

    if args.min_width_px * args.num > w:
        print('警告: 最小宽度总和超过原图宽度，放宽约束为均分')
        base = w // args.num
        widths = [base]*(args.num-1) + [w - base*(args.num-1)]
    else:
        widths = generate_widths(w, args.num, args.min_width_px, rng)

    intervals = apply_overlap(widths, args.max_overlap_px, rng)

    os.makedirs(args.output, exist_ok=True)

    print('\n生成切片:')
    for i, (start, end) in enumerate(intervals, 1):
        part = img[:, start:end]
        out_path = os.path.join(args.output, f'part_{i:02d}.jpg')
        cv2.imwrite(out_path, part)
        print(f'  切片{i:02d}: 范围[{start},{end}) 宽度={end-start} 保存 -> {out_path}')

    print('\n切片总览:')
    total_union = intervals[-1][1] - intervals[0][0]
    sum_widths = sum(end-start for start,end in intervals)
    print(f'  切片数量: {len(intervals)}')
    print(f'  覆盖区间宽度(并集): {total_union}')
    print(f'  各切片宽度之和(含重叠): {sum_widths}')
    print(f'  原图宽度: {w}')

    print('\n完成! 现在可使用 diagnose.py 进行定位分析或 main.py 进行拼接测试。')
    return 0

if __name__ == '__main__':
    sys.exit(main())
