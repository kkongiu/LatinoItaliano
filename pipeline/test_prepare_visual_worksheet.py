import copy
import unittest

from prepare_visual_worksheet import worksheet, check


class VisualWorksheetTests(unittest.TestCase):
    def setUp(self):
        self.m = {
            "format": 1, "direction": "la-it",
            "sources": {"edition": {"sha256": "0"*64,
                        "windows": [{"case_id": "w", "pages": [{"scan": 1}, {"scan": 2}]}]}}
        }
        self.w = worksheet(self.m)
        self.case = self.w["windows"][0]

    def make_complete(self):
        self.case.update(checked_columns=[[1, 1], [1, 2], [2, 1], [2, 2]],
                         left_edge="continuation", right_edge="continues",
                         state="complete",
                         markers=[dict(scan=1, column=2, visual_line=3, visual_character=1, kind="start"),
                                  dict(scan=2, column=1, visual_line=1, visual_character=2, kind="uncertain")])

    def test_blank_is_valid_but_not_freezable(self):
        self.assertIsNone(check(self.m, self.w)["annotation_fingerprint"])
        with self.assertRaisesRegex(ValueError, "still open"):
            check(self.m, self.w, True)

    def test_fingerprint_changes_but_is_never_review(self):
        self.make_complete()
        before = check(self.m, self.w, True)
        after = copy.deepcopy(self.w)
        after["windows"][0]["markers"][1]["visual_character"] = 3
        self.assertNotEqual(before["annotation_fingerprint"], check(self.m, after, True)["annotation_fingerprint"])
        self.assertFalse(before["independently_reviewed"])
        self.assertFalse(before["scored"])

    def test_wrong_manifest_rejected(self):
        self.m["sources"]["edition"]["sha256"] = "1" * 64
        with self.assertRaisesRegex(ValueError, "different holdout"):
            check(self.m, self.w)

    def test_marker_on_wrong_page_or_unsorted_rejected(self):
        self.make_complete()
        self.case["markers"].reverse()
        with self.assertRaisesRegex(ValueError, "unsorted"):
            check(self.m, self.w)
        self.case["markers"].reverse()
        self.case["markers"][1]["scan"] = 3
        with self.assertRaisesRegex(ValueError, "foreign"):
            check(self.m, self.w)

    def test_missing_columns_or_edges_rejected(self):
        self.make_complete()
        self.case["checked_columns"].pop()
        with self.assertRaisesRegex(ValueError, "not all columns"):
            check(self.m, self.w)
        self.case["checked_columns"].append([2, 2])
        self.case["right_edge"] = "unknown"
        with self.assertRaisesRegex(ValueError, "unexamined edges"):
            check(self.m, self.w)

    def test_arbitrary_text_not_accepted(self):
        self.make_complete()
        self.case["markers"][0]["ocr_text"] = "Text"
        with self.assertRaisesRegex(ValueError, "unknown marker"):
            check(self.m, self.w)
