import json,tempfile,sqlite3,unittest
from pathlib import Path
from build_c21_c26 import build,rank_context,generate,SPEC
class Tests(unittest.TestCase):
    def test_build(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"demo.sqlite";r=build(p)
            self.assertEqual((r["keys"],r["identities"],r["senses"]),(1000,1025,2038))
            self.assertTrue(all(x["retrieved"] for x in r["fixes"]))
            self.assertTrue(all(x["retrieved"] for x in r["morphology_probes"]))
            self.assertEqual(r["verified_senses"],0)
            self.assertEqual(len(r["context_probes"]),10)
            self.assertTrue(all(x["all_retained"] for x in r["context_probes"]))
            with self.assertRaises(FileExistsError):build(p)
    def test_context_retains_candidates(self):
        c=[{"draft_id":"a","order":1},{"draft_id":"b","order":1}]
        rules=[{"id":"b","order":1,"cues":["sol"]}]
        self.assertEqual([x["draft_id"] for x in rank_context(c,rules,"sol")],["b","a"])
        self.assertEqual(rank_context(c,rules,"nihil"),c)
if __name__=="__main__":unittest.main()
