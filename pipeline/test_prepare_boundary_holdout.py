import hashlib
from pathlib import Path
import tempfile
import unittest

from prepare_boundary_holdout import draw, prepare


class BoundaryHoldoutTest(unittest.TestCase):
    def setUp(self):
        self.anchors = {a: [i, 1, i] for a, i in zip("abcd", (5, 28, 54, 80))}
        self.pages = [(55, 60)] * 90
        self.record = {"anchors": self.anchors, "direction": "la-it", "objects": 90}

    def test_strata_no_reused_pages_and_deterministic(self):
        windows = draw("archive1", self.record, self.pages, 20261212)
        self.assertEqual(windows, draw("archive1", self.record, self.pages, 20261212))
        for window, bounds in zip(windows, [(5, 30), (30, 55), (55, 81)]):
            i, j = [p["scan"] for p in window["pages"]]
            self.assertEqual(i + 1, j)
            self.assertTrue(bounds[0] <= i < j < bounds[1])
            self.assertTrue(all(abs(p - a[2]) > 2 for p in (i, j) for a in self.anchors.values()))
            self.assertEqual(window["entries"], [])
            self.assertEqual(window["review_state"], "pending")

    def test_empty_third_fails_without_substituting_known_pages(self):
        with self.assertRaisesRegex(ValueError, "no eligible"):
            draw("archive1", self.record, [(10, 10)] * 90, 20261212)

    def test_only_coordinates_are_exported_and_mismatches_fail(self):
        column = "<PAGECOLUMN>" + "<LINE><WORD>hidden OCR</WORD></LINE>" * 55 + "</PAGECOLUMN>"
        xml = ("<ROOT>" + ("<OBJECT>" + column * 2 + "</OBJECT>") * 90 + "</ROOT>").encode()
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / "archive1.xml").write_bytes(xml)
            expected = hashlib.sha256(xml).hexdigest()
            manifest = {"archive1": dict(self.record, sha256=expected)}
            packet = prepare(manifest, directory, 20261212)
            self.assertNotIn("hidden OCR", str(packet))
            self.assertNotIn("anchors", str(packet))
            with self.assertRaisesRegex(ValueError, "scan count"):
                prepare({"archive1": dict(self.record, objects=91, sha256=expected)}, directory, 1)
            with self.assertRaisesRegex(ValueError, "checksum"):
                prepare({"archive1": dict(self.record, sha256="wrong")}, directory, 1)


if __name__ == "__main__":
    unittest.main()
