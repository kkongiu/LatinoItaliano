import json,sqlite3,tempfile,unittest
from pathlib import Path
from build_editorial_v1 import ROOT
from build_c05_c07 import build_enrichment,DATA
from route_semantic_review import route
class RouteTest(unittest.TestCase):
    def test_full_routing(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"draft.sqlite";build_enrichment(p,json.loads(DATA.read_text()))
            before=p.read_bytes()
            spans=json.loads((ROOT/"data/audit/calonghi-entry-spans.json").read_text())
            mapping=json.loads((ROOT/"data/audit/pilot-sense-review.json").read_text())["identities"]
            with sqlite3.connect(p) as db:packets,r=route(db,spans,mapping)
            self.assertEqual(len(packets),2038)
            self.assertEqual(r["historical_entry_spans"],8)
            self.assertEqual(r["identities_with_historical_candidates"],4)
            self.assertEqual(r["counts"]["tasks_with_lexical_assessments"],12)
            self.assertEqual(sum(v for k,v in r["counts"].items() if k.startswith("priority_")),2038)
            self.assertTrue(all(not x["verified_evidence"] for x in packets))
            self.assertEqual(p.read_bytes(),before)
if __name__=="__main__":unittest.main()
