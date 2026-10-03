"""多无人机覆盖重叠图。"""

from dataclasses import dataclass
from typing import Sequence

from .models import CoverageInterval, OverlapEdge, OverlapGraph


@dataclass(frozen=True)
class OverlapGraphBuilder:
    """根据横向覆盖区间建立相邻无人机重叠图。"""

    min_overlap_ratio: float = 0.1

    def build(self, intervals: Sequence[CoverageInterval]) -> OverlapGraph:
        if not 0 <= self.min_overlap_ratio <= 1:
            raise ValueError("min_overlap_ratio must be in [0, 1]")
        if len(intervals) < 2:
            raise ValueError("at least two intervals are required")

        ordered = tuple(sorted(intervals, key=lambda interval: (interval.start, interval.end)))
        edges = []
        for left, right in zip(ordered, ordered[1:]):
            overlap_width = left.overlap_width(right)
            denominator = min(left.width, right.width)
            overlap_ratio = 0.0 if denominator <= 0 else overlap_width / denominator
            if overlap_ratio >= self.min_overlap_ratio:
                edges.append(
                    OverlapEdge(
                        left_id=left.uav_id,
                        right_id=right.uav_id,
                        overlap_width=overlap_width,
                        overlap_ratio=overlap_ratio,
                    )
                )

        return OverlapGraph(
            nodes=tuple(interval.uav_id for interval in ordered),
            edges=tuple(edges),
            is_connected=len(edges) == len(ordered) - 1,
        )
