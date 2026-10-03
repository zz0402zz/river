"""实验性接缝能量与路径搜索，尚未接入实际拼接。

掩膜由调用者提供；本模块不检测潮头，也不执行图像融合。
"""

from typing import List, Optional, Sequence, Tuple

Matrix = Sequence[Sequence[float]]
BoolMatrix = Sequence[Sequence[bool]]


def build_seam_energy(
    difference_map: Matrix,
    tide_front_mask: Optional[BoolMatrix] = None,
    dynamic_mask: Optional[BoolMatrix] = None,
    static_mask: Optional[BoolMatrix] = None,
    tide_penalty: float = 10.0,
    dynamic_penalty: float = 3.0,
    static_discount: float = 0.5,
) -> List[List[float]]:
    """生成接缝能量图，潮头和动态水面区域代价更高。"""
    height, width = _matrix_shape(difference_map)
    _validate_optional_mask(tide_front_mask, height, width, "tide_front_mask")
    _validate_optional_mask(dynamic_mask, height, width, "dynamic_mask")
    _validate_optional_mask(static_mask, height, width, "static_mask")

    energy: List[List[float]] = []
    for y, row in enumerate(difference_map):
        energy_row = []
        for x, value in enumerate(row):
            cost = float(value)
            if static_mask is not None and static_mask[y][x]:
                cost *= static_discount
            if dynamic_mask is not None and dynamic_mask[y][x]:
                cost += dynamic_penalty
            if tide_front_mask is not None and tide_front_mask[y][x]:
                cost += tide_penalty
            energy_row.append(cost)
        energy.append(energy_row)
    return energy


def find_vertical_seam(energy: Matrix) -> List[Tuple[int, int]]:
    """用动态规划寻找从上到下的最低能量竖向接缝。"""
    height, width = _matrix_shape(energy)
    cumulative = [[0.0 for _ in range(width)] for _ in range(height)]
    backtrack = [[0 for _ in range(width)] for _ in range(height)]

    for x in range(width):
        cumulative[0][x] = float(energy[0][x])

    for y in range(1, height):
        for x in range(width):
            prev_candidates = [px for px in (x - 1, x, x + 1) if 0 <= px < width]
            prev_x = min(prev_candidates, key=lambda px: cumulative[y - 1][px])
            cumulative[y][x] = float(energy[y][x]) + cumulative[y - 1][prev_x]
            backtrack[y][x] = prev_x

    x = min(range(width), key=lambda col: cumulative[-1][col])
    seam = []
    for y in range(height - 1, -1, -1):
        seam.append((y, x))
        x = backtrack[y][x]
    seam.reverse()
    return seam


def _matrix_shape(matrix: Matrix) -> Tuple[int, int]:
    if not matrix:
        raise ValueError("matrix must not be empty")
    width = len(matrix[0])
    if width == 0:
        raise ValueError("matrix rows must not be empty")
    for row in matrix:
        if len(row) != width:
            raise ValueError("matrix rows must have equal length")
    return len(matrix), width


def _validate_optional_mask(
    mask: Optional[BoolMatrix],
    height: int,
    width: int,
    name: str,
) -> None:
    if mask is None:
        return
    mask_height, mask_width = _matrix_shape(mask)
    if mask_height != height or mask_width != width:
        raise ValueError(f"{name} shape must match difference_map")
