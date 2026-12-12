import unittest
from compare_morphology_policies import policies,compare,aggregate
class PolicyTests(unittest.TestCase):
    def test_union_and_cascade(self):
        p=policies({"a"},{"b"},{"c"})
        self.assertEqual(set(p["union"]),{"a","b","c"})
        self.assertEqual(set(p["empty_fallback"]),{"a","b"})
        self.assertEqual(p["agreement_fallback"],["a","b","c"])
        self.assertEqual(policies(set(),set(),{"c"})["empty_fallback"],["c"])
    def test_consensus(self):
        self.assertEqual(policies({"a","b"},{"b"},{"c"})["consensus_top1"],["b"])
        self.assertEqual(policies({"a"},{"a"},{"b"})["agreement_fallback"],["a"])
    def test_overlap_and_failed_denominator(self):
        gold=[("x","a","NOUN"),("y","b","NOUN"),("z","c","NOUN")]
        r=compare(gold,set(),{},{"z":{"d"}},{"x":{"a"}},{"x":{"a"},"y":{"b"}},{"z"})
        self.assertEqual(r["counts"],{"tokens":3,"memory_failed_tokens":1})
        self.assertEqual(r["overlap"],{"baseline_misses":3,"both":1,"lemlat_only":1,"neither":1})
        self.assertEqual(r["policies"]["union"]["gold_recalled"],2)
        self.assertEqual(r["policies"]["empty_fallback"]["gold_recalled"],2)
        self.assertEqual(aggregate({"a":r,"b":r})["policies"]["union"]["tokens"],6)
        self.assertEqual(aggregate({"a":r,"b":r})["policies"]["union"]["max_candidates"],1)
    def test_no_candidate_is_not_correct(self):
        p=policies([],[],[])
        self.assertTrue(all(not v for v in p.values()))
if __name__=="__main__":unittest.main()
