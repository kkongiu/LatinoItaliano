import unittest
from types import SimpleNamespace
from benchmark_whitaker_features import evaluate,map_features,improved_head,esse_index
def en(x):return SimpleNamespace(name=x)
class FeatureTests(unittest.TestCase):
    def test_map(self):
        a=SimpleNamespace(wordType=en("V"),features={"Mood":en("IND"),"Person":en("3"),"Voice":en("ACTIVE"),"Tense":en("PRES")})
        self.assertEqual(map_features(a),{"Mood":"Ind","VerbForm":"Fin","Person":"3","Voice":"Act"})
    def test_joint_not_cross_analysis(self):
        gold=[("x","a","NOUN",{"Case":{"Nom"},"Number":{"Sing"},"Tense":{"Pres"}})]
        r=evaluate(gold,{"x":[("a",{"Case":"Nom","Number":"Plur"}),("a",{"Case":"Acc","Number":"Sing"})]})
        self.assertEqual(r["overall"]["joint_recalled"],0)
        self.assertEqual(r["features"]["Case"]["gold_recalled"],1)
        self.assertEqual(r["features"]["Number"]["gold_recalled"],1)
        self.assertEqual(r["unmapped_gold_feature_slots"],{"Tense":1})
    def test_wrong_lemma_not_credit(self):
        r=evaluate([("x","a","NOUN",{"Case":{"Nom"}})],{"x":[("b",{"Case":"Nom"})]})
        self.assertEqual(r["features"]["Case"]["gold_recalled"],0)
    def test_unavailable_stays_denominator(self):
        r=evaluate([("x-x","a","NOUN",{"Case":{"Nom"}})],{})
        self.assertEqual(r["overall"]["tokens_with_mapped_gold_features"],1)
        self.assertEqual(r["overall"]["joint_recalled"],0)
    def test_adv_base(self):
        lex=SimpleNamespace(wordType=en("ADV"),roots=["bene"],id=42)
        self.assertEqual(improved_head(lex,None,None,set()),"bene")
    def test_sum_requires_source_signature(self):
        lex=SimpleNamespace(wordType=en("V"),roots=[],id=0)
        infl=SimpleNamespace(wordType=en("V"),stem="sunt",affix="",features={"Tense":en("PRES"),"Voice":en("ACTIVE"),"Mood":en("IND"),"Person":en("3"),"Number":en("P")})
        idx=esse_index([{"orth":"sunt","pos":"V","form":["PRES","ACTIVE","IND","3","P"]}])
        self.assertEqual(improved_head(lex,infl,None,idx),"sum")
        infl.features["Person"]=en("2")
        self.assertIsNone(improved_head(lex,infl,None,idx))
if __name__=="__main__":unittest.main()
