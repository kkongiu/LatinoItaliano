import unittest
from b133_layout_headers import prepare
def rows(cut=.055):
    r=lambda i,t,n:{'top':t,'line':i,'words':['w']*n}
    return [r(0,.032,2),r(1,.033,1),r(2,cut,8)]+[r(3+i,cut+.013*(i+1),8) for i in range(66)]
class TestLayout(unittest.TestCase):
    def test_keeps_early_body(self):
        clean,ok=prepare({'L':rows(),'R':rows()})
        self.assertTrue(ok)
        self.assertEqual(min(r['line'] for r in clean['L']),2)
    def test_fallback_if_columns_disagree(self):
        clean,ok=prepare({'L':rows(),'R':rows(.070)})
        self.assertFalse(ok)
        self.assertGreaterEqual(min(r['top'] for r in clean['L']),.065)
    def test_not_strip_apparent_body_as_header(self):
        left=rows();left[0]['words']=['x']*8
        _,ok=prepare({'L':left,'R':rows()})
        self.assertFalse(ok)
