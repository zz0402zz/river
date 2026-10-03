"""诊断同一原图的水平切片，不用于真实多视角或动态水面配准。"""

import argparse
import sys

import numpy as np

from src.image_io import load_images


def locate_horizontal_crop(cut, original, step=10):
    """全宽粗搜索切片位置；step=1 时逐像素搜索，默认不保证亚步长精度。"""
    if step <= 0:
        raise ValueError("搜索步长必须大于0")
    if cut.size == 0 or original.size == 0:
        raise ValueError("图像不能为空")
    if cut.ndim != original.ndim or cut.shape[2:] != original.shape[2:]:
        raise ValueError("切片与原图的通道数必须相同")
    height = min(cut.shape[0], original.shape[0])
    width = cut.shape[1]
    last_x = original.shape[1] - width
    if last_x < 0:
        raise ValueError("切片宽度不能大于原图宽度")
    positions = list(range(0, last_x + 1, step))
    if positions[-1] != last_x:
        positions.append(last_x)
    target = cut[:height].astype(np.float32)
    best_x, best_score = 0, float("inf")
    for x in positions:
        region = original[:height, x:x + width].astype(np.float32)
        score = float(np.mean(np.abs(region - target)))
        if score < best_score:
            best_x, best_score = x, score
    return best_x, best_score


def summarize_coverage(placements):
    """区分实际覆盖并集、重复覆盖和包含空缺的总跨度。"""
    if not placements:
        raise ValueError("至少需要一个切片位置")
    intervals = sorted((item["best_x"], item["best_x"] + item["width"])
                       for item in placements)
    start, end = intervals[0]
    covered = 0
    for next_start, next_end in intervals[1:]:
        if next_start > end:
            covered += end - start
            start, end = next_start, next_end
        else:
            end = max(end, next_end)
    covered += end - start
    span = max(right for _, right in intervals) - intervals[0][0]
    total = sum(item["width"] for item in placements)
    return {
        "total_width": total,
        "covered_width": covered,
        "duplicate_width": total - covered,
        "span_width": span,
        "gap_width": span - covered,
    }


def analyze_multiple_images(cut_paths, orig_path, step=10):
    """统一分析两张或更多切片；输入错误时拒绝生成不完整诊断。"""
    if len(cut_paths) < 2:
        raise ValueError("至少需要两张切片")
    original, *cuts = load_images([orig_path, *cut_paths], strict=True)
    print(f"原图尺寸: {original.shape[1]}x{original.shape[0]}")
    print(f"水平搜索步长: {step}px；只比较顶部对齐区域，不估计旋转和透视")
    placements = []
    for path, cut in zip(cut_paths, cuts):
        x, score = locate_horizontal_crop(cut, original, step)
        placements.append({
            "path": str(path), "width": cut.shape[1], "height": cut.shape[0],
            "best_x": x, "score": score,
        })
        print(f"  {path}: x={x}, 平均绝对差异={score:.2f}")
    placements.sort(key=lambda item: item["best_x"])
    summary = summarize_coverage(placements)
    print(f"切片宽度总和: {summary['total_width']}px")
    print(f"重复覆盖宽度: {summary['duplicate_width']}px")
    print(f"实际覆盖并集宽度: {summary['covered_width']}px")
    print(f"整体跨度: {summary['span_width']}px")
    print(f"跨度内未覆盖宽度: {summary['gap_width']}px")
    print("以上是水平切片诊断，不代表真实多无人机拼接精度。")
    return {"placements": placements, **summary}


def analyze_images(cut1_path, cut2_path, orig_path):
    """兼容旧双图接口，搜索行为与多图入口一致。"""
    return analyze_multiple_images([cut1_path, cut2_path], orig_path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", help="切片1 切片2 [切片3 ...] 原图")
    parser.add_argument("--step", type=int, default=10, help="水平搜索步长，默认10像素")
    args = parser.parse_args()
    if len(args.paths) < 3:
        parser.error("需要至少两张切片和一张原图")
    if args.step <= 0:
        parser.error("--step 必须大于0")
    analyze_multiple_images(args.paths[:-1], args.paths[-1], args.step)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as exc:
        print(f"错误: {exc}", file=sys.stderr)
        sys.exit(1)
