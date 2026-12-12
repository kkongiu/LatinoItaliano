import tempfile,unittest,sqlite3
from pathlib import Path
from build_expansion_lot_a import build,load_lot
from release_audit import audit
class ExpansionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.db=Path(self.tmp.name)/"lot.sqlite";self.rows=load_lot()
    def test_build(self):
        r=build(self.db,self.rows)
        self.assertEqual((r["total_keys"],r["total_identities"],r["total_senses"]),(200,216,577))
        self.assertTrue(r["pilot_unchanged"])
        self.assertFalse(audit(self.db)["release_ready"])
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM entry WHERE search_key='liber'").fetchone()[0],2)
    def test_collision(self):
        self.rows[0]["lemma"]="sum"
        with self.assertRaisesRegex(ValueError,"pilot collision"):build(self.db,self.rows)
        self.assertFalse(self.db.exists())
    def test_promotion_rejected(self):
        self.rows[0]["senses"][0]["status"]="reviewed"
        with self.assertRaisesRegex(ValueError,"invalid draft sense"):build(self.db,self.rows)
    def test_existing_db_preserved(self):
        self.db.write_bytes(b"fixture")
        with self.assertRaises(FileExistsError):build(self.db,self.rows)
        self.assertEqual(self.db.read_bytes(),b"fixture")
if __name__=="__main__":unittest.main()
