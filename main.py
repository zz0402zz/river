"""
涌潮图像拼接 - 主程序
命令行工具用于拼接涌潮图像
"""

import sys
import argparse
from src import __version__
from src.image_io import load_images, save_image as save_result


def main():
    parser = argparse.ArgumentParser(description='涌潮图像拼接工具')
    parser.add_argument('images', nargs='*', help='输入图像路径')
    parser.add_argument('-o', '--output', default='output/result.jpg', help='输出路径')
    parser.add_argument('--preset', choices=['fast', 'balanced', 'quality', 'multi-uav'], default='balanced')
    parser.add_argument('--matcher', choices=['loftr', 'akaze'])
    parser.add_argument('--blend', choices=['none', 'linear', 'multiband'])
    parser.add_argument('--preprocess', choices=['gentle', 'standard', 'aggressive'])
    parser.add_argument('--confidence', type=float, help='匹配置信度阈值')
    parser.add_argument('--ransac-threshold', type=float, help='RANSAC阈值')
    parser.add_argument('--max-size', type=int, default=1024, help='最大图像尺寸')
    parser.add_argument('--no-enhance', action='store_true', help='禁用预处理')
    parser.add_argument('--metadata', help='多无人机元数据CSV路径')
    parser.add_argument('--river-width', type=float, help='河流横向宽度')
    parser.add_argument('--footprint-width', type=float, help='单架无人机地面覆盖宽度')
    parser.add_argument('--overlap-ratio', type=float, default=0.3, help='相邻无人机画面期望重叠率')
    parser.add_argument('--redundancy', type=float, default=1.0, help='覆盖安全冗余系数')
    parser.add_argument('--tide-speed', type=float, default=1.0, help='涌潮传播速度')
    parser.add_argument('--max-spatial-error', type=float, default=1.0, help='允许同步空间误差')
    parser.add_argument('--plan-only', action='store_true', help='仅输出多无人机规划，不执行图像拼接')
    args = parser.parse_args()

    print("=" * 50)
    print(f"涌潮图像拼接工具 v{__version__}")
    print("=" * 50)

    if not validate_common_args(args):
        return 1

    if args.preset == 'multi-uav':
        return run_multi_uav_mode(args)

    if len(args.images) < 2:
        print("错误: 至少需要2张图像")
        return 1

    # 加载图像
    images = load_images(args.images)
    if len(images) < 2:
        print("错误: 有效图像少于2张")
        return 1

    from src.stitcher import TidalStitcher, resolve_stitcher_config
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
        save_result(result, args.output)
        return 0

    print("\n拼接失败!")
    return 1


def validate_common_args(args) -> bool:
    """校验普通模式和多无人机模式共享的参数。"""
    if args.max_size <= 0:
        print("错误: --max-size 必须大于 0")
        return False

    if args.confidence is not None and not 0.0 <= args.confidence <= 1.0:
        print("错误: --confidence 必须在 0 到 1 之间")
        return False

    if args.ransac_threshold is not None and args.ransac_threshold <= 0:
        print("错误: --ransac-threshold 必须大于 0")
        return False

    if args.overlap_ratio is not None and not 0.0 <= args.overlap_ratio < 1.0:
        print("错误: --overlap-ratio 必须在 [0, 1) 范围内")
        return False

    if args.redundancy <= 0:
        print("错误: --redundancy 必须大于 0")
        return False

    if args.tide_speed <= 0:
        print("错误: --tide-speed 必须大于 0")
        return False

    if args.max_spatial_error < 0:
        print("错误: --max-spatial-error 必须大于或等于 0")
        return False

    return True


def run_multi_uav_mode(args) -> int:
    """执行多无人机同步拼接模式。"""
    from src.multi_uav.metadata import parse_metadata_csv
    from src.multi_uav.models import UAVFrame
    from src.multi_uav.stitcher import MultiUAVTidalStitcher

    if args.river_width is None or args.river_width <= 0:
        print("错误: multi-uav 模式需要 --river-width 且必须大于 0")
        return 1
    if args.footprint_width is None or args.footprint_width <= 0:
        print("错误: multi-uav 模式需要 --footprint-width 且必须大于 0")
        return 1

    if args.metadata:
        frames = parse_metadata_csv(args.metadata)
    else:
        if len(args.images) < 2:
            print("错误: multi-uav 模式需要 --metadata，或至少提供2张图像路径")
            return 1
        step = args.footprint_width * (1.0 - args.overlap_ratio)
        frames = [
            UAVFrame(
                image_path=path,
                uav_id=f"uav_{index + 1}",
                timestamp=0.0,
                center_x=args.footprint_width / 2.0 + index * step,
                footprint_width=args.footprint_width,
            )
            for index, path in enumerate(args.images)
        ]

    planner = MultiUAVTidalStitcher(
        river_width=args.river_width,
        footprint_width=args.footprint_width,
        overlap_ratio=args.overlap_ratio,
        redundancy=args.redundancy,
        tide_speed=args.tide_speed,
        max_spatial_error=args.max_spatial_error,
    )
    plan = planner.plan(frames)
    print_multi_uav_plan(plan)

    if args.plan_only:
        return 0

    selected_paths = [frame.image_path for frame in plan.frame_set.frames]
    images = load_images(selected_paths, strict=True)
    if len(images) < 2:
        print("错误: 有效图像少于2张")
        return 1

    from src.stitcher import TidalStitcher, resolve_stitcher_config
    config = resolve_stitcher_config(
        'fast',
        matcher_type=args.matcher,
        preprocess_mode=args.preprocess,
        blend_mode=args.blend,
        confidence_threshold=args.confidence,
        ransac_threshold=args.ransac_threshold,
        max_image_size=args.max_size,
    )
    stitcher = TidalStitcher(**config)
    result = stitcher.stitch_multiple(images, enhance=not args.no_enhance)
    if result is None:
        print("\n拼接失败!")
        return 1

    save_result(result, args.output)
    return 0


def print_multi_uav_plan(plan) -> None:
    """打印多无人机规划诊断。"""
    print("\n多无人机同步拼接规划")
    print("-" * 50)
    print(f"建议无人机数量: {plan.coverage_plan.required_count}")
    print(f"目标覆盖宽度: {plan.coverage_plan.target_width:.2f}")
    print(f"选中帧数量: {len(plan.frame_set.frames)}")
    print(f"时间差: {plan.frame_set.time_spread:.3f}s / 允许 {plan.frame_set.allowed_time_spread:.3f}s")
    print(f"时间同步: {'是' if plan.frame_set.is_synchronized else '否'}")
    print(f"重叠图连通: {'是' if plan.overlap_graph.is_connected else '否'}")
    print(f"全局置信度: {plan.confidence:.3f}")
    print("选中帧:")
    for frame in plan.frame_set.frames:
        print(f"  - {frame.uav_id}: {frame.image_path} @ {frame.timestamp:.3f}s")
    if plan.warnings:
        print("警告:")
        for warning in plan.warnings:
            print(f"  - {warning}")


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError) as exc:
        print(f"错误: {exc}", file=sys.stderr)
        sys.exit(1)
