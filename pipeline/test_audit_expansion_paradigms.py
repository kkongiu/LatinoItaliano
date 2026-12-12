import unittest
from types import SimpleNamespace
from audit_expansion_paradigms import plan,audit,feats_dict,evaluate_slot
class ParadigmTests(unittest.TestCase):
    def test_variant_and_periphrastic(self):
        _,slots=plan("peto","verbo","peto, petis, petivi/petii, petitum, petere")
        self.assertEqual(slots[2][1],["petivi","petii"])
        _,slots=plan("utor","verbo deponente","utor, uteris, usus sum, uti")
        self.assertNotIn("perfect_1sg",[s[0] for s in slots])
    def test_roles_not_surface_only(self):
        s=("genitive",["rosae"],{"Case":"Gen","Number":"Sing"})
        forms=[("rosae","NOUN",{"Case":"Nom","Number":"Plur"})]
        self.assertEqual(evaluate_slot(s,forms,{"NOUN"}),["pos_surface_only"])
        forms.append(("rosae","NOUN",{"Case":"Gen","Number":"Sing"}))
        self.assertEqual(evaluate_slot(s,forms,{"NOUN"}),["feature_match"])
    def test_homonyms_not_resolved(self):
        rows=[("a","os","sostantivo neutro","os, oris"),("b","os","sostantivo neutro","os, ossis")]
        report=audit(rows,lambda l:[])
        self.assertEqual(report["counts"]["parsed_homonym_identities"],2)
        self.assertEqual(report["nonhomonym_review_candidates"],0)
    def test_features(self):
        self.assertEqual(feats_dict("Case=Gen|Number=Sing"),{"Case":"Gen","Number":"Sing"})
    def test_noun_plural(self):
        _,s=plan("castra","sostantivo neutro plurale","castra, castrorum")
        self.assertEqual(s[1][2],{"Case":"Gen","Number":"Plur"})
if __name__=="__main__":unittest.main()
