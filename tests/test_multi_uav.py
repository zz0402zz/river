import unittest
import os
import tempfile

from src.multi_uav.coverage import CoveragePlanner, required_uav_count
from src.multi_uav.frame_selection import FrameSetSelector, allowed_time_spread
from src.multi_uav.metadata import parse_metadata_csv
from src.multi_uav.models import CoverageInterval, UAVFrame
from src.multi_uav.overlap_graph import OverlapGraphBuilder
from src.multi_uav.seam_blender import build_seam_energy, find_vertical_seam
from src.multi_uav.stitcher import MultiUAVTidalStitcher


class CoveragePlannerTests(unittest.TestCase):
    def test_required_uav_count_uses_at_least_two_drones(self):
        self.assertEqual(required_uav_count(300, 600, 0.3), 2)

    def test_required_uav_count_expands_for_wide_river(self):
        self.assertEqual(required_uav_count(1200, 520, 0.3), 3)

    def test_coverage_plan_intervals_overlap_and_cover_redundant_width(self):
        plan = CoveragePlanner(
            river_width=1200,
            footprint_width=520,
            overlap_ratio=0.3,
            redundancy=1.05,
        ).plan()

        self.assertEqual(plan.required_count, 4)
        self.assertLessEqual(plan.intervals[0].start, 0.0)
        self.assertGreaterEqual(plan.intervals[-1].end, 1260.0)
        self.assertGreater(plan.intervals[0].overlap_width(plan.intervals[1]), 0.0)


class FrameSelectionTests(unittest.TestCase):
    def test_allowed_time_spread_uses_spatial_error_over_tide_speed(self):
        self.assertAlmostEqual(allowed_time_spread(tide_speed=5.0, max_spatial_error=1.5), 0.3)

    def test_selector_returns_synchronized_best_frame_set(self):
        frames = [
            UAVFrame("left_a.jpg", "left", 10.00),
            UAVFrame("left_b.jpg", "left", 11.00),
            UAVFrame("mid.jpg", "middle", 10.12),
            UAVFrame("right.jpg", "right", 10.18),
        ]

        selected = FrameSetSelector(max_time_delta=0.25).select_best(frames)

        self.assertTrue(selected.is_synchronized)
        self.assertEqual([frame.image_path for frame in selected.frames], ["left_a.jpg", "mid.jpg", "right.jpg"])
        self.assertAlmostEqual(selected.time_spread, 0.18)

    def test_selector_returns_low_confidence_when_time_limit_is_exceeded(self):
        frames = [
            UAVFrame("left.jpg", "left", 10.0),
            UAVFrame("right.jpg", "right", 11.0),
        ]

        selected = FrameSetSelector(max_time_delta=0.25).select_best(frames)

        self.assertFalse(selected.is_synchronized)
        self.assertLess(selected.confidence, 1.0)


class OverlapAndSeamTests(unittest.TestCase):
    def test_overlap_graph_detects_connected_intervals(self):
        intervals = [
            CoverageInterval("left", 0, 520),
            CoverageInterval("middle", 360, 880),
            CoverageInterval("right", 720, 1240),
        ]

        graph = OverlapGraphBuilder(min_overlap_ratio=0.2).build(intervals)

        self.assertTrue(graph.is_connected)
        self.assertEqual(len(graph.edges), 2)

    def test_seam_energy_penalizes_tide_front_and_seam_avoids_it(self):
        difference = [
            [1, 1, 1, 1, 1],
            [1, 1, 1, 1, 1],
            [1, 1, 1, 1, 1],
        ]
        tide_front = [
            [False, False, True, False, False],
            [False, False, True, False, False],
            [False, False, True, False, False],
        ]

        energy = build_seam_energy(difference, tide_front_mask=tide_front, tide_penalty=20)
        seam = find_vertical_seam(energy)

        self.assertNotIn((0, 2), seam)
        self.assertNotIn((1, 2), seam)
        self.assertNotIn((2, 2), seam)


class MultiUAVStitcherTests(unittest.TestCase):
    def test_parse_metadata_csv_reads_required_fields(self):
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as tmp:
            tmp.write("image_path,uav_id,timestamp,center_x,footprint_width\n")
            tmp.write("left.jpg,left,10.0,260,520\n")
            path = tmp.name
        try:
            frames = parse_metadata_csv(path)
        finally:
            os.unlink(path)

        self.assertEqual(len(frames), 1)
        self.assertEqual(frames[0].uav_id, "left")
        self.assertEqual(frames[0].center_x, 260.0)

    def test_multi_uav_stitcher_builds_connected_plan(self):
        frames = [
            UAVFrame("left.jpg", "left", 10.00, center_x=260, footprint_width=520),
            UAVFrame("middle.jpg", "middle", 10.10, center_x=620, footprint_width=520),
            UAVFrame("right.jpg", "right", 10.15, center_x=980, footprint_width=520),
        ]

        plan = MultiUAVTidalStitcher(
            river_width=1200,
            footprint_width=520,
            overlap_ratio=0.3,
            tide_speed=5.0,
            max_spatial_error=1.0,
        ).plan(frames)

        self.assertTrue(plan.frame_set.is_synchronized)
        self.assertTrue(plan.overlap_graph.is_connected)
        self.assertGreater(plan.confidence, 0.0)


if __name__ == "__main__":
    unittest.main()
