import tempfile,unittest,sqlite3,json
from pathlib import Path
from build_b043 import build,LOT
from import_tei import key
class Test(unittest.TestCase):
    def test_build(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"demo.sqlite";r=build(p)
            self.assertEqual(r["keys"],1030+len(json.loads(LOT.read_text())))
            self.assertGreater(r["forms"],22323)
            with sqlite3.connect(p) as db:
                for s,lemma in [("civium","civis"),("atheniensium","atheniensis"),("difficillimum","difficilis"),("ducenta","ducenti"),("virginis","virgo"),("fiat","fio"),("solet","soleo")]:
                    self.assertTrue(db.execute("SELECT 1 FROM form f JOIN entry e ON e.id=f.entry_id WHERE f.search_key=? AND e.search_key=?",(key(s),key(lemma))).fetchone(),(s,lemma))
                self.assertEqual(db.execute("SELECT count(*) FROM sense_source").fetchone()[0],0)
if __name__=="__main__":unittest.main()
