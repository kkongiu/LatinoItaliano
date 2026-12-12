import copy,json,tempfile,unittest,sqlite3
from pathlib import Path
from consolidate_editorial import PROPOSALS,build_consolidated
from release_audit import audit
class ConsolidationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/"draft.sqlite"
        self.data=json.loads(PROPOSALS.read_text())
    def test_build(self):
        r=build_consolidated(self.path,self.data)
        self.assertEqual((r["keys"],r["identities"],r["senses"],r["links"],r["sense_grammar_notes"]),(1000,1025,2038,14,18))
        self.assertFalse(audit(self.path)["release_ready"])
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute("SELECT d.draft_id FROM entry_link_proposal p JOIN draft_identity d ON d.entry_id=p.to_entry JOIN entry e ON e.id=p.from_entry WHERE e.lemma='peior'").fetchone()[0],"draft-059")
            self.assertEqual(db.execute("SELECT p.category FROM sense_grammar_proposal p JOIN sense s ON s.id=p.sense_id JOIN entry e ON e.id=s.entry_id WHERE e.lemma='licet' ORDER BY s.sort_order").fetchall(),[("verbo impersonale",),("congiunzione concessiva",)])
    def test_wrong_homonym(self):
        self.data["links"][11]["to"]="draft-060"
        with self.assertRaisesRegex(ValueError,"homonym"):build_consolidated(self.path,self.data)
        self.assertFalse(self.path.exists())
    def test_stale_sense(self):
        self.data["notes"][0]["expected_gloss"]="stale"
        with self.assertRaisesRegex(ValueError,"stale sense"):build_consolidated(self.path,self.data)
        self.assertFalse(self.path.exists())
    def test_cycle(self):
        self.data["links"].append({"from":"draft-089","lemma":"ab","to":"l07-e-005","target":"a","target_pos":"preposizione (ablativo), variante di ab","relation":"variant","source":"prepositions","note":"fixture"})
        with self.assertRaisesRegex(ValueError,"cyclic"):build_consolidated(self.path,self.data)
    def test_no_overwrite(self):
        self.path.write_bytes(b"fixture")
        with self.assertRaises(FileExistsError):build_consolidated(self.path,self.data)
        self.assertEqual(self.path.read_bytes(),b"fixture")
if __name__=="__main__":unittest.main()
