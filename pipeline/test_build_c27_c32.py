import tempfile,unittest,sqlite3
from pathlib import Path
from build_c27_c32 import build,rank
from morph_c27_c28 import noun_class,verb_class
class Tests(unittest.TestCase):
    def test_strict_classes(self):
        self.assertIsNone(noun_class("deus","sostantivo maschile","deus, dei"))
        self.assertIsNone(noun_class("arma","sostantivo neutro plurale","arma, armorum"))
        self.assertIsNone(verb_class("fero","verbo irregolare","fero, fers, tuli, latum, ferre"))
        self.assertEqual(noun_class("rosa","sostantivo femminile","rosa, rosae"),("first","ros"))
    def test_build(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"demo.sqlite";r=build(p)
            self.assertEqual((r["keys"],r["senses"]),(1000,2038))
            self.assertGreater(r["forms"],325);self.assertEqual(r["source_readiness"]["approved_components"],0)
            self.assertTrue(all(x["pass"] for x in r["morphology_probes"]),r["morphology_probes"])
            with sqlite3.connect(p) as db:
                self.assertIsNone(rank(db,"os","lingua fracta"))
                self.assertIsNone(rank(db,"occido","nihil"))
                self.assertEqual(rank(db,"populus","arbor alta"),"l07-a-102")
if __name__=="__main__":unittest.main()
