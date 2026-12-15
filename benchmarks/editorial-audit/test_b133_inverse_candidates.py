import unittest
from b133_inverse_candidates import inverse_candidates
class TestInverse(unittest.TestCase):
    def test_inset_and_comma_excludes_capitalized_body(self):
        def row(i,x,w):return dict(top=.21+i*.016,line=i,x=x,words=w)
        ordinary=[row(i,.07,['Corpus,','alii']) for i in range(20)]
        heads=[row(i+20,.09,w) for i,w in enumerate([['Albero,','arbor;'],['Barca',',','navis.'],['Casa','e','Dimora,','domus.'],['Frase','senza','virgola']])]
        self.assertEqual(inverse_candidates({'L':ordinary+heads,'R':[]}),[('L',20),('L',21),('L',22)])
if __name__=='__main__':unittest.main()
