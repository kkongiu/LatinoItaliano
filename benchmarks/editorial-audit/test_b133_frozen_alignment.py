import unittest
from b133_frozen_alignment import norm,split_prefix,gutter,candidates
class AlignmentChecks(unittest.TestCase):
 def test_diacritic_and_edge_noise(self):self.assertEqual(norm(' Uterūs^ '),'uterus')
 def test_internal_characters_preserved(self):self.assertEqual(norm('X-Y²'),'x-y²')
 def test_prefix_separate(self):self.assertEqual(split_prefix(['2.','super']),(['super'],2))
 def test_prefix_joined(self):self.assertEqual(split_prefix(['2.super']),(['super'],2))
 def test_shifted_right_column(self):self.assertLess(gutter([.11,.12,.13,.47,.48,.5])[0],.47)
 def test_shape_not_spelling(self):
  lines={'R':[{'line':4,'top':.25,'words':['wrong']},{'line':5,'top':.255,'words':['expected']}]}
  self.assertEqual(candidates(lines,[1,'R',.249])[0]['line'],4)
if __name__=='__main__':unittest.main()
