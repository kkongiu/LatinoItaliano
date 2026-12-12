import unittest
from benchmark_b01 import evaluate,measure,git_blob
class Tests(unittest.TestCase):
    def test_exact_and_ambiguous(self):
        c,m=evaluate(["rosa","rosae","uis","xyz"],{"rosa":{1},"uis":{2}},{"rosae":{1},"uis":{3}})
        self.assertEqual((c["tokens"],c["covered"],c["form_only"],c["ambiguous"]),(4,3,1,1))
        self.assertEqual(m,{"xyz":1})
    def test_window_weighting(self):
        r=measure({"a":["x"],"b":["y","y","y"]},{"x":{1}}, {})
        self.assertEqual(r["coverage_pct"],25)
    def test_blob(self):
        self.assertEqual(git_blob(b""),"e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")
if __name__=="__main__":unittest.main()
