import unittest
from types import SimpleNamespace as S
from whitaker_adapter import pronoun_anchors,heads_for
def en(x):return S(name=x)
class AdapterTests(unittest.TestCase):
    def test_identity_and_case(self):
        lex=S(id=12,wordType=en("PRON"),roots=["qu"])
        def parse(word):
            if word not in {"qui","quis"}:return S(get_analyses=lambda:[])
            inf=S(wordType=en("PRON"),stem=word,affix="",features={"Case":en("NOM")})
            return S(get_analyses=lambda:[S(lexeme=lex,enclitic=None,inflections=[inf])])
        index,stats=pronoun_anchors(S(parse=parse))
        self.assertEqual(index,{12:{"qui","quis"}})
        self.assertEqual(stats["ambiguous_ids"],1)
        inf=S(wordType=en("PRON"))
        self.assertEqual(heads_for(lex,inf,None,set(),index,"v3"),{"qui","quis"})
        other=S(id=13,wordType=en("PRON"),roots=["qu"])
        self.assertEqual(heads_for(other,inf,None,set(),index,"v3"),set())
        self.assertEqual(heads_for(lex,inf,None,set(),index,"v2"),set())
    def test_wrong_case_not_anchor(self):
        lex=S(id=12,wordType=en("PRON"),roots=["qu"])
        inf=S(wordType=en("PRON"),stem="qui",affix="",features={"Case":en("DAT")})
        p=S(parse=lambda w:S(get_analyses=lambda:[S(lexeme=lex,enclitic=None,inflections=[inf])]))
        self.assertEqual(pronoun_anchors(p)[0],{})
if __name__=="__main__":unittest.main()
