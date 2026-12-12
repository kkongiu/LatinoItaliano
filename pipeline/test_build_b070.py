import tempfile,unittest,sqlite3,json
from pathlib import Path
from build_b070 import build,LOTS
from import_tei import key
class Test(unittest.TestCase):
    def test_expansion(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"demo.sqlite"
            r=build(p)
            self.assertEqual(r["keys"],3807+sum(len(json.loads(x.read_text())) for x in LOTS))
            self.assertGreater(r["forms"],95219)
            self.assertGreater(r["senses"],4952)
            self.assertEqual(r["classical_associations"],15)
            with sqlite3.connect(p) as db:
                for lemma in ["abacus","abdicatio","acanthus","adiunctio"]:
                    self.assertTrue(db.execute("SELECT 1 FROM entry WHERE search_key=?",(key(lemma),)).fetchone(),lemma)
                self.assertEqual(db.execute("SELECT count(*) FROM source_document").fetchone()[0],0)
if __name__=="__main__":unittest.main()
