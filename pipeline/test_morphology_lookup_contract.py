import tempfile,unittest,sqlite3
from pathlib import Path
from morphology_lookup_contract import SCHEMA,Source,lookup
class LookupContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
    def create(self,key,family,rows):
        p=self.root/(key+".sqlite")
        with sqlite3.connect(p) as db:
            db.executescript(SCHEMA)
            db.executemany("INSERT INTO metadata VALUES(?,?)",[("source_key",key),("snapshot","fixture"),("status","STAGING_ONLY")])
            db.executemany("INSERT INTO candidate VALUES(?,?,?,?,?,?,?,?)",rows)
        return Source(p,key,"fixture",family)
    def test_homonyms_and_provenance(self):
        a=self.create("a","base",[("1","ius","ius","ius","ius","N","NOM","1"),("2","ius","ius","ius","ius","N","ACC","2")])
        b=self.create("b","whitaker",[("1","ius","ius","ius","ius","N","NOM","3"),("3","ius","ius","iuro","iuro","V","?","4")])
        before=a.path.read_bytes()
        r=lookup("Jūs",[a,b])
        self.assertEqual(r["groups"][0]["lemma_key"],"ius")
        self.assertEqual(len(r["groups"][0]["candidates"]),3)
        self.assertEqual({(x["source_key"],x["source_lemma_id"]) for x in r["groups"][0]["candidates"]},{("a","1"),("a","2"),("b","1")})
        self.assertEqual(a.path.read_bytes(),before)
    def test_absence_vs_unknown(self):
        a=self.create("a","base",[])
        self.assertEqual(lookup("rosa",[a])["status"],"unknown")
        b=Source(self.root/"missing.sqlite","b","fixture","lemlat")
        r=lookup("rosa",[a,b]);self.assertEqual(r["status"],"incomplete")
        self.assertEqual(r["source_status"]["b"],"unavailable")
        self.assertFalse(b.path.exists())
    def test_wrong_snapshot(self):
        a=self.create("a","base",[])
        wrong=Source(a.path,"a","other","base")
        self.assertEqual(lookup("rosa",[wrong])["source_status"]["a"],"metadata_mismatch")
    def test_invalid_key(self):
        a=self.create("a","base",[("1","rosa","rosa","rosa","bad","N","NOM","1")])
        self.assertEqual(lookup("rosa",[a])["source_status"]["a"],"invalid_candidate")
    def test_all_alternatives(self):
        a=self.create("a","base",[(str(i),"rosa","rosa",l,l,"N","?","1") for i,l in enumerate(["rosa","rosa","ros","rodo","rosae","rosarium"])])
        self.assertEqual(len(lookup("rosa",[a])["groups"]),5)
if __name__=="__main__":unittest.main()
