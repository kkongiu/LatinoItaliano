import tempfile,unittest
from pathlib import Path
from run_lemlat_engine import read_output,run_isolated,EngineMemoryCrash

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
    def test_isolation_counts_failures(self):
        def fake(exe,words,name):
            if "bad" in words:raise EngineMemoryCrash("fixture")
            return {k:{k} for k in words},{"counts":{"analysis_nodes":len(words)},"feature_code_widths":{"7":len(words)},"xml_bytes":12},{"-------":len(words)}
        links,stats,features,failed=run_isolated(None,{"a","bad","c","d"},runner=fake,chunk_size=4)
        self.assertEqual(failed,{"bad"})
        self.assertEqual(set(links),{"a","c","d"})
        self.assertEqual(stats["requested_types"],4)
        self.assertEqual(stats["recognized_types"],3)
        self.assertEqual(stats["memory_failed_types"],1)
        self.assertEqual(stats["counts"]["analysis_nodes"],3)
        self.assertEqual(features["-------"],3)
    def test_other_errors_not_hidden(self):
        def fake(*args):raise ValueError("invalid result")
        with self.assertRaisesRegex(ValueError,"invalid result"):
            run_isolated(None,{"a"},runner=fake)
if __name__=="__main__":unittest.main()
