import unittest
from b133_boundary_baseline import propose,score
def line(i,y,x,words):return dict(line=i,top=y,x=x,words=words.split())
class Tests(unittest.TestCase):
 def test_candidate_order_ignores_ocr_line_order_and_unmarked_body(self):
  cols={'L':[line(9,.22,.11,'rosa, ae, f. fiore'),line(2,.31,.11,'altra, m. testo'),line(3,.26,.11,'testo dell esempio')],'R':[]}
  self.assertEqual(propose(cols),[('L',9),('L',2)])
 def test_adjacent_candidates_across_page_with_no_seeded_start(self):
  s={'slot':'ed/page-mid/1','start':[10,'R',.7],'next_head':[11,'L',.12]}
  sel={s['slot']:{'start':8,'next_head':7}}
  m={'slots':[s]}
  self.assertEqual(score({'ed/10':[['R',8]],'ed/11':[['L',7]]},m,sel)['exact_span'],1)
  self.assertEqual(score({'ed/10':[['R',8],['R',3]],'ed/11':[['L',7]]},m,sel)['exact_span'],0)
  self.assertEqual(score({'ed/10':[],'ed/11':[['L',7]]},m,sel)['exact_span'],0)
if __name__=='__main__':unittest.main()
