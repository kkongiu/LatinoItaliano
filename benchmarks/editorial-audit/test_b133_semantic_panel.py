import copy,json,unittest
from pathlib import Path
from b133_semantic_panel import score
from b133_semantic_spans import span
def load(s):return json.loads(Path(s).read_text())
class Checks(unittest.TestCase):
    def setUp(self):
        self.m=load('b133-frozen-coordinates.json')
        self.b=load('b133-boundary-score.json')
        self.j=load('b133-semantic-labels.json')
    def test_denominators(self):
        a=score(self.m,self.b,self.j)['panels']
        self.assertEqual(a['all']['n'],24)
        self.assertEqual(a['all']['meaning_readable'],24)
        self.assertEqual(a['all']['visible_incursion'],2)
        self.assertEqual(a['missed_span']['n']+a.get('exact_span',{}).get('n',0),24)
    def test_missing_audit_record_rejected(self):
        j=copy.deepcopy(self.j)
        del j[next(iter(j))]
        with self.assertRaises(ValueError):score(self.m,self.b,j)
    def test_page_column_and_exclusive_order(self):
        r=lambda n,c:dict(line=n,center=c,words=['synthetic'])
        p={('ed',1):{'L':[r(0,.1)],'R':[r(10,.2),r(12,.1)]},('ed',2):{'L':[r(3,.1),r(4,.2)],'R':[]}}
        a=span(p,'ed',[1,'R',.1],[2,'L',.2],{'start':12,'next_head':4})
        self.assertEqual([x[:3] for x in a],[(1,'R',12),(1,'R',10),(2,'L',3)])
