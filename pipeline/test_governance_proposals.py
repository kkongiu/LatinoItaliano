import json,sqlite3,tempfile,unittest
from pathlib import Path
from build_governance_proposals import DATA,build_governance
from release_audit import audit
class TestGovernance(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.p=Path(self.tmp.name)/"draft.sqlite";self.data=json.loads(DATA.read_text())
    def test_build(self):
        r=build_governance(self.p,self.data)
        self.assertEqual((r["keys"],r["senses"],r["frames"]),(1000,2038,len(self.data["proposals"])))
        self.assertFalse(audit(self.p)["release_ready"])
        with sqlite3.connect(self.p) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM sense_pos_proposal").fetchone()[0],81)
            self.assertEqual(db.execute("SELECT count(*) FROM sense_grammar_proposal").fetchone()[0],18)
            self.assertEqual(db.execute("SELECT count(*) FROM entry_link_proposal").fetchone()[0],14)
            self.assertEqual(db.execute("SELECT g.frame FROM sense_governance_proposal g JOIN sense s ON s.id=g.sense_id JOIN draft_identity d ON d.entry_id=s.entry_id WHERE d.draft_id='l07-d-004' ORDER BY s.sort_order").fetchall(),[("acc",),("dat",)])
            self.assertEqual(db.execute("SELECT g.frame FROM sense_governance_proposal g JOIN sense s ON s.id=g.sense_id JOIN draft_identity d ON d.entry_id=s.entry_id WHERE d.draft_id='l07-g-015' ORDER BY g.frame").fetchall(),[("acc",),("gen",)])
    def test_stale(self):
        self.data["proposals"][0]["expected_gloss"]="stale"
        with self.assertRaisesRegex(ValueError,"stale"):build_governance(self.p,self.data)
        self.assertFalse(self.p.exists())
    def test_duplicate(self):
        self.data["proposals"].append(self.data["proposals"][0])
        with self.assertRaisesRegex(ValueError,"duplicate"):build_governance(self.p,self.data)
    def test_unknown_frame(self):
        self.data["proposals"][0]["frame"]="invalid"
        with self.assertRaisesRegex(ValueError,"invalid frame"):build_governance(self.p,self.data)
if __name__=="__main__":unittest.main()
