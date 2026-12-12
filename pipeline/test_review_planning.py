import unittest
from plan_expansion_1000 import select,proxy
from build_sense_review_packets import validate_evidence
class ReviewPlanningTests(unittest.TestCase):
    def test_pilot_preserved(self):
        chosen,scores,_=select({"a"},{"x":["b","c","c"]},{"a","b","c"},{},2)
        self.assertEqual(chosen,{"a","c"})
    def test_ambiguity_retained(self):
        c=proxy(["x","x","y"],{"a"},{"a","b"},{"x":{"a","b"}})
        self.assertEqual(c["any_candidate_in_inventory"],2)
        self.assertEqual(c["ambiguous_tokens"],2)
        self.assertEqual(c.get("all_candidates_in_inventory",0),0)
    def test_rank_fractional(self):
        c,s,_=select({"a"},{"x":["z","z","b"]},{"a","b","c","d"},{"z":{"c","d"}},3)
        self.assertEqual(s["c"],1)
        self.assertEqual(c,{"a","b","c"})
    def test_lemma_only_not_support(self):
        t={"task_id":"a:1","fingerprint":"x"}
        e={"task_id":"a:1","fingerprint":"x","status":"supports","source_key":"ls","locator":"1","reviewer":"fixture","reason":"fixture","checked_at":"2026-12-12","relation":"lemma_only","source_sha256":"a"*64}
        with self.assertRaisesRegex(ValueError,"lemma-only"):validate_evidence(t,e)
        e["relation"]="sense_specific"
        self.assertTrue(validate_evidence(t,e))
        e["fingerprint"]="old"
        with self.assertRaisesRegex(ValueError,"stale"):validate_evidence(t,e)
if __name__=="__main__":unittest.main()
