import sqlite3
from pathlib import Path
import tempfile
import unittest

from historical import build, key, lookup, markup, records

class SourceLaneTests(unittest.TestCase):
    def test_accents_and_ligature_policy(self):
        self.assertEqual(key(' Amō '), 'amo')
        self.assertEqual(key('MĀLUM'), 'malum')
        self.assertNotEqual(key('æ'), key('ae'))

    def test_extraction_preserves_inline_and_skips_editorial_note(self):
        with tempfile.TemporaryDirectory() as d:
            xml = Path(d) / 'fixture.xml'
            xml.write_text('<text><entryFree id="n1" key="amo1"><orth>amō</orth> to <hi>love</hi>'
                           '<note>hidden</note> deeply.</entryFree></text>')
            self.assertEqual(list(records(xml)), [('n1', 'amo', 'amō to love deeply.', ['amo'])])

    def test_homonyms_escape_headwords_and_keep_empty_search_explicit(self):
        with sqlite3.connect(':memory:') as db:
            db.executescript('''create table entries(id,lemma,source_text); create table keys(key,id);
                insert into entries values('n1','sum','<script>bad</script>'),('n2','sum','another');
                insert into keys values('sum','n1'),('sum','n2');''')
            self.assertEqual(lookup(db, 'sūm'), [('n1','sum'),('n2','sum')])
            self.assertIn('Nessun lemma esatto', markup(db, 'x∉'))
            self.assertIn('Voce non trovata', markup(db, xml_id='n3'))
            self.assertIn('&lt;script&gt;', markup(db, xml_id='n1'))
            self.assertNotIn('<script>', markup(db, xml_id='n1'))
            self.assertIn('CC BY-SA 4.0', markup(db))

    def test_wrong_input_neither_creates_nor_alters_database(self):
        with tempfile.TemporaryDirectory() as d:
            xml, new = (Path(d) / f for f in ('fixture.xml', 'db.sqlite'))
            xml.write_text('<text/>')
            with self.assertRaises(ValueError):
                build(xml, new)
            self.assertFalse(new.exists())
            new.write_bytes(b'preserved')
            with self.assertRaises(ValueError):
                build(xml, new)
            self.assertEqual(new.read_bytes(), b'preserved')
