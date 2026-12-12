import unittest
from build_c09_c14 import diagnose,inventories,coverage,alternatives
class Tests(unittest.TestCase):
    def test_missing_and_homonyms(self):
        ts={"a":{"search_key":"os","draft_id":"a","gloss":"bocca","fingerprint":"x"},"b":{"search_key":"os","draft_id":"b","gloss":"osso","fingerprint":"y"},"c":{"search_key":"rosa","draft_id":"c","gloss":"rosa","fingerprint":"z"}}
        r,d=diagnose(ts,{"rosa":[1]},{"os":{("os","entry/1")}},{"os":[("line/1/senses/0",{"bocca"})]})
        self.assertEqual(r["missing_ls_sense_keys"],1);self.assertEqual(r["missing_ls_sense_tasks"],2)
        self.assertEqual(r["overlap_ambiguous_identity"],1);self.assertEqual(r["verified_senses"],0)
        self.assertEqual(d["matches"][0]["status"],"candidate_only")
    def test_rank_no_holdout_leak(self):
        train={"a":["rosa","rosa","lilium"]};hold={"a":["arbor"]};heads={"rosa","lilium","arbor"}
        sets,r=inventories({"rosa"},train,hold,heads,{},(2,3))
        self.assertEqual(sets[2],{"rosa","lilium"});self.assertNotIn("arbor",sets[3])
        self.assertFalse(r["3"]["target_met"])
        self.assertEqual(r["2"]["holdout"]["a"]["any_candidate"],0)
    def test_ambiguous_coverage(self):
        r=coverage(["x","x","y"],{"a"},{"a","b"},{"x":{"a","b"}})
        self.assertEqual(r["any_candidate"],2);self.assertEqual(r["all_candidates"],0);self.assertEqual(r["no_candidate_in_inventory"],1)
    def test_alternatives(self):self.assertEqual(alternatives("Rosa, fiore; pianta"),{"rosa","fiore","pianta"})
if __name__=="__main__":unittest.main()
