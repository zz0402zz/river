"""多无人机帧元数据解析。"""

import csv
from typing import List, Optional

from .models import UAVFrame


def parse_metadata_csv(path: str) -> List[UAVFrame]:
    """读取多无人机帧元数据 CSV。"""
    frames: List[UAVFrame] = []
    with open(path, "r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        _validate_required_columns(reader.fieldnames)
        for row_number, row in enumerate(reader, start=2):
            frames.append(_parse_row(row, row_number))
    return frames


def _validate_required_columns(fieldnames: Optional[List[str]]) -> None:
    required = {"image_path", "uav_id", "timestamp"}
    present = set(fieldnames or [])
    missing = sorted(required.difference(present))
    if missing:
        raise ValueError(f"metadata CSV missing required columns: {', '.join(missing)}")


def _parse_row(row: dict, row_number: int) -> UAVFrame:
    image_path = (row.get("image_path") or "").strip()
    uav_id = (row.get("uav_id") or "").strip()
    if not image_path:
        raise ValueError(f"row {row_number}: image_path is required")
    if not uav_id:
        raise ValueError(f"row {row_number}: uav_id is required")

    return UAVFrame(
        image_path=image_path,
        uav_id=uav_id,
        timestamp=_required_float(row, "timestamp", row_number),
        center_x=_optional_float(row, "center_x", row_number),
        footprint_width=_optional_float(row, "footprint_width", row_number),
        gps_lat=_optional_float(row, "gps_lat", row_number),
        gps_lon=_optional_float(row, "gps_lon", row_number),
        altitude=_optional_float(row, "altitude", row_number),
        yaw=_optional_float(row, "yaw", row_number),
        pitch=_optional_float(row, "pitch", row_number),
        roll=_optional_float(row, "roll", row_number),
        camera_id=(row.get("camera_id") or "").strip() or None,
    )


def _required_float(row: dict, column: str, row_number: int) -> float:
    value = (row.get(column) or "").strip()
    if not value:
        raise ValueError(f"row {row_number}: {column} is required")
    try:
        return float(value)
    except ValueError as exc:
        raise ValueError(f"row {row_number}: {column} must be numeric") from exc


def _optional_float(row: dict, column: str, row_number: int) -> Optional[float]:
    value = (row.get(column) or "").strip()
    if not value:
        return None
    try:
        return float(value)
    except ValueError as exc:
        raise ValueError(f"row {row_number}: {column} must be numeric") from exc
