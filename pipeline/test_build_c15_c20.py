import unittest
from build_c15_c20 import choose,context_probes
from audit_c19_examples import has_sequence,words
class Tests(unittest.TestCase):
    def test_exact_context(self):
        self.assertTrue(has_sequence(words('Musa, mihi causas memora'),words('mihi causas')))
        self.assertFalse(has_sequence(words('Musa mihi causas memora'),words('causas mihi')))
    def test_select_only_italian(self):
        levels=choose({"a"},["b","c","d"],{"c","d"},(2,3,4))
        self.assertEqual(levels[2],{"a","c"});self.assertEqual(levels[3],{"a","c","d"});self.assertEqual(len(levels[4]),3)
    def test_nested(self):
        levels=choose({"a"},["b","c","d"],{"b","c","d"},(2,3,4))
        self.assertTrue(levels[2]<levels[3]<levels[4])
if __name__=="__main__":unittest.main()
