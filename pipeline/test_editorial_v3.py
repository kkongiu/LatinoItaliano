import json,tempfile,unittest,sqlite3
from pathlib import Path
from build_editorial_v1 import apply,ROOT
from release_audit import audit
class EditorialV3Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db=Path(self.temp.name)/"draft.sqlite"
        self.delta=json.loads((ROOT/"data/pilot/editorial-delta-v3.json").read_text())
    def test_complete_observations(self):
        r=apply(self.db,self.delta)
        self.assertEqual(r["lemma_keys"],100)
        self.assertEqual(r["draft_identities"],112)
        self.assertEqual(r["proposed_identities"],112)
        self.assertEqual(r["reviewed_senses"],0)
        self.assertEqual(r["draft_sense_groups"],345)
        self.assertFalse(audit(self.db)["release_ready"])
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM editorial_proposal_v1").fetchone()[0],112)
            self.assertEqual(db.execute("SELECT count(*) FROM editorial_construction_review").fetchone()[0],88)
    def test_missing_observation_fails(self):
        self.delta["edits"].pop()
        with self.assertRaisesRegex(ValueError,"missing editorial observations"):apply(self.db,self.delta)
        self.assertFalse(self.db.exists())
if __name__=="__main__":unittest.main()
