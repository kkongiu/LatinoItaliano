import json,sqlite3,tempfile,unittest
from pathlib import Path
from build_sense_pos_proposals import DATA,build_pos
from release_audit import audit
class TestSensePos(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.p=Path(self.tmp.name)/"draft.sqlite"
        self.data=json.loads(DATA.read_text())
    def test_build(self):
        r=build_pos(self.p,self.data)
        self.assertEqual((r["keys"],r["senses"],r["annotated_identities"],r["annotated_senses"]),(1000,2038,40,len(self.data["proposals"])))
        self.assertGreater(r["multi_category_senses"],0)
        self.assertFalse(audit(self.p)["release_ready"])
        with sqlite3.connect(self.p) as db:
            self.assertEqual(db.execute("SELECT o.category FROM sense_pos_option o JOIN sense s ON s.id=o.sense_id JOIN entry e ON e.id=s.entry_id WHERE e.lemma='licet' ORDER BY s.sort_order").fetchall(),[("VERB",),("SCONJ",)])
            self.assertEqual(db.execute("SELECT count(*) FROM sense_grammar_proposal").fetchone()[0],18)
            self.assertEqual(db.execute("SELECT count(*) FROM entry_link_proposal").fetchone()[0],14)
            self.assertEqual(db.execute("SELECT count(*) FROM sense_pos_option").fetchone()[0],r["category_assignments"])
    def test_stale(self):
        self.data["proposals"][0]["expected_gloss"]="stale"
        with self.assertRaisesRegex(ValueError,"stale"):build_pos(self.p,self.data)
        self.assertFalse(self.p.exists())
    def test_duplicate(self):
        self.data["proposals"].append(self.data["proposals"][0])
        with self.assertRaisesRegex(ValueError,"duplicate"):build_pos(self.p,self.data)
    def test_multiple_options_preserved(self):
        build_pos(self.p,self.data)
        with sqlite3.connect(self.p) as db:
            self.assertEqual(db.execute("SELECT o.category FROM sense_pos_option o JOIN sense s ON s.id=o.sense_id JOIN entry e ON e.id=s.entry_id WHERE e.lemma='ut' AND s.sort_order=1 ORDER BY o.category").fetchall(),[("ADV",),("SCONJ",)])
    def test_invalid_category(self):
        self.data["proposals"][0]["categories"]=["INVALID"]
        with self.assertRaisesRegex(ValueError,"categories"):build_pos(self.p,self.data)
if __name__=="__main__":unittest.main()
