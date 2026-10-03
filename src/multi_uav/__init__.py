"""多无人机涌潮同步拼接支持模块。"""

from .coverage import CoveragePlanner, required_uav_count
from .frame_selection import FrameSetSelector, allowed_time_spread
from .metadata import parse_metadata_csv
from .models import (
    CoverageInterval,
    CoveragePlan,
    MultiUAVPlan,
    OverlapEdge,
    OverlapGraph,
    SynchronizedFrameSet,
    UAVFrame,
)
from .overlap_graph import OverlapGraphBuilder
from .seam_blender import build_seam_energy, find_vertical_seam
from .stitcher import MultiUAVTidalStitcher

__all__ = [
    "CoverageInterval",
    "CoveragePlan",
    "CoveragePlanner",
    "FrameSetSelector",
    "MultiUAVPlan",
    "MultiUAVTidalStitcher",
    "OverlapEdge",
    "OverlapGraph",
    "OverlapGraphBuilder",
    "SynchronizedFrameSet",
    "UAVFrame",
    "allowed_time_spread",
    "build_seam_energy",
    "find_vertical_seam",
    "parse_metadata_csv",
    "required_uav_count",
]
