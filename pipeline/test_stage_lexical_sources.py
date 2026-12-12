import unittest
from stage_lexical_sources import tuples, inserts, key
class StageTests(unittest.TestCase):
    def test_mysql_quotes(self):
        self.assertEqual(list(tuples("('l''amico','a\\'b',NULL,12),('x','y','z',-1)")),
                         [["l'amico","a'b",None,"12"],["x","y","z","-1"]])
    def test_multirow(self):
        self.assertEqual(list(inserts("INSERT INTO \x60x\x60 VALUES ('a','b'),('c','d');","x",2)),[["a","b"],["c","d"]])
    def test_no_expressions(self):
        with self.assertRaises(ValueError):list(tuples("('a',random())"))
    def test_no_sql_tail(self):
        with self.assertRaises(ValueError):list(tuples("('a'); DROP TABLE x"))
    def test_bad_arity(self):
        with self.assertRaises(ValueError):list(inserts("INSERT INTO x VALUES ('a');","x",2))
    def test_normalization(self):
        self.assertEqual(key("Jūs"),"ius")
if __name__=="__main__":unittest.main()
