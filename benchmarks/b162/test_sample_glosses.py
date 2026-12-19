import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
from sample_glosses import contamination_signals, local_text, marked_units, rank_key, source_context, choose


class AuditTests(unittest.TestCase):
    def test_exact_locator_does_not_read_child_sense(self):
        xml = '<root><entryFree id="n1"><orth>amo</orth><sense><hi rend="ital">to love</hi><sense><gloss>to like</gloss></sense></sense></entryFree></root>'
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'test.xml'
            p.write_text(xml)
            scope = source_context(p, {"entry/1/sense[1]"})
            self.assertEqual(scope["entry/1/sense[1]"]["scope"], "to love")
            self.assertEqual(scope["entry/1/sense[1]"]["units"], ["to love"])
            with self.assertRaises(ValueError):
                source_context(p, {"entry/1/sense[0]"})
            with self.assertRaises(ValueError):
                choose(p, p, 1)

    def test_source_unit_not_a_citation_or_latin_marker(self):
        node = ET.fromstring('<sense><hi rend="ital">in earnest</hi><hi rend="ital" lang="la">amo</hi><cit><gloss>not a gloss</gloss></cit><sense>nested</sense></sense>')
        self.assertEqual(list(marked_units(node)), ["in earnest"])
        self.assertNotIn("nested", " ".join(local_text(node)))

    def test_loops_and_instructions_require_explicit_markers(self):
        self.assertFalse(contamination_signals("volere, voler bene a"))
        self.assertFalse(contamination_signals("motore " * 7))
        self.assertEqual(contamination_signals("a b " * 8), {"eightfold_token_loop"})
        self.assertEqual(contamination_signals("City name (optional, probably does not need a translation)"), {"translator_instruction"})
        self.assertEqual(contamination_signals("@Title: " + "window " * 8), {"metadata_marker", "eightfold_token_loop"})

    def test_rank_stable_and_independent_of_translation(self):
        self.assertEqual(rank_key({"id": 42, "text": "a"}), rank_key({"id": 42, "text": "b"}))
        self.assertNotEqual(rank_key({"id": 1}), rank_key({"id": 2}))


if __name__ == "__main__":
    unittest.main()
