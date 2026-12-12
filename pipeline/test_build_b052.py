import tempfile,unittest,sqlite3
from pathlib import Path
from build_b052 import build
from audit_b051 import candidate
from import_tei import key
class Test(unittest.TestCase):
    def test_candidate(self):
        self.assertEqual(candidate(["rosa,","ae,","f.","fiore"],{"rosa"}),("rosa",5))
        self.assertIsNone(candidate(["in","hoc","libro"],{"in"}))
    def test_build(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"demo.sqlite";r=build(p)
            self.assertEqual(r["keys"],1130);self.assertEqual(r["didactic_notes"],12)
            self.assertGreater(r["forms"],22773)
            with sqlite3.connect(p) as db:
                for s,i in [("praefuit","l07-d-029"),("praeesset","l07-d-029"),("defuisset","l07-d-028"),("interfuerunt","l07-d-031")]:
                    self.assertTrue(db.execute("SELECT 1 FROM form f JOIN draft_identity d ON d.entry_id=f.entry_id WHERE f.search_key=? AND d.draft_id=?",(key(s),i)).fetchone(),s)
                self.assertEqual(db.execute("SELECT count(*) FROM biennio_didactic_note WHERE status='pending_independent_review'").fetchone()[0],12)
                self.assertEqual(db.execute("SELECT count(*) FROM sense_source").fetchone()[0],0)
if __name__=="__main__":unittest.main()
