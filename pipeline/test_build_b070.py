import os,tempfile,unittest,sqlite3,json
from pathlib import Path
from build_b070 import build,LOTS
from import_tei import key

class Test(unittest.TestCase):
    def check_database(self,p):
        with sqlite3.connect(p) as db:
            scalar=lambda sql:db.execute(sql).fetchone()[0]
            self.assertEqual(scalar("SELECT count(DISTINCT search_key) FROM entry"),3807+sum(len(json.loads(x.read_text())) for x in LOTS))
            self.assertGreater(scalar("SELECT count(*) FROM form"),95219)
            self.assertGreater(scalar("SELECT count(*) FROM sense"),4952)
            self.assertEqual(scalar("SELECT count(*) FROM classical_example"),15)
            for lemma in ["abacus","abdicatio","acanthus","adiunctio"]:
                self.assertTrue(db.execute("SELECT 1 FROM entry WHERE search_key=?",(key(lemma),)).fetchone(),lemma)
            self.assertEqual(scalar("SELECT count(*) FROM source_document"),0)
            self.assertEqual(scalar("PRAGMA integrity_check"),"ok")
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(),[])
    def test_expansion(self):
        existing=os.environ.get("B070_DB")
        if existing:
            self.check_database(Path(existing))
        else:
            with tempfile.TemporaryDirectory() as tmp:
                p=Path(tmp)/"demo.sqlite"
                build(p)
                self.check_database(p)
if __name__=="__main__":unittest.main()
