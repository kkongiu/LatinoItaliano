import tempfile,unittest,sqlite3
from pathlib import Path
from build_b041_b042 import build,splits
from import_tei import key
class Test(unittest.TestCase):
    def test_segmentation(self):
        known={"ea","id","eis","nam","ita","at","ama","puella","salu","quin","que","eaque"}
        self.assertEqual(splits("eaque",known),[])
        self.assertEqual(splits("idque",known),[("id","-que: e")])
        self.assertEqual(splits("puellane",known),[("puella","-ne: particella interrogativa")])
        self.assertEqual(splits("amaue",known),[("ama","-ve: o")])
        for x in ("namque","itaque","atque","salue","quinque","xyzque"):self.assertEqual(splits(x,known),[],x)
    def test_build(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"demo.sqlite";r=build(p)
            self.assertEqual(r["keys"],1030);self.assertGreater(r["forms"],20263)
            with sqlite3.connect(p) as db:
                for s,ident,c in [("Miltiadem","biennio-b041-001","PROPN;ACC;SG"),("Ciceronis","biennio-b041-002","PROPN;GEN;SG"),("Athenis","biennio-b041-011","PROPN;ABL;PL"),("set","l07-b-094","VAR;ORTH"),("aput","l07-c-095","VAR;ORTH"),("feceramus","draft-023","V;IND;PLUP;ACT;1;PL"),("fecissent","draft-023","V;SUB;PLUP;ACT;3;PL"),("capiatur","draft-027","V;SUB;PRES;PASS;3;SG"),("proficiscitur","l07-a-031","V;IND;PRES;DEP;3;SG"),("natus","l07-a-030","V;PART;PERF_DEP;M;NOM;SG"),("amabatur","l07-a-001","V;IND;IMPF;PASS;3;SG"),("dari","draft-015","V;INF;PRES;PASS")]:
                    self.assertTrue(db.execute("SELECT 1 FROM form f JOIN draft_identity d ON d.entry_id=f.entry_id WHERE f.search_key=? AND d.draft_id=? AND f.analysis_code=?",(key(s),ident,c)).fetchone(),(s,ident,c))
                self.assertEqual(db.execute("SELECT count(*) FROM sense_source").fetchone()[0],0)
if __name__=="__main__":unittest.main()
