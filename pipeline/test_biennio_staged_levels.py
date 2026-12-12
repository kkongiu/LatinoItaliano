import unittest
from biennio_staged_levels import levels,evaluate
class Test(unittest.TestCase):
    def test_nested_priority(self):
        base={"base"};available={f"k{i:04}" for i in range(6000)}
        r=levels(base,available,{"k5999":5},{"k5998":20},{})
        self.assertEqual([len(x) for x in r.values()],[2000,3000,5000])
        self.assertTrue(r[2000]<r[3000]<r[5000])
        self.assertIn("k5999",r[2000]);self.assertIn("base",r[5000])
    def test_distinct_lookup(self):
        r=evaluate({"a":["rosa","rosae","rosaque","xyz"]},{"rosa":{1}},{},{"rosa"},{"rosa"},{"rosae":{"rosa"}})
        self.assertEqual(r["exact_union_pct"],50)
        self.assertEqual(r["with_segmentation_pct"],75)
        self.assertEqual(r["counts"]["additional_external_candidate"],1)
if __name__=="__main__":unittest.main()
