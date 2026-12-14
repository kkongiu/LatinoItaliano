import unittest
from review_short_outputs import select,hash_text

class ExactGroups(unittest.TestCase):
 def setUp(self):
  self.text='a! a! a! a! a!'
  self.h=hash_text(self.text)
  self.labels=[dict(sha256=self.h,rows=1,category='repetition')]
  self.rows=[(1,'NEEDS_EDITORIAL_REVIEW',self.h,'src',self.text),
             (2,'INCIDENT_CONFIRMED',hash_text('old'),'src2','old')]
 def test_match(self): self.assertEqual(select(self.labels,self.rows),({2},{1}))
 def test_edited_text_rejected(self):
  with self.assertRaisesRegex(ValueError,'output hash'): select(self.labels,[(1,'NEEDS_EDITORIAL_REVIEW',self.h,'src','changed')])
 def test_unknown_output_rejected(self):
  with self.assertRaisesRegex(ValueError,'hash scope'): select([],self.rows)
 def test_duplicated_manifest_rejected(self):
  with self.assertRaisesRegex(ValueError,'hash scope'): select(self.labels*2,self.rows)
 def test_distinct_source_rejected(self):
  self.labels[0]['rows']=2
  with self.assertRaisesRegex(ValueError,'group scope'): select(self.labels,self.rows+[(3,'NEEDS_EDITORIAL_REVIEW',self.h,'other',self.text)])
if __name__=='__main__':unittest.main()
