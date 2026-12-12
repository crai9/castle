"""Regression checks for the comparison publisher using small synthetic frames."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from PIL import Image

from src.study import provenance, review


class PairTests(TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.archive, self.current = root / "previous", root / "current"
        self.archive.mkdir()
        self.current.mkdir()
        self.enterContext(patch.object(review, "ARCHIVE", self.archive))
        self.enterContext(patch.object(review, "BUILD", root))
        self.sheet = root / "comparisons" / "above.jpg"
        self.first = self.archive / "above.jpg"
        self.second = self.current / "above.jpg"
        Image.new("RGB", (340, 180), "black").save(self.first)
        Image.new("RGB", (340, 180), "white").save(self.second)
        source = {
            "source_commit": "0" * 40,
            "images_sha256": {"above.jpg": provenance.digest(self.first)},
        }
        (self.archive / "manifest.json").write_text(json.dumps(source))

    def test_pairs_keep_original_frames_and_order(self):
        before = [f.read_bytes() for f in (self.first, self.second)]
        record = review.study_pairs(self.current)
        self.assertEqual(record["source_commit"], "0" * 40)
        self.assertEqual([f.read_bytes() for f in (self.first, self.second)], before)
        with Image.open(self.sheet) as image:
            self.assertEqual(image.width, 340)
            for end in (2, 177):
                # Allow JPEG rounding at the boundary with the coloured caption band.
                self.assertLessEqual(max(image.getpixel((170, image.height // 2 - end))), 3)
                self.assertGreaterEqual(min(image.getpixel((170, image.height - end))), 252)

    def test_modified_first_frame_fails(self):
        self.first.write_bytes(self.second.read_bytes())
        with self.assertRaisesRegex(ValueError, "First study evidence changed"):
            review.study_pairs(self.current)

    def test_mismatched_camera_size_fails(self):
        Image.new("RGB", (339, 180), "white").save(self.second)
        with self.assertRaisesRegex(ValueError, "different frames"):
            review.study_pairs(self.current)

    def test_comparison_crops_match_native_frames(self):
        record = json.loads((review.OUT / "previous/manifest.json").read_text())
        self.assertEqual(set(record["plates"]), set(review.DETAILS))
        for key, boxes in review.DETAILS.items():
            width, height = record["plates"][key]["size_px"]
            for x, y, right, bottom in boxes:
                with self.subTest(plate=key, pixel=(x, y)):
                    self.assertTrue(0 <= x < right <= width and 0 <= y < bottom <= height)
                    self.assertEqual(3 * (right - x), 5 * (bottom - y))
