import io, unittest
from b133_headword_check import access_map, inspect, normalized

class Example(unittest.TestCase):
    def test_normalization(self):
        self.assertEqual(normalized('  Măcĕdō, '),'macedo')
        self.assertNotEqual(normalized('jūs'),normalized('ius'))
    def test_synthetic_header_and_line_starts_stay_separate(self):
        xml=b'''<ROOT><OBJECT usemap="fixture_0142.djvu" width="1000" height="1000">
        <LINE><WORD coords="35,36,95,20">123</WORD><WORD coords="850,36,900,20">124</WORD></LINE>
        <LINE><WORD coords="70,88,150,71">Alfa, </WORD><WORD coords="170,88,230,71">Beta</WORD></LINE>
        <LINE><WORD coords="620,188,730,160">Gamma</WORD></LINE>
        <LINE><WORD coords="620,780,730,760">Delta</WORD></LINE>
        </OBJECT></ROOT>'''
        class Archive:
            def open(self,_): return io.BytesIO(xml)
        found=dict(inspect(Archive(),'fixture',{142}))
        self.assertEqual(found[142],({'L':{123},'R':{124}},{'L':[(1,'alfa')],'R':[(2,'gamma')]}))
        self.assertFalse(dict(inspect(Archive(),'fixture',{141})))
    def test_bookreader_index_skips_excluded_leaves(self):
        class Archive:
            def read(self,_):
                return b"""<root><pageData>
                  <page leafNum="0"><addToAccessFormats>false</addToAccessFormats></page>
                  <page leafNum="1"><addToAccessFormats>true</addToAccessFormats><cropBox><w>50</w><h>60</h></cropBox></page>
                  <page leafNum="2"><addToAccessFormats>false</addToAccessFormats></page>
                  <page leafNum="3"><addToAccessFormats>true</addToAccessFormats><cropBox><w>70</w><h>80</h></cropBox></page>
                </pageData></root>"""
        self.assertEqual(access_map(Archive(),'fixture'),[(1,50,60),(3,70,80)])
if __name__=='__main__':unittest.main()
