import tempfile,unittest
from pathlib import Path
from run_lemlat_engine import read_output

class EngineOutputTests(unittest.TestCase):
    def test_alternatives_and_feature_codes(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"out.xml"
            p.write_text("""<LEMLAT><Analyses><input_worform>vis</input_worform><Analysis>
            <morphological_analyses><morphological_feats>--f-s--</morphological_feats></morphological_analyses>
            <Lemmas><Lemma lemma="vis" n_id="1"/><Lemma lemma="volo" n_id="2" type="ipo"/></Lemmas>
            </Analysis></Analyses></LEMLAT>""")
            links,c,w,f=read_output(p,{"uis"})
            self.assertEqual(links["uis"],{"uis","uolo"})
            self.assertEqual(c["lemma_nodes"],2)
            self.assertEqual(w,{"7":1})
            with self.assertRaisesRegex(ValueError,"unexpected form"):read_output(p,{"x"})
if __name__=="__main__":unittest.main()
