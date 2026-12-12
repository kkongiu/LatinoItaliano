import sqlite3
import tempfile
import unittest
from pathlib import Path

from audit_draft_identities import audit, audit_database


class IdentityTriage(unittest.TestCase):
    def test_links_do_not_merge_homonyms_or_promote_unique_targets(self):
        rows = [
            ("i1", "ab", "ab", "preposizione", "ab"),
            ("i2", "a", "a", "preposizione, variante di ab", "variante di ab"),
            ("i3", "fines", "fines", "forma di consultazione", "fines, finium (rinvio a finis)"),
            ("i4", "finis", "finis", "sostantivo", "finis, finis"),
            ("i5", "finis", "finis", "verbo", "finis, finire"),
            ("i6", "e", "e", "preposizione", "variante di ex"),
            ("i7", "plus", "plus", "avverbio / sostantivo comparativo", "comparativo"),
        ]
        report = audit(rows)
        self.assertEqual(report["keys"], 6)
        self.assertEqual(report["draft_identities"], 7)
        self.assertEqual(report["counts"]["explicit_unique_candidate"], 1)
        self.assertEqual(report["flags"]["i3"]["explicit_links"][0]["candidate_ids"], ["i4", "i5"])
        self.assertEqual(report["flags"]["i3"]["explicit_links"][0]["state"], "ambiguous")
        self.assertEqual(report["flags"]["i6"]["explicit_links"][0]["state"], "missing")
        self.assertTrue(report["flags"]["i7"]["marked_form_without_target"])
        self.assertEqual(report["status"], "triage_only_no_validation")

    def test_cycles_and_normalized_paradigm_heads(self):
        rows = [("a", "iam", "iam", "avverbio", "jam, rinvio a inde"),
                ("b", "inde", "inde", "avverbio", "ibidem, rinvio a iam"),
                ("c", "uox", "uox", "sostantivo", "vox, vocis"),
                ("d", "sui", "sui", "pronome", "sui, rinvio a sui.")]
        flags = audit(rows)["flags"]
        self.assertNotIn("paradigm_head_mismatch", flags["a"])
        self.assertNotIn("c", flags)
        self.assertEqual(flags["b"]["paradigm_head_mismatch"], "ibidem")
        self.assertTrue(flags["a"]["reference_cycle"])
        self.assertTrue(flags["b"]["reference_cycle"])
        self.assertEqual(flags["d"]["explicit_links"][0]["state"], "self")

    def test_read_only_snapshot_and_refuses_nondraft(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "fixture.sqlite"
            with sqlite3.connect(p) as db:
                db.executescript("""
                    CREATE TABLE entry(id, lemma, search_key, pos, paradigm, review_status);
                    CREATE TABLE draft_identity(entry_id, draft_id);
                    INSERT INTO entry VALUES(1,'ab','ab','preposizione','ab','draft');
                    INSERT INTO draft_identity VALUES(1,'a');
                """)
            old = p.read_bytes()
            self.assertEqual(audit_database(p)["flags"], {})
            self.assertEqual(p.read_bytes(), old)
            with sqlite3.connect(p) as db:
                db.execute("UPDATE entry SET review_status='reviewed'")
            with self.assertRaisesRegex(ValueError, "editorial draft"):
                audit_database(p)


if __name__ == "__main__":
    unittest.main()
