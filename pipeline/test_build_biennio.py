import tempfile,unittest,sqlite3
from pathlib import Path
from build_biennio import build
class Tests(unittest.TestCase):
    def test_build(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"b.sqlite";r=build(p)
            self.assertEqual((r["keys"],r["senses"]),(1000,2038))
            self.assertGreater(r["forms"],4830)
            self.assertTrue(all(x["pass"] for x in r["feature_probes"]),r["feature_probes"])
            with sqlite3.connect(p) as db:
                self.assertEqual(db.execute("SELECT count(*) FROM sense_source").fetchone()[0],0)
                self.assertEqual(db.execute("SELECT count(*) FROM form WHERE search_key='esse' AND analysis_code='V;INF;PRES;ACT'").fetchone()[0],1)
if __name__=="__main__":unittest.main()
