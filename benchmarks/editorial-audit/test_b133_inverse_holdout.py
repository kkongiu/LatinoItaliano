import unittest
from b133_inverse_holdout import align,evaluate

class Tests(unittest.TestCase):
    def setUp(self):
        self.rows=[dict(line=i,center=.1+i*.014) for i in range(5)]
    def test_alignment_and_ambiguity(self):
        self.assertEqual(align(self.rows,[.101,.114,.18]),[0,1,None])
        self.assertEqual(align([dict(line=0,center=.10),dict(line=1,center=.108)],[.104]),[None])
    def test_internal_split(self):
        self.assertEqual(evaluate([0,2,4],[0,4],self.rows),dict(correct=2,extras=1,predicted=3,internal_spans=0))
    def test_clean_span(self):
        self.assertEqual(evaluate([0,4],[0,4],self.rows)['internal_spans'],1)

if __name__=='__main__':unittest.main()
