import unittest
from morphology_eval_partitions import plan,split
class PartitionTests(unittest.TestCase):
    def test_full_keeps_unprocessable_tokens(self):
        rows=[("a","a","NOUN"),("a","a","NOUN"),("b","b","NOUN"),("a-b","a","NOUN")]
        freq,top,engine,evaluated=plan({"x":rows},0)
        self.assertEqual(engine,{"a","b"})
        self.assertEqual(evaluated,{"a","b","a-b"})
        groups=split(rows,top,{"a"})
        self.assertEqual(len(groups["unsupported_engine_form"]),1)
        self.assertEqual(len(groups["new_development_form"]),2)
        self.assertEqual(sum(len(groups.get(k,[])) for k in ("frequent","long_tail","unsupported_engine_form")),len(rows))
    def test_limit_reproduces_frequency_sort(self):
        _,_,engine,evaluated=plan({"x":[("b","b","N"),("a","a","N"),("z-z","z","N")]},1)
        self.assertEqual(engine,{"a"})
        self.assertEqual(evaluated,engine)
    def test_negative_rejected(self):
        with self.assertRaises(ValueError):plan({},-1)
if __name__=="__main__":unittest.main()
