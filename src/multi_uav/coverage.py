"""多无人机横向覆盖规划。"""

import math
from dataclasses import dataclass

from .models import CoverageInterval, CoveragePlan


def _validate_coverage_inputs(
    river_width: float,
    footprint_width: float,
    overlap_ratio: float,
    redundancy: float = 1.0,
) -> None:
    if river_width <= 0:
        raise ValueError("river_width must be greater than 0")
    if footprint_width <= 0:
        raise ValueError("footprint_width must be greater than 0")
    if not 0 <= overlap_ratio < 1:
        raise ValueError("overlap_ratio must be in [0, 1)")
    if redundancy <= 0:
        raise ValueError("redundancy must be greater than 0")


def required_uav_count(
    river_width: float,
    footprint_width: float,
    overlap_ratio: float,
    redundancy: float = 1.0,
    minimum: int = 2,
) -> int:
    """计算覆盖河宽所需的最少无人机数量。"""
    _validate_coverage_inputs(river_width, footprint_width, overlap_ratio, redundancy)
    if minimum < 1:
        raise ValueError("minimum must be at least 1")

    target_width = river_width * redundancy
    if target_width <= footprint_width:
        return max(minimum, 1)

    step_width = footprint_width * (1.0 - overlap_ratio)
    count = math.ceil((target_width - footprint_width) / step_width) + 1
    return max(minimum, count)


@dataclass(frozen=True)
class CoveragePlanner:
    """根据河宽、视场和重叠率规划 N 台无人机覆盖区间。"""

    river_width: float
    footprint_width: float
    overlap_ratio: float
    redundancy: float = 1.0
    minimum_count: int = 2

    def plan(self) -> CoveragePlan:
        _validate_coverage_inputs(
            self.river_width,
            self.footprint_width,
            self.overlap_ratio,
            self.redundancy,
        )
        count = required_uav_count(
            self.river_width,
            self.footprint_width,
            self.overlap_ratio,
            self.redundancy,
            self.minimum_count,
        )
        step_width = self.footprint_width * (1.0 - self.overlap_ratio)
        intervals = tuple(
            CoverageInterval(
                uav_id=f"uav_{index + 1}",
                start=index * step_width,
                end=index * step_width + self.footprint_width,
            )
            for index in range(count)
        )
        return CoveragePlan(
            required_count=count,
            river_width=self.river_width,
            footprint_width=self.footprint_width,
            overlap_ratio=self.overlap_ratio,
            redundancy=self.redundancy,
            intervals=intervals,
        )
