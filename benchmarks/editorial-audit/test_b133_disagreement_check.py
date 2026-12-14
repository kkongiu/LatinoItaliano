import unittest, xml.etree.ElementTree as ET
from b133_disagreement_check import classify
def words(text):
    return [ET.fromstring(f'<WORD coords="480,70,540,60">{t}</WORD>') for t in text.split()]
class Audit(unittest.TestCase):
    def test_exact_on_right_not_first_word_midpoint(self):
        self.assertEqual(classify(words('lemma,'),'lemma',0,1,'R',1000),'exact_rejected_by_midpoint')
    def test_fragmented_and_corrupt_not_promoted(self):
        self.assertEqual(classify(words('le xn'),'lemma',0,2,'R',1000),'fragmented_and_nonmatching')
    def test_bounded_spans(self):
        with self.assertRaises(ValueError):classify(words('lemma'),'lemma',0,2,'R',1000)
    def test_first_word_midpoint_keeps_exact_left(self):
        self.assertEqual(classify(words('lemma'),'lemma',0,1,'L',1000),'exact_other')
if __name__=='__main__':unittest.main()
