import hashlib, re, sys
from pathlib import Path
pins=('421782f2b444f2705077745e7b0455314bb0ebaee3d66acf0110f88e4b5a121c','3a5847257eca38dcf8ac334efd7b6e7e26f537a28a2949e208774b862bd8542c')
body_pin='0155e59ac2472fd17d852299548823897a674aa81be8371b534f9693ae7a5b05'
def read(p,pin):
 data=Path(p).read_bytes()
 if hashlib.sha256(data).hexdigest()!=pin: raise ValueError('unexpected source SHA-256')
 end=re.search(rb'<text(?:\s|>)',data).start()
 availability=re.search(rb'<availability[^>]*>.*?</availability>',data[:end],re.S).group()
 return availability,data[end:]
legacy,old=read(sys.argv[1],pins[0]); authorized,new=read(sys.argv[2],pins[1])
if b'express permission' not in legacy or b'creativecommons.org/licenses/by-sa/4.0/' not in authorized: raise ValueError('unexpected license declaration')
if old!=new or hashlib.sha256(new).hexdigest()!=body_pin: raise ValueError('lexical bytes changed')
print('BODIES_IDENTICAL sha256='+body_pin)
