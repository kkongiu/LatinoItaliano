import unittest,json
from compact_lexicon import decode,encode,HEAD
from build_editorial_v1 import ROOT
HEADER="\t".join(HEAD)+"\n"
class CompactTest(unittest.TestCase):
    def test_regular(self):
        rows=decode(HEADER+"rosa\tfirst_f\t\t\t\t\t\trosa; fiore\namplifico\tv1_regular\t\t\t\t\t\tampliare\n","biennio-test")
        self.assertEqual(rows[0]["paradigm"],"rosa, rosae")
        self.assertEqual(rows[1]["paradigm"],"amplifico, amplificas, amplificavi, amplificatum, amplificare")
        self.assertEqual(rows[1]["kind"],"v1")
    def test_bad_inventory_or_paradigm(self):
        with self.assertRaisesRegex(ValueError,"duplicate"):
            decode(HEADER+"vita\tfirst_f\t\t\t\t\t\tvita\n","biennio-test",{"uita"})
        with self.assertRaisesRegex(ValueError,"perfect"):
            decode(HEADER+"duco\tv3\tduc\t\t\t\t\tcondurre\n","biennio-test")
        with self.assertRaisesRegex(ValueError,"explicit nominal stem"):
            decode(HEADER+"rex\tthird_m\t\t\t\t\t\tre\n","biennio-test")
    def test_roundtrip_real_lot(self):
        path=ROOT/"data/b070/lot-a.json"
        source=json.loads(path.read_text())
        text=encode(source)
        self.assertEqual(decode(text,"biennio-b070a"),source)
        self.assertLess(len(text.encode()),path.stat().st_size)
if __name__=="__main__":unittest.main()
