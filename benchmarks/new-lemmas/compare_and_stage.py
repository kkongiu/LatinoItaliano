from collections import Counter
import hashlib,json,re,shutil,sqlite3,sys,unicodedata
from pathlib import Path
from contextlib import closing

BASE='681b6646053c7d9c2bc17864736b15ccf9d9388f67f7ef839d7ef9f97084796d'
URL='https://morcus.net/work/pliny_the_elder/naturalis_historia/11.28'
# Original Italian paraphrases; locators, not copied source extracts.
ROWS=[
 ('lucavus','sostantivo maschile','Coleottero dalle lunghe mandibole biforcute, spesso identificato con il cervo volante.','Plinio, Naturalis historia 11.28.97','Nominativo ricostruito; lucanus è una variante del passo, non un secondo lemma.'),
 ('Cantharolethrus','nome proprio','Località della Tracia presso Olinto dove, secondo Plinio, alcuni scarabei non sopravvivevano.','Plinio, Naturalis historia 11.28.99','Toponimo attestato; l’identificazione geografica resta aperta.'),
]
def key(t):
 return ''.join(ch for ch in unicodedata.normalize('NFKD',t.lower().strip()) if not unicodedata.combining(ch)).translate(str.maketrans({'j':'i','v':'u','æ':'ae','œ':'oe'}))
def ro(p):
 return sqlite3.connect(Path(p).resolve().as_uri()+'?mode=ro',uri=True)
def digest(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def keys(c,table='entry',canonical=False):
 return Counter((key(k) if canonical else k) for k, in c.execute('SELECT search_key FROM '+table))
def check(c):
 if c.execute('pragma quick_check').fetchall()!=[('ok',)] or c.execute('pragma foreign_key_check').fetchone():raise ValueError('invalid database')
def require(test,reason):
 if not test:raise ValueError(reason)
baseline,draft,output=map(Path,sys.argv[1:])
require(digest(baseline)==BASE,'unexpected B130 SHA')
require(not output.exists() and output.resolve()!=baseline.resolve(),'output exists')
with closing(ro(baseline)) as b, closing(ro(draft)) as d:
 check(b);check(d)
 require(d.execute('SELECT count(*) FROM source_document').fetchone()==(0,),'C32 unexpectedly includes foreign sources')
 stats={}
 for canonical in (False,True):
  a,n=keys(b,canonical=canonical),keys(d,canonical=canonical)
  forms_b,forms_d=keys(b,'form',canonical),keys(d,'form',canonical)
  stats['canonical' if canonical else 'stored']={'baseline_keys':len(a),'draft_keys':len(n),'draft_identities':sum(n.values()),'new_keys':len(n.keys()-a.keys()),'shared_key_cardinality_shortages':sum(a[k]<n[k] for k in a.keys()&n.keys()),'new_form_keys':len(forms_d.keys()-forms_b.keys())}
 require(stats['stored']['draft_keys']==1000 and stats['stored']['draft_identities']==1025,'unexpected C32 size')
 bkeys=keys(b,canonical=True)
 bkeys.update(key(l) for l, in b.execute('SELECT lemma FROM entry'))
 for l,*_ in ROWS:require(key(l) not in bkeys,'already existing entry')
with output.open('xb') as dst, baseline.open('rb') as src:shutil.copyfileobj(src,dst)
try:
 with closing(sqlite3.connect(output)) as c:
  c.execute('PRAGMA foreign_keys=ON')
  with c:
   c.execute('CREATE TABLE local_only_lexical_pilot(entry_id INTEGER PRIMARY KEY REFERENCES entry(id), locator TEXT, url TEXT, note TEXT)')
   for l,pos,gloss,loc,note in ROWS:
    i=c.execute("INSERT INTO entry(lemma,search_key,pos,review_status) VALUES(?,?,?,'draft')",(l,key(l),pos)).lastrowid
    j=c.execute("INSERT INTO sense(entry_id,sort_order,review_status) VALUES(?,1,'draft')",(i,)).lastrowid
    c.execute("INSERT INTO sense_text(sense_id,lang,text,text_role,review_status) VALUES(?,'it',?,'editorial','draft')",(j,gloss))
    c.execute("INSERT INTO local_only_lexical_pilot VALUES(?,?,?,?)",(i,loc,URL,note))
    require(c.execute('SELECT lemma FROM entry WHERE search_key=?',(key(l),)).fetchall()==[(l,)],'forward lookup')
    require(c.execute("SELECT e.lemma FROM entry e JOIN sense s ON s.entry_id=e.id JOIN sense_text t ON t.sense_id=s.id WHERE t.lang='it' AND instr(lower(t.text),?)>0",(gloss.lower(),)).fetchall()==[(l,)],'reverse lookup')
   check(c)
 require(digest(baseline)==BASE,'input changed')
 print(json.dumps({'comparison':stats,'pilot_lookup_rows':len(ROWS),'pilot_sha256':digest(output),'publishable':False},indent=2))
except BaseException:
 output.unlink()
 raise
