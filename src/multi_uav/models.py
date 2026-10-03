"""数据模型。"""

from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass(frozen=True)
class CoverageInterval:
    """一台无人机在河流横向上的覆盖区间，单位为米。"""

    uav_id: str
    start: float
    end: float

    @property
    def width(self) -> float:
        return self.end - self.start

    def overlap_width(self, other: "CoverageInterval") -> float:
        return max(0.0, min(self.end, other.end) - max(self.start, other.start))


@dataclass(frozen=True)
class CoveragePlan:
    """无人机数量和横向覆盖规划结果。"""

    required_count: int
    river_width: float
    footprint_width: float
    overlap_ratio: float
    redundancy: float
    intervals: Tuple[CoverageInterval, ...]

    @property
    def target_width(self) -> float:
        return self.river_width * self.redundancy

    @property
    def step_width(self) -> float:
        return self.footprint_width * (1.0 - self.overlap_ratio)


@dataclass(frozen=True)
class UAVFrame:
    """单架无人机采集的一帧图像及其可选横向覆盖信息。"""

    image_path: str
    uav_id: str
    timestamp: float
    center_x: Optional[float] = None
    footprint_width: Optional[float] = None
    gps_lat: Optional[float] = None
    gps_lon: Optional[float] = None
    altitude: Optional[float] = None
    yaw: Optional[float] = None
    pitch: Optional[float] = None
    roll: Optional[float] = None
    camera_id: Optional[str] = None

    def coverage_interval(self, default_footprint_width: float) -> CoverageInterval:
        """根据元数据或默认视场宽度估算横向覆盖区间。"""
        width = self.footprint_width if self.footprint_width is not None else default_footprint_width
        if width <= 0:
            raise ValueError("footprint_width must be greater than 0")
        if self.center_x is None:
            raise ValueError("center_x is required to derive a frame coverage interval")
        half_width = width / 2.0
        return CoverageInterval(self.uav_id, self.center_x - half_width, self.center_x + half_width)


@dataclass(frozen=True)
class SynchronizedFrameSet:
    """同一时间基准下选出的多无人机帧组。"""

    frames: Tuple[UAVFrame, ...]
    allowed_time_spread: float
    time_spread: float
    is_synchronized: bool
    confidence: float


@dataclass(frozen=True)
class OverlapEdge:
    """两个相邻覆盖区间之间的有效重叠边。"""

    left_id: str
    right_id: str
    overlap_width: float
    overlap_ratio: float


@dataclass(frozen=True)
class OverlapGraph:
    """多无人机覆盖关系图。"""

    nodes: Tuple[str, ...]
    edges: Tuple[OverlapEdge, ...]
    is_connected: bool


@dataclass(frozen=True)
class MultiUAVPlan:
    """多无人机涌潮同步拼接的规划结果。"""

    coverage_plan: CoveragePlan
    frame_set: SynchronizedFrameSet
    overlap_graph: OverlapGraph
    confidence: float
    warnings: Tuple[str, ...]
