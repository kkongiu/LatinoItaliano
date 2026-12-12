import tempfile
import unittest
from pathlib import Path

from benchmark_djvu_boundaries import candidates, evaluate


class DjvuBenchmarkTest(unittest.TestCase):
    def setUp(self):
        self.spans = [
            {"anchor": "ius:1", "lemma": "ius", "start": [1, 0, 0], "next_start": [1, 3, 0]},
            {"anchor": "ius:2", "lemma": "ius", "start": [1, 3, 0], "next_start": [2, 0, 1]},
        ]
        self.anchors = {e["anchor"]: e["start"] for e in self.spans} | {"res": [2, 2, 1]}

    def test_exact_cross_page_and_homonyms(self):
        ranked = {(0, 0): ("ius", 5), (0, 3): ("ius", 5), (1, 0): ("iussus", 6),
                  (1, 2): ("res", 6)}
        result = evaluate(ranked, self.spans, self.anchors, 4)
        self.assertTrue(all(r["span_exact"] for r in result["spans"]))
        self.assertTrue(result["homonyms"]["ius"]["exact_spans"])
        self.assertEqual(result["starts_only_holdout"], {"res": True})

    def test_wrong_identity_and_false_split_do_not_count_as_exact(self):
        ranked = {(0, 0): ("ius", 5), (0, 1): ("res", 5), (0, 3): ("iussus", 5),
                  (1, 0): ("iussus", 3)}
        result = evaluate(ranked, self.spans, self.anchors, 4)
        self.assertEqual(result["spans"][0]["false_interior"], 1)
        self.assertTrue(result["spans"][0]["end_detected"])
        self.assertFalse(any(r["span_exact"] for r in result["spans"]))
        self.assertFalse(result["spans"][1]["end_detected"])
        self.assertFalse(result["homonyms"]["ius"]["separate_starts"])

    def test_scorer_reads_djvu_global_lines_without_gold_input(self):
        xml = """<x><OBJECT><PAGECOLUMN><PARAGRAPH>
        <LINE><WORD coords="0,10,12,0">res,</WORD><WORD coords="13,10,30,0">f.</WORD></LINE>
        <LINE><WORD coords="0,20,20,10">exemplum</WORD></LINE>
        </PARAGRAPH></PAGECOLUMN><PAGECOLUMN><PARAGRAPH>
        <LINE><WORD coords="40,10,50,0">ius,</WORD><WORD coords="51,10,70,0">n.</WORD></LINE>
        </PARAGRAPH></PAGECOLUMN></OBJECT></x>"""
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "fixture.xml"
            src.write_text(xml)
            ranks = dict(candidates(src, {0}, {"res", "ius"}))
        self.assertEqual(ranks, {(0, 0): ("res", 7), (0, 2): ("ius", 7)})


if __name__ == "__main__":
    unittest.main()
