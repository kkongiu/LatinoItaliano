import tempfile,unittest,sqlite3,copy
from pathlib import Path
from build_expansion_manifest import build,load_manifest
from build_expansion_lot_a import build as build_a,load_lot
from build_sense_review_packets import tasks
from release_audit import audit
from expansion_review_queue import queue
class ManifestTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.p=Path(self.tmp.name)
    def test_build_and_parity(self):
        db=self.p/"all.sqlite";r=build(db,load_manifest())
        specs=load_manifest()
        self.assertEqual((r["total_keys"],r["total_identities"],r["total_senses"]),tuple(base+sum(s[k] for s,_ in specs) for base,k in [(100,"keys"),(112,"identities"),(345,"senses")]))
        old=self.p/"a.sqlite";build_a(old,load_lot())
        with sqlite3.connect(old) as a,sqlite3.connect(db) as b:
            x,y=tasks(a),tasks(b)
            self.assertTrue(all(y[k]==v for k,v in x.items()))
            self.assertEqual(b.execute("SELECT count(*) FROM entry WHERE search_key='occido'").fetchone()[0],2)
        self.assertFalse(audit(db)["release_ready"])
    def test_cross_lot_collision(self):
        specs=copy.deepcopy(load_manifest())
        specs[1][1][0]["lemma"]="amo"
        with self.assertRaisesRegex(ValueError,"collides"):build(self.p/"bad.sqlite",specs)
        self.assertFalse((self.p/"bad.sqlite").exists())
    def test_no_overwrite(self):
        p=self.p/"exists.sqlite";p.write_bytes(b"fixture")
        with self.assertRaises(FileExistsError):build(p,load_manifest())
        self.assertEqual(p.read_bytes(),b"fixture")
    def test_review_signal_not_evidence(self):
        t={"a:1":{"task_id":"a:1","draft_id":"a","search_key":"liber","fingerprint":"f","gloss":"libro, opera scritta"},
           "b:1":{"task_id":"b:1","draft_id":"b","search_key":"liber","fingerprint":"g","gloss":"libero"}}
        p,c=queue(t,{"liber":[{}]},{"liber":[{"locator":"line/1/senses/0","words":{"libro"}}]},{"a":"A","b":"A"})
        self.assertEqual(c["A"]["with_exact_word_probe"],1)
        self.assertEqual(c["A"]["ambiguous_identity"],2)
        self.assertTrue(all(x["priority"]=="identity" and x["evidence"]==[] and x["review_status"]=="pending" for x in p))
if __name__=="__main__":unittest.main()
