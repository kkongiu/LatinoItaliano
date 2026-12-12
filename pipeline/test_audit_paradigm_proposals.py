import unittest,tempfile,sqlite3,json,copy
from pathlib import Path
from build_expansion_manifest import build,load_manifest
from audit_paradigm_proposals import audit,PATH
class Proposals(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.path=Path(cls.tmp.name)/"draft.sqlite";build(cls.path,load_manifest())
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_actual(self):
        before=self.path.read_bytes()
        with sqlite3.connect(self.path) as db:
            r=audit(db,json.loads(PATH.read_text()))
        self.assertEqual((r["keys"],r["senses"],r["paradigm_proposals"],r["cautions"]),(1000,2038,8,3))
        self.assertEqual(before,self.path.read_bytes())
    def test_stale(self):
        d=json.loads(PATH.read_text());d["proposals"][0]["old_paradigm"]="wrong"
        with sqlite3.connect(self.path) as db:
            with self.assertRaisesRegex(ValueError,"stale"):audit(db,d)
    def test_duplicate(self):
        d=json.loads(PATH.read_text());d["proposals"].append(d["proposals"][0])
        with sqlite3.connect(self.path) as db:
            with self.assertRaisesRegex(ValueError,"duplicate"):audit(db,d)
if __name__=="__main__":unittest.main()
