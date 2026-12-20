"""Generate a local-only UI candidate from the exact published beta inputs."""
import hashlib,json,re,sys
from pathlib import Path
src,voc,mapping,out=map(Path,sys.argv[1:])
def pin(path,sha):
 raw=path.read_bytes()
 if hashlib.sha256(raw).hexdigest()!=sha: raise ValueError(f'Unexpected file: {path.name}')
 return raw
js=pin(src,'a71a0086cf93d2ca4c7ef1a0d2f2d9ecdbea4dfc0386e6e5f34d98c3d7cb1797').decode()
data=json.loads(pin(voc,'a3310edf79289d775ce658df09a62263f8e923426b700e11d94e69099b0464f9'))
rows=json.loads(mapping.read_bytes());by={}
if not isinstance(rows,list):raise ValueError('Expected alias list')
for o in rows:
 if not isinstance(o,dict) or set(o)!={'query','id','lemma','sense','label'} or not all(isinstance(v,str) and v for v in o.values()):raise ValueError('Invalid alias row')
 q,i,l,s,n=(o[k] for k in ('query','id','lemma','sense','label'))
 if not re.fullmatch('[a-z]{3,40}',q) or not re.fullmatch('[0-9]+',i) or not n.strip() or len(n)>90:raise ValueError('Invalid alias')
 row=data.get(i)
 if not row or row[0]!=l or s not in row[2]:raise ValueError('Alias target or sense not found')
 if i in by.setdefault(q,{}):raise ValueError('Duplicate alias')
 by[q][i]=n
def once(a,b):
 global js
 if js.count(a)!=1:raise ValueError('Unexpected B168 source')
 js=js.replace(a,b)
once('const cache=', 'const senseAliases='+json.dumps(by,ensure_ascii=False,sort_keys=True,separators=(',',':'))+';\nconst aliasFor=(word,id)=>own(own(senseAliases,word)??{},id);\nconst cache=')
once("?4:word.length>2","?4:aliasFor(word,x.id)?3:word.length>2")
once('for(const [,x] of found.slice(0,60))res.append(card(x.r));','for(const [weight,x] of found.slice(0,60)){const node=card(x.r);if(!onlyNew&&word&&dir==="it"&&weight===3)node.append(el("p","Rinvio: "+aliasFor(word,x.id),"meta"));res.append(node)}')
with out.open('x') as f:f.write(js)
