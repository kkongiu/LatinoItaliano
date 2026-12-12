import copy
import hashlib
from pathlib import Path
import tempfile
import unittest

from audit_entry_spans import audit


class EntrySpanTest(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.directory = Path(d.name)
        self.xml = self.directory / "fixture.xml"
        pages = ((7, ("1 jus", "2 jiis", "ut cong occult_token")),
                 (9, ("finish", "next")))
        for_source = "<ROOT>" + "".join(
            f'<OBJECT><PARAM name="PAGE" value="copy_{leaf:05d}.djvu"/>'
            + "".join("<LINE>" + "".join(f"<WORD>{word}</WORD>" for word in txt.split())
                      + "</LINE>" for txt in texts)
            + "</OBJECT>" for leaf, texts in pages
        ) + "</ROOT>"
        self.xml.write_text(for_source, encoding="utf-8")
        self.sources = {"fixture": {"sha256": hashlib.sha256(self.xml.read_bytes()).hexdigest(),
                                    "objects": 2, "direction": "la-it", "anchors": {"ius:1": [7, 0, 0],
                                                              "ius:2": [7, 1, 0]}}}
        shared = {"source": "fixture", "direction": "la-it", "lemma": "ius"}
        self.entries = [
            dict(shared, homonym=1, anchor="ius:1", start=[7, 0, 0], next_start=[7, 1, 0],
                 evidence=[]),
            dict(shared, homonym=2, anchor="ius:2", start=[7, 1, 0], next_start=[9, 1, 1],
                 evidence=[dict(kind="reggenza", code="ut_subjunctive", at=[7, 2, 0],
                                tokens=["ut", "cong"])]),
        ]

    def run_audit(self):
        return audit(self.entries, self.sources, self.directory)

    def test_keeps_homonyms_and_crosses_pages_without_exporting_ocr(self):
        a, b = self.run_audit()
        self.assertNotEqual(a["identity"], b["identity"])
        self.assertTrue(a["headword_in_first_three_tokens"])
        self.assertFalse(b["headword_in_first_three_tokens"])
        self.assertTrue(b["evidence"][0]["ocr_marker_match"])
        self.assertEqual(b["status"], "candidate_only")
        self.assertNotIn("occult_token", repr(b))

    def test_invalid_point_and_changed_snapshot(self):
        self.entries[1]["next_start"] = [900, 1, 1]
        with self.assertRaisesRegex(ValueError, "invalid scanned line"):
            self.run_audit()
        self.xml.write_text("<ROOT/>")
        with self.assertRaisesRegex(ValueError, "unexpected checksum"):
            self.run_audit()

    def test_overlap_exclusive_boundary_and_duplicates(self):
        self.entries[0]["next_start"] = [7, 2, 0]
        with self.assertRaisesRegex(ValueError, "overlapping"):
            self.run_audit()
        self.entries[0]["next_start"] = [7, 1, 0]
        self.entries[1]["evidence"][0]["at"] = [9, 1, 1]
        with self.assertRaisesRegex(ValueError, "out-of-span"):
            self.run_audit()
        self.entries[1]["evidence"][0]["at"] = [7, 2, 0]
        self.entries.append(copy.deepcopy(self.entries[0]))
        with self.assertRaisesRegex(ValueError, "duplicate identity"):
            self.run_audit()

    def test_anchor_must_agree_with_editorial_identity(self):
        self.entries[0]["homonym"] = 3
        with self.assertRaisesRegex(ValueError, "anchor does not identify"):
            self.run_audit()


if __name__ == "__main__":
    unittest.main()
