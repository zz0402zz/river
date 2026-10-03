"""多无人机涌潮同步拼接规划器。"""

from dataclasses import dataclass
from typing import Sequence, Tuple

from .coverage import CoveragePlanner
from .frame_selection import FrameSetSelector, allowed_time_spread
from .models import CoverageInterval, MultiUAVPlan, UAVFrame
from .overlap_graph import OverlapGraphBuilder


@dataclass(frozen=True)
class MultiUAVTidalStitcher:
    """面向多无人机同步涌潮观测的高层规划器。"""

    river_width: float
    footprint_width: float
    overlap_ratio: float
    redundancy: float = 1.0
    tide_speed: float = 1.0
    max_spatial_error: float = 1.0
    max_time_delta: float | None = None
    min_overlap_ratio: float | None = None

    def plan(self, frames: Sequence[UAVFrame]) -> MultiUAVPlan:
        """构建多无人机同步拼接规划结果。"""
        if len(frames) < 2:
            raise ValueError("at least two UAV frames are required")

        coverage_plan = CoveragePlanner(
            river_width=self.river_width,
            footprint_width=self.footprint_width,
            overlap_ratio=self.overlap_ratio,
            redundancy=self.redundancy,
        ).plan()
        time_delta = self.max_time_delta
        if time_delta is None:
            time_delta = allowed_time_spread(self.tide_speed, self.max_spatial_error)

        frame_set = FrameSetSelector(max_time_delta=time_delta).select_best(frames)
        intervals, interval_warnings = self._coverage_intervals_for_frames(frame_set.frames)
        graph = OverlapGraphBuilder(
            min_overlap_ratio=self._effective_min_overlap_ratio()
        ).build(intervals)

        warnings = list(interval_warnings)
        if len(frame_set.frames) < coverage_plan.required_count:
            warnings.append(
                f"selected {len(frame_set.frames)} UAVs, fewer than planned {coverage_plan.required_count}"
            )
        if not frame_set.is_synchronized:
            warnings.append(
                f"time spread {frame_set.time_spread:.3f}s exceeds allowed {frame_set.allowed_time_spread:.3f}s"
            )
        if not graph.is_connected:
            warnings.append("overlap graph is not connected")

        confidence = frame_set.confidence
        if len(frame_set.frames) < coverage_plan.required_count:
            confidence *= len(frame_set.frames) / coverage_plan.required_count
        if not graph.is_connected:
            confidence *= 0.4

        return MultiUAVPlan(
            coverage_plan=coverage_plan,
            frame_set=frame_set,
            overlap_graph=graph,
            confidence=max(0.0, min(1.0, confidence)),
            warnings=tuple(warnings),
        )

    def _effective_min_overlap_ratio(self) -> float:
        if self.min_overlap_ratio is not None:
            return self.min_overlap_ratio
        return min(0.2, max(0.05, self.overlap_ratio * 0.5))

    def _coverage_intervals_for_frames(
        self,
        frames: Sequence[UAVFrame],
    ) -> Tuple[Tuple[CoverageInterval, ...], Tuple[str, ...]]:
        warnings = []
        if all(frame.center_x is not None for frame in frames):
            intervals = tuple(
                frame.coverage_interval(self.footprint_width)
                for frame in sorted(frames, key=lambda frame: frame.center_x or 0.0)
            )
            return intervals, tuple(warnings)

        warnings.append("frame center_x missing; using planned interval order as fallback")
        ordered_frames = sorted(frames, key=lambda frame: frame.uav_id)
        planned = CoveragePlanner(
            river_width=self.river_width,
            footprint_width=self.footprint_width,
            overlap_ratio=self.overlap_ratio,
            redundancy=self.redundancy,
        ).plan().intervals
        intervals = tuple(
            CoverageInterval(frame.uav_id, planned[index].start, planned[index].end)
            for index, frame in enumerate(ordered_frames)
        )
        return intervals, tuple(warnings)
