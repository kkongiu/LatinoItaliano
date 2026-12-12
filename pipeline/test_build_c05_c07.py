import json,sqlite3,tempfile,unittest
from pathlib import Path
from build_c05_c07 import DATA,build_enrichment
from release_audit import audit
class TestEnrichment(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.p=Path(self.tmp.name)/"draft.sqlite";self.data=json.loads(DATA.read_text())
    def test_build(self):
        r=build_enrichment(self.p,self.data)
        self.assertEqual((r["keys"],r["senses"],r["governance_frames"],r["locutions"],r["examples"],r["assessments"]),(1000,2038,80,40,13,12))
        self.assertEqual(r["classical_authors"],4)
        self.assertFalse(audit(self.p)["release_ready"])
        with sqlite3.connect(self.p) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM sense_pos_proposal").fetchone()[0],81)
            self.assertEqual(db.execute("SELECT count(*) FROM sense_source").fetchone()[0],0)
    def test_stale(self):
        self.data["locutions"][0]["expected_gloss"]="stale"
        with self.assertRaisesRegex(ValueError,"stale sense"):build_enrichment(self.p,self.data)
        self.assertFalse(self.p.exists())
    def test_duplicate(self):
        self.data["locutions"].append(self.data["locutions"][0])
        with self.assertRaisesRegex(ValueError,"duplicate"):build_enrichment(self.p,self.data)
    def test_surface(self):
        self.data["examples"][0]["surface"]="absent"
        with self.assertRaisesRegex(ValueError,"surface absent"):build_enrichment(self.p,self.data)
    def test_semantic_promotion_rejected(self):
        self.data["assessments"][0]["status"]="reviewed"
        with self.assertRaisesRegex(ValueError,"stale sense"):build_enrichment(self.p,self.data)
if __name__=="__main__":unittest.main()
