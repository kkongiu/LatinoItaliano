import unittest
from types import SimpleNamespace
from run_whitaker_comparison import head_candidate
def lex(pos,roots,form=(),category=(1,1)):
    return SimpleNamespace(wordType=SimpleNamespace(name=pos),roots=roots,form=form,category=category)
class WhitakerHeadTests(unittest.TestCase):
    def test_noun(self):
        self.assertEqual(head_candidate(lex("N",["ros","ros"],["F"]),lambda p,c,f:"a"),"rosa")
    def test_deponent(self):
        def ending(p,c,f):
            self.assertEqual(f,["PRES","PASSIVE","IND","1","S"])
            return "or"
        self.assertEqual(head_candidate(lex("V",["loqu"],["DEP"],(3,1)),ending),"loquor")
    def test_unknown_not_stem(self):
        self.assertIsNone(head_candidate(lex("PRON",["qu"]),lambda *a:"i"))
        self.assertIsNone(head_candidate(lex("V",[]),lambda *a:"o"))
    def test_no_paradigm(self):
        def fail(*a):raise Exception("missing")
        self.assertIsNone(head_candidate(lex("N",["ros"],["F"]),fail))
if __name__=="__main__":unittest.main()
