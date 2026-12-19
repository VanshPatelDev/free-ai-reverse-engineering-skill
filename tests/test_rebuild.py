"""Offline tests for image, evidence and responsive comparison."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/rebuild-product/scripts"))
from compare import layout, load_run, pixels
from probe import origin, validate
from sweep import scan


class ComparisonTests(unittest.TestCase):
    def test_channel_threshold(self):
        initial = Image.new("RGB", (10, 10))
        changed = initial.copy()
        changed.putpixel((3, 4), (8, 0, 0))
        changed.putpixel((5, 2), (0, 9, 0))
        result, frames = pixels(initial, changed, 8)
        self.assertEqual(result["pixels"], 1)
        self.assertEqual(result["changed"], 1.0)
        self.assertEqual(frames[2].getpixel((5, 2)), (223, 37, 87))

    def test_no_resizing_away_a_missing_row(self):
        initial = Image.new("RGB", (16, 11))
        changed = Image.new("RGB", (16, 10))
        self.assertEqual(pixels(initial, changed, 8)[0]["pixels"], 16)

    def test_missing_control_is_reported(self):
        self.assertEqual(layout({"pay": {}}, {}), [["pay", None, "missing in build"]])

    def test_subpixel_movement(self):
        a = {"box": [0, 0, 50, 20], "style": {}}
        b = {"box": [0.25, 0, 50, 20], "style": {}}
        self.assertEqual(layout({"tab": a}, {"tab": b})[0][1], 0.25)

    def test_breakpoint_pair(self):
        self.assertEqual(scan(lambda w: w > 760, 320, 1440, 80), [[760, False, 761, True]])

    def test_missing_evidence(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name)
            manifest = {"format": 1, "plan": {"views": [[390, 844]], "steps": [{"name":"A"}]}, "cases": []}
            (path / "run.json").write_text(json.dumps(manifest))
            with self.assertRaises(ValueError):
                load_run(path)

    def test_reject_duplicate_views(self):
        with self.assertRaises(ValueError):
            validate({"views": [[390, 844]] * 2, "steps": [{"name": "Open"}]})

    def test_reject_embedded_credentials(self):
        with self.assertRaises(ValueError):
            origin("https://sample@example.invalid/")

    def test_reject_unknown_actions_in_step_fields(self):
        with self.assertRaises(ValueError):
            validate({"views": [[800, 600]], "steps": [{"name": "Open", "click": "x"}]})


if __name__ == "__main__":
    unittest.main()
