import tempfile
import unittest
from pathlib import Path
from b071_inventory import candidate, lila_inventory, ls_inventory, compare, hashes

class InventoryTests(unittest.TestCase):
    def test_normalization(self):
        self.assertEqual(candidate("Jūvenis"), "iuuenis")
        self.assertIsNone(candidate("in situ"))
        self.assertIsNone(candidate("res2"))

    def test_lila(self):
        ttl = """@prefix l: <http://lila-erc.eu/ontologies/lila/> .
@prefix r: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix o: <http://www.w3.org/ns/lemon/ontolex#> .
@prefix id: <http://lila-erc.eu/data/id/lemma/> .
@prefix h: <http://lila-erc.eu/data/id/hypolemma/> .
id:a a l:Lemma ; r:label "rēs" ; l:hasPOS l:noun ; o:writtenRep "res", "rexs" .
id:b a l:Lemma ; r:label "res" ; l:hasPOS l:noun .
id:c a l:Lemma ; r:label "Roma" ; l:hasPOS l:proper_noun .
h:a a l:Hypolemma ; r:label "rei" .
id:d a l:Lemma ; r:label "ignis" .
"""
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.ttl";p.write_text(ttl)
            all_keys, common, stats=lila_inventory(p)
        self.assertEqual(all_keys, {"res","roma","ignis"})
        self.assertEqual(common, {"res"})
        self.assertEqual(stats["typed_lemma_identities"],4)
        self.assertEqual(stats["keys_with_multiple_identities"],1)
        self.assertEqual(stats["written_representation_only_keys"],1)
        self.assertEqual(stats["identities_without_pos"],1)

    def test_ls(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.xml"
            p.write_text('<TEI><entry key="rēs1"><sense><cit/></sense></entry><entry key="res2"/><entry key="in situ"/></TEI>')
            keys,counts=ls_inventory(p)
            self.assertEqual(hashes(p)["bytes"],p.stat().st_size)
        self.assertEqual(keys,{"res"})
        self.assertEqual(counts["entries"],3)
        self.assertEqual(counts["sense"],1)
        self.assertEqual(counts["excluded_non_single_word_or_missing_headword"],1)

    def test_comparison(self):
        r=compare({"res"},{"res","amo","Roma"},{"res","amo"},{"amo","fero"})
        self.assertEqual(r["union_with_original_candidate_keys"],3)
        self.assertEqual(r["new_candidates_supported_by_both_sources"],1)
        self.assertEqual(r["new_italian_entries_generated"],0)

if __name__=="__main__":
    unittest.main()
