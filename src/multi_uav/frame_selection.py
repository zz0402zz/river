"""多无人机同步帧选择。"""

from dataclasses import dataclass
from itertools import product
from typing import Dict, Iterable, List, Optional, Sequence

from .models import SynchronizedFrameSet, UAVFrame


def allowed_time_spread(tide_speed: float, max_spatial_error: float) -> float:
    """由涌潮速度和允许空间误差换算允许时间差。"""
    if tide_speed <= 0:
        raise ValueError("tide_speed must be greater than 0")
    if max_spatial_error < 0:
        raise ValueError("max_spatial_error must be greater than or equal to 0")
    return max_spatial_error / tide_speed


@dataclass(frozen=True)
class FrameSetSelector:
    """从每台无人机的候选帧中选择时间差最小的一组。"""

    max_time_delta: float

    def select_best(
        self,
        frames: Sequence[UAVFrame],
        required_uav_ids: Optional[Iterable[str]] = None,
    ) -> SynchronizedFrameSet:
        if self.max_time_delta < 0:
            raise ValueError("max_time_delta must be greater than or equal to 0")

        grouped = self._group_frames(frames, required_uav_ids)
        if len(grouped) < 2:
            raise ValueError("at least two UAVs are required for synchronized stitching")

        candidates = product(*(grouped[uav_id] for uav_id in sorted(grouped)))
        best = min(candidates, key=self._candidate_score)
        spread = self._time_spread(best)
        synchronized = spread <= self.max_time_delta
        confidence = 1.0 if synchronized else self._late_confidence(spread)

        return SynchronizedFrameSet(
            frames=tuple(best),
            allowed_time_spread=self.max_time_delta,
            time_spread=spread,
            is_synchronized=synchronized,
            confidence=confidence,
        )

    @staticmethod
    def _time_spread(frames: Sequence[UAVFrame]) -> float:
        timestamps = [frame.timestamp for frame in frames]
        return max(timestamps) - min(timestamps)

    def _candidate_score(self, frames: Sequence[UAVFrame]) -> tuple:
        spread = self._time_spread(frames)
        average_time = sum(frame.timestamp for frame in frames) / len(frames)
        return spread, average_time

    def _late_confidence(self, spread: float) -> float:
        if spread <= 0:
            return 1.0
        if self.max_time_delta == 0:
            return 0.0
        return max(0.0, min(1.0, self.max_time_delta / spread))

    @staticmethod
    def _group_frames(
        frames: Sequence[UAVFrame],
        required_uav_ids: Optional[Iterable[str]],
    ) -> Dict[str, List[UAVFrame]]:
        required = set(required_uav_ids) if required_uav_ids is not None else None
        grouped: Dict[str, List[UAVFrame]] = {}
        for frame in frames:
            if required is not None and frame.uav_id not in required:
                continue
            grouped.setdefault(frame.uav_id, []).append(frame)

        if required is not None:
            missing = sorted(required.difference(grouped))
            if missing:
                raise ValueError(f"missing frames for UAVs: {', '.join(missing)}")

        for uav_frames in grouped.values():
            uav_frames.sort(key=lambda frame: frame.timestamp)
        return grouped
