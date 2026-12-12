import tempfile,unittest,sqlite3
from pathlib import Path
from build_b062 import build
from import_tei import key
class Test(unittest.TestCase):
    def test_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"demo.sqlite";r=build(p)
            self.assertEqual(r["keys"],1155)
            self.assertGreater(r["forms"],23009)
            with sqlite3.connect(p) as db:
                for s,lemma in [("gessit","gero"),("defecerat","deficio"),("patriam","patria"),("tyranni","tyrannus"),("adepti","adipiscor"),("pedestribus","pedester"),("ducem","dux"),("magnitudine","magnitudo"),("neminem","nemo"),("queunt","queo")]:
                    self.assertTrue(db.execute("SELECT 1 FROM form f JOIN entry e ON e.id=f.entry_id WHERE f.search_key=? AND e.search_key=?",(key(s),key(lemma))).fetchone(),(s,lemma))
                self.assertEqual(db.execute("SELECT count(*) FROM sense_source").fetchone()[0],0)
if __name__=="__main__":unittest.main()
