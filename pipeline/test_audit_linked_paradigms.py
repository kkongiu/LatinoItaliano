import unittest
from types import SimpleNamespace
from audit_linked_paradigms import compare,adjusted_slots
class LinkedTests(unittest.TestCase):
    def test_degree_required_and_target_exact(self):
        rows=[("p","peior","aggettivo","peior, peior, peius"),("m","malus","aggettivo","malus, mala, malum")]
        link={"from":"p","lemma":"peior","to":"m","target":"malus","target_pos":"aggettivo","relation":"comparative"}
        def generate(lemma):
            return [SimpleNamespace(form="peior",upos="ADJ",feats={"Case":"Nom","Number":"Sing","Gender":"Masc","Degree":"Cmp" if lemma=="malus" else "Pos"})]
        r=compare(rows,generate,[link])
        self.assertEqual(r["counts"]["canonical_only"],1)
        self.assertEqual(r["counts"]["direct_degree_feature_match"],0)
        self.assertEqual(r["counts"]["alternatives"],3)
    def test_plural(self):
        self.assertEqual(adjusted_slots("plures",[("nom_m",["plures"],{"Number":"Sing"})])[0][2]["Number"],"Plur")
    def test_reject_stale_target(self):
        rows=[("p","peior","aggettivo","peior, peior, peius"),("m","malus","sostantivo","malus, mali")]
        with self.assertRaisesRegex(ValueError,"stale"):
            compare(rows,lambda _:[],[{"from":"p","lemma":"peior","to":"m","target":"malus","target_pos":"aggettivo","relation":"comparative"}])
if __name__=="__main__":unittest.main()
