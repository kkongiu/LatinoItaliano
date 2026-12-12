import tempfile,unittest,sqlite3,json
from pathlib import Path
from build_b065 import build,LOTS
from import_tei import key
class Test(unittest.TestCase):
    def test_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"demo.sqlite";r=build(p)
            self.assertEqual(r["keys"],1155+sum(len(json.loads(x.read_text())) for x in LOTS if x.exists()))
            self.assertGreater(r["forms"],23638)
            with sqlite3.connect(p) as db:
                for s,lemma in [("coepit","coepi"),("petivit","peto"),("maioribus","maior"),("maius","maior"),("locum","locus"),("filii","filius"),("arguit","arguo"),("celeritate","celeritas"),("cantare","canto"),("repertus","reperio"),("thebanis","thebanus")]:
                    self.assertTrue(db.execute("SELECT 1 FROM form f JOIN entry e ON e.id=f.entry_id WHERE f.search_key=? AND e.search_key=?",(key(s),key(lemma))).fetchone(),(s,lemma))
                self.assertEqual(db.execute("SELECT count(*) FROM sense_source").fetchone()[0],0)
if __name__=="__main__":unittest.main()
