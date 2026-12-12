import unittest
from diagnose_b04 import classify
class Test(unittest.TestCase):
    def test_partition(self):
        c,q=classify(["a","b","c","d","e"],{"a"},{"x"},{"c"},{"b":{"x"},"d":{"z"}},{"c"})
        self.assertEqual(c,{"original_demo":1,"staged_candidate_only":1,"italian_candidate_outside_frozen_inventory":1,"headword_candidate_no_italian_in_staged_pool":1,"no_headword_or_form_candidate":1})
        self.assertEqual(sum(q.values()),3)
if __name__=="__main__":unittest.main()
