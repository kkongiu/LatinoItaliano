import copy,json,tempfile,sqlite3,unittest
from pathlib import Path
from build_editorial_v1 import apply,DELTA
from release_audit import audit

class EditorialV1Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/"draft.sqlite"
        self.delta=json.loads(DELTA.read_text(encoding="utf-8"))
    def test_build_and_gate(self):
        r=apply(self.path,self.delta)
        self.assertEqual(r["lemma_keys"],100)
        self.assertEqual(r["draft_identities"],112)
        self.assertEqual(r["reviewed_senses"],0)
        self.assertFalse(audit(self.path)["release_ready"])
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM entry WHERE search_key='fides'").fetchone()[0],2)
            self.assertEqual(db.execute("SELECT count(*) FROM editorial_sense_queue").fetchone()[0],r["draft_sense_groups"])
    def test_stale_gloss(self):
        self.delta["edits"][0]["replacements"][0]["expected"]="not the baseline"
        with self.assertRaisesRegex(ValueError,"stale"):apply(self.path,self.delta)
        self.assertFalse(self.path.exists())
    def test_duplicate_identity(self):
        self.delta["edits"].append(copy.deepcopy(self.delta["edits"][0]))
        with self.assertRaisesRegex(ValueError,"duplicate"):apply(self.path,self.delta)
    def test_cannot_promote(self):
        self.delta["additions"][0]["review_status"]="reviewed"
        with self.assertRaisesRegex(ValueError,"not an original draft"):apply(self.path,self.delta)
    def test_no_overwrite(self):
        self.path.write_bytes(b"existing")
        with self.assertRaises(FileExistsError):apply(self.path,self.delta)
        self.assertEqual(self.path.read_bytes(),b"existing")
if __name__=="__main__":unittest.main()
