import tempfile,unittest
from pathlib import Path
from lexical_factory import latin_tokens,plan
class FactoryTest(unittest.TestCase):
    def test_token_boundaries_and_inline(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"test.xml"
            p.write_text("<TEI><text><body><p>Gallia</p><p>est <hi>om</hi>nis <note>ignore</note> divisa <choice><orig>V</orig><reg>u</reg></choice></p></body></text></TEI>")
            self.assertEqual(list(latin_tokens(p,99)),["gallia","est","omnis","diuisa","u"])
    def test_rank_is_not_approval(self):
        h={"rosa":["a"],"sum":["b"]}
        r=plan({"a":["rosa","rosae","rosaque","ignotum","ignotum","x"],"b":["ignotum"]},h,{"rosae"})
        self.assertEqual(r["tokens"],7)
        self.assertEqual(r["exact"],2)
        self.assertEqual(r["enclitic_candidates"],1)
        self.assertEqual(r["queue"][0]["surface"],"ignotum")
        self.assertEqual(r["queue"][0]["occurrences"],3)
        self.assertEqual(r["queue"][0]["state"],"unreviewed")
        self.assertEqual(r["queue"][-1]["route"],"check_abbreviation_or_numeral")
if __name__=="__main__":unittest.main()
