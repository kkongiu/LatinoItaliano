import json,sqlite3,tempfile,unittest
from pathlib import Path
from build_editorial_v1 import ROOT
from build_c05_c07 import build_enrichment,DATA
from build_c08_review import consolidate,source_index,NOTES
from audit_tei_ocr import metadata
class C08Test(unittest.TestCase):
    def test_source_index(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"fixture.xml"
            p.write_text('<TEI><entryFree key="os1"><sense>mouth</sense></entryFree><entryFree key="os2"><sense>bone</sense></entryFree></TEI>')
            idx=source_index(p,{"os"},metadata(p)["sha256"])
            self.assertEqual(len(idx["os"]),2)
            self.assertEqual({x["entry_key"] for x in idx["os"]},{"os1","os2"})
            self.assertNotIn("mouth",json.dumps(idx))
            with self.assertRaisesRegex(ValueError,"snapshot changed"):source_index(p,{"os"},"0"*64)
    def test_cumulative(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"draft.sqlite";build_enrichment(p,json.loads(DATA.read_text()))
            before=p.read_bytes()
            spans=json.loads((ROOT/"data/audit/calonghi-entry-spans.json").read_text())
            mapping=json.loads((ROOT/"data/audit/pilot-sense-review.json").read_text())["identities"]
            notes=json.loads(NOTES.read_text())
            with sqlite3.connect(p) as db:
                index={"os":[{"entry_key":"os1","entry_locator":"entry/1","sense_locator":"entry/1/sense[0]"}]}
                m,r=consolidate(db,index,notes,spans,mapping,"0"*64)
                self.assertEqual((r["keys"],r["identities"],r["senses"]),(1000,1025,2038))
                self.assertEqual(r["ambiguous_groups"],24)
                self.assertEqual(r["historical_groups"],4)
                self.assertEqual(r["historical_shared_marker_codes"],4)
                self.assertEqual(r["gap_counts"]["no_verified_sense_evidence"],2038)
                self.assertEqual(r["verified_evidence"],0)
                self.assertTrue(all(not t["verified_evidence"] for t in m["tasks"]))
                self.assertEqual(r,consolidate(db,index,notes,spans,mapping,"0"*64)[1])
                with self.assertRaisesRegex(ValueError,"identity notes"):consolidate(db,index,{},spans,mapping,"0"*64)
            self.assertEqual(p.read_bytes(),before)
if __name__=="__main__":unittest.main()
