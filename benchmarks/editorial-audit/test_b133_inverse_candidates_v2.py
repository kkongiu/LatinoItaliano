import unittest
from b133_inverse_candidates_v2 import heading,inverse_candidates_v2

class Tests(unittest.TestCase):
    def test_senses_are_not_homonym_heads(self):
        self.assertTrue(heading(['1.', 'Spesso,','agg.']))
        self.assertTrue(heading(['2.Spesso,','avv.']))
        self.assertFalse(heading(['2)', 'spesso,','saepe']))
        self.assertFalse(heading(['Spesso']))
    def test_sparse(self):
        rows=[dict(line=i,x=.06,top=.215+i*.03,words=['body']) for i in range(20)]
        a=dict(line=21,x=.08,top=.12,words=['Uno,','x'])
        b=dict(line=22,x=.081,top=.92,words=['2.','Uno,','y'])
        self.assertEqual(inverse_candidates_v2({'L':rows+[a,b],'R':[]}),[('L',21),('L',22)])
        self.assertEqual(inverse_candidates_v2({'L':rows+[a],'R':[]}),[])
