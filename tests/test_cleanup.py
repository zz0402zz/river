"""Regression tests for shared I/O, entry points and horizontal-crop diagnostics."""

import contextlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from src import __version__
from src.image_io import load_images, save_image


ROOT = Path(__file__).resolve().parents[1]
IMAGE_DEPS = all(importlib.util.find_spec(name) is not None
                 for name in ("cv2", "numpy", "skimage"))


def run_cli(*args):
    return subprocess.run(
        [sys.executable, "-B", *map(str, args)], cwd=ROOT,
        capture_output=True, text=True, timeout=60,
    )


class ImageIOTests(unittest.TestCase):
    def setUp(self):
        self.image = SimpleNamespace(shape=(10, 20, 3), size=600)
        self.cv2 = SimpleNamespace(imread=Mock(), imwrite=Mock(return_value=True),
                                   error=type("OpenCVError", (Exception,), {}))
        self.enterContext(patch.dict(sys.modules, {"cv2": self.cv2}))
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.directory = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def test_loading_keeps_input_order_and_skips_bad_images(self):
        second = SimpleNamespace(shape=(30, 40, 3))
        self.cv2.imread.side_effect = [self.image, None, second]
        self.assertEqual(load_images([Path("a.png"), "bad.png", "b.png"]),
                         [self.image, second])
        self.assertEqual([call.args[0] for call in self.cv2.imread.call_args_list],
                         ["a.png", "bad.png", "b.png"])

    def test_strict_loading_rejects_missing_images(self):
        self.cv2.imread.return_value = None
        with self.assertRaisesRegex(OSError, "bad.png"):
            load_images(["bad.png"], strict=True)

    def test_decoder_exception_follows_loading_policy(self):
        self.cv2.imread.side_effect = self.cv2.error("decoder failed")
        self.assertEqual(load_images(["bad.png"]), [])
        with self.assertRaises(OSError):
            load_images(["bad.png"], strict=True)

    def test_save_creates_parent_and_returns_timestamped_path(self):
        with patch("src.image_io.datetime") as clock:
            clock.now.return_value.strftime.return_value = "20261001_120000_123456"
            path = save_image(self.image, self.directory / "nested" / "result.png")
        self.assertTrue(path.parent.is_dir())
        self.assertEqual(path.name, "result_20261001_120000_123456.png")
        self.cv2.imwrite.assert_called_once_with(str(path), self.image)

    def test_fixed_output_name_is_preserved(self):
        path = self.directory / "result.png"
        self.assertEqual(save_image(self.image, path, timestamp=False), path)

    def test_false_write_result_raises(self):
        self.cv2.imwrite.return_value = False
        with self.assertRaises(OSError):
            save_image(self.image, self.directory / "result.png")

    def test_encoder_exception_is_reported_as_io_failure(self):
        self.cv2.imwrite.side_effect = self.cv2.error("encoder failed")
        with self.assertRaises(OSError):
            save_image(self.image, self.directory / "result.png")

    def test_empty_image_and_missing_suffix_are_rejected(self):
        for image in (None, SimpleNamespace(size=0)):
            with self.subTest(image=image), self.assertRaises(ValueError):
                save_image(image, self.directory / "result.png")
        with self.assertRaises(ValueError):
            save_image(self.image, self.directory / "result")
        self.cv2.imwrite.assert_not_called()


class LightweightEntryTests(unittest.TestCase):
    def test_main_help_and_import_do_not_require_image_dependencies(self):
        result = run_cli("main.py", "--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        result = run_cli("-c", "import sys; sys.modules['cv2'] = None; "
                         "sys.modules['torch'] = None; import main; "
                         "from src.image_io import load_images; "
                         "assert main.load_images is load_images")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_cli_version_comes_from_package(self):
        result = run_cli("main.py")
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"v{__version__}", result.stdout)
        self.assertIn(f"{__version__}", (ROOT / "README.md").read_text())

    def test_plan_only_accepts_metadata_without_loading_images(self):
        with tempfile.TemporaryDirectory() as folder:
            metadata = Path(folder) / "frames.csv"
            metadata.write_text("image_path,uav_id,timestamp,center_x,footprint_width\n"
                                "left.png,left,10,260,520\n"
                                "right.png,right,10.1,620,520\n")
            result = run_cli("main.py", "--preset", "multi-uav", "--metadata", metadata,
                             "--river-width", "800", "--footprint-width", "520", "--plan-only")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("left.png", result.stdout)

    def test_removed_modules_have_no_remaining_imports(self):
        import ast

        paths = list((ROOT / "src").rglob("*.py")) + list(ROOT.glob("*.py"))
        for path in paths:
            for node in ast.walk(ast.parse(path.read_text(), filename=str(path))):
                modules = []
                if isinstance(node, ast.Import):
                    modules = [item.name for item in node.names]
                elif isinstance(node, ast.ImportFrom):
                    modules = [node.module or ""]
                for module in modules:
                    self.assertFalse(module == "core" or module.startswith("core.")
                                     or module == "src.utils", f"{path}: {module}")


@unittest.skipUnless(IMAGE_DEPS, "requires numpy, opencv-python and scikit-image")
class ImageIntegrationTests(unittest.TestCase):
    def setUp(self):
        import cv2
        import numpy as np

        self.cv2, self.np = cv2, np
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        rng = np.random.default_rng(42)
        self.original = rng.integers(0, 256, (320, 720, 3), dtype=np.uint8)
        self.paths = [self.directory / name for name in ("original.png", "left.png", "right.png")]
        for path, image in zip(self.paths, (self.original, self.original[:, :480], self.original[:, 240:])):
            save_image(image, path, timestamp=False)

    def test_real_png_round_trip_and_missing_input(self):
        images = load_images(self.paths, strict=True)
        self.np.testing.assert_array_equal(images[0], self.original)
        with self.assertRaises(OSError):
            load_images([self.directory / "missing.png"], strict=True)

    def test_crop_search_includes_left_half_and_right_boundary(self):
        from diagnose import locate_horizontal_crop

        for x, width, step in ((30, 100, 10), (623, 97, 10), (17, 100, 1)):
            with self.subTest(x=x):
                actual, score = locate_horizontal_crop(self.original[:, x:x + width], self.original, step)
                self.assertEqual(actual, x)
                self.assertEqual(score, 0.0)

    def test_invalid_crop_width_and_step_are_rejected(self):
        from diagnose import locate_horizontal_crop

        with self.assertRaises(ValueError):
            locate_horizontal_crop(self.original, self.original[:, :100])
        with self.assertRaises(ValueError):
            locate_horizontal_crop(self.original, self.original, step=0)

    def test_coverage_distinguishes_gaps_containment_and_duplicate_coverage(self):
        from diagnose import summarize_coverage

        info = summarize_coverage([{"best_x": x, "width": w}
                                   for x, w in ((0, 100), (20, 20), (80, 40), (150, 50))])
        self.assertEqual(info, {"total_width": 210, "covered_width": 170,
                                "duplicate_width": 40, "span_width": 200, "gap_width": 30})

    def test_two_image_wrapper_uses_multi_image_implementation(self):
        import diagnose

        with patch.object(diagnose, "analyze_multiple_images", return_value={}) as analyze:
            self.assertEqual(diagnose.analyze_images("a", "b", "original"), {})
            analyze.assert_called_once_with(["a", "b"], "original")

    def test_diagnostic_cli_two_and_three_crops(self):
        extra = self.directory / "extra.png"
        save_image(self.original[:, 120:360], extra, timestamp=False)
        for cuts in (self.paths[1:], [*self.paths[1:], extra]):
            result = run_cli("diagnose.py", *cuts, self.paths[0], "--step", "10")
            self.assertEqual(result.returncode, 0, result.stderr)
        invalid = run_cli("diagnose.py", *self.paths[1:], self.paths[0], "--step", "0")
        self.assertNotEqual(invalid.returncode, 0)

    def test_akaze_import_and_execution_do_not_import_torch(self):
        result = run_cli("-c", "import sys; sys.modules['torch'] = None; "
                         "from src.stitcher import create_stitcher; create_stitcher('fast')")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_main_akaze_stitches_and_writes_result(self):
        result = run_cli("main.py", *self.paths[1:], "--preset", "fast", "--no-enhance",
                         "--blend", "none", "-o", self.directory / "stitched.png")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        outputs = list(self.directory.glob("stitched_*.png"))
        self.assertEqual(len(outputs), 1)
        image = load_images(outputs, strict=True)[0]
        self.assertEqual(image.shape, self.original.shape)
        self.np.testing.assert_array_equal(image, self.original)

    def test_validation_writes_metrics_and_comparison(self):
        metrics = self.directory / "metrics.json"
        result = run_cli("validate.py", self.paths[0], "--stitched", self.paths[0],
                         "--comparison", self.directory / "compare.png", "--save-metrics", metrics)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(metrics.read_text())["ssim"], 1.0)
        self.assertEqual(len(list(self.directory.glob("compare_*.png"))), 1)

    def test_validation_stitching_branch_saves_both_images(self):
        result = run_cli("validate.py", *self.paths, "--preset", "fast", "--no-enhance",
                         "--output", self.directory / "validated.png",
                         "--comparison", self.directory / "compare.png")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(len(list(self.directory.glob("validated_*.png"))), 1)
        self.assertEqual(len(list(self.directory.glob("compare_*.png"))), 1)

    def test_main_write_failure_returns_nonzero(self):
        result = run_cli("main.py", *self.paths[1:], "--preset", "fast", "--no-enhance",
                         "--output", self.directory / "result.invalid_extension")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("Cannot write image", result.stderr)
        self.assertNotIn("Saved:", result.stdout)

    def test_multi_uav_does_not_silently_drop_a_selected_frame(self):
        result = run_cli("main.py", *self.paths[1:], self.directory / "missing.png",
                         "--preset", "multi-uav", "--river-width", "1200",
                         "--footprint-width", "520", "--output", self.directory / "multi.png")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("Cannot read image", result.stderr)
        self.assertEqual(list(self.directory.glob("multi_*.png")), [])

    def test_optimization_fast_akaze_runs_one_combination(self):
        output = self.directory / "optimization"
        result = run_cli("optimize.py", *self.paths, "--mode", "fast", "--matcher", "akaze",
                         "--output-dir", output)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        report = json.loads((output / "optimization_report.json").read_text())
        self.assertEqual(report["total_combinations"], 1)
        self.assertEqual(report["successful_runs"], 1)
        self.assertEqual(len(list(output.glob("result_*.jpg"))), 1)

    def test_all_image_cli_help_entries(self):
        for entry in ("validate.py", "optimize.py", "diagnose.py", "slice_random.py"):
            with self.subTest(entry=entry):
                result = run_cli(entry, "--help")
                self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
