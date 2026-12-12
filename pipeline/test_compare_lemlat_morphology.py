import unittest
from compare_lemlat_morphology import decode,evaluate
class MorphologyTests(unittest.TestCase):
    def test_positions(self):
        book={(1,"n"):{("POS","noun")},(6,"a"):{("case","acc")}}
        self.assertEqual(decode("n--",book),[(1,"POS","noun")])
        self.assertEqual(decode("--a----",book),[(6,"case","acc")])
        self.assertIsNone(decode("x--",book))
    def test_ambiguity(self):
        b={(1,"n"):{("POS","noun"),("POS","numeral")}}
        self.assertIsNone(decode("n--",b))
    def test_nonmatching_is_not_recall(self):
        r=evaluate([("x","a","NOUN"),("y","b","NOUN")],{"kaikki":{},"generated":{"x":{"a"}},"lemlat":{"x":{"c"},"y":{"b"}}},set())["counts"]
        self.assertEqual(r["baseline_gold_recalled"],1)
        self.assertEqual(r["combined_gold_recalled"],2)
        self.assertEqual(r["lemlat_nonmatching_tokens"],1)
        self.assertEqual(r["new_gold_recalled"],1)
if __name__=="__main__":unittest.main()
