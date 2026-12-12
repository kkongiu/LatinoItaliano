import tempfile,unittest,sqlite3
from pathlib import Path
from build_b04 import build
class Tests(unittest.TestCase):
    def test_build(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"demo.sqlite";r=build(p)
            self.assertEqual(r["keys"],1012);self.assertEqual(r["new_keys"],12)
            self.assertGreater(r["forms"],19954)
            with sqlite3.connect(p) as db:
                for w,ident in [("generis","biennio-b04-001"),("hostem","draft-101"),("profectus","l07-a-031"),("dicturum","draft-024"),("inquit","l07-c-023")]:
                    self.assertTrue(db.execute("SELECT 1 FROM form f JOIN draft_identity d ON d.entry_id=f.entry_id WHERE f.search_key=? AND d.draft_id=?",(w,ident)).fetchone(),w)
                self.assertEqual(db.execute("SELECT count(*) FROM sense_source").fetchone()[0],0)
if __name__=="__main__":unittest.main()
