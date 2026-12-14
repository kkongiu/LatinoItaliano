"""Read-only reproduction of B130 reverse search, with a mandatory archived-oracle parity check."""
import argparse, collections, hashlib, json, re, sqlite3
from pathlib import Path
LAT=str.maketrans({ch:k for k,v in {'a':'āăáàâäãå','e':'ēĕéèêë','i':'īĭíìîïj','o':'ōŏóòôöõ','u':'ūŭúùûüv','y':'ȳýÿ'}.items() for ch in v})
SQL="""select e.id,e.lemma,e.pos,t.id,t.text from entry e join sense s on s.entry_id=e.id
 join sense_text t on t.sense_id=s.id where t.lang='it' and instr(lower(t.text),?)>0"""
def latin(s):return re.sub(r'[\u0300-\u036f]','',s.strip().lower()).translate(LAT)
def norm(s):return ' '.join(s.lower().split())
def clean(s):return re.sub(r'^[\s“"«]+|[\s”"».,;:]+$','',norm(s))
def tier(q,text):
 t=norm(text)
 if not re.search(r'[a-zàèéìòóù]',q) or not re.search(r'(^|[^a-zàèéìòóù])'+re.escape(q)+r'(?=$|[^a-zàèéìòóù])',t):return None
 if clean(t)==q:return 0
 for part in re.split(r'[,;/\n]',t):
  g=clean(part)
  if g==q:return 0
  b=re.sub(r"^(?:il |lo |la |i |gli |le |un |uno |una |l'|un')",'',g,count=1)
  if b==q or (b.startswith(q+' ') and len(b.split(' '))<=3 and not re.search(r'\b(?:che|per|con|in|di|da|a|del|della)\b',b[len(q):],re.ASCII)):return 1
 return 2
def replay(db,q):
 rows=db.execute(SQL,(q.strip().lower(),)).fetchall();hits={}
 for i,l,p,tid,t in rows:
  rank=tier(norm(q),t)
  if rank not in (0,1):continue
  if i not in hits or hits[i][0]>rank:hits[i]=(rank,l,p,i)
 h=sorted(hits.values(),key=lambda x:(x[0],x[1].encode('utf-16-be'),x[3]))
 return {'old_count':len({r[0] for r in rows}),'count':len(h),'unknown':sum(x[2]=='unknown' for x in h),
 'top':[{'lemma':x[1],'tier':x[0]} for x in h[:10]],'lemmas':list(dict.fromkeys(latin(x[1]) for x in h)),'ordered_ids':[x[3] for x in h],
 'full_ranks':[(x[3],x[0]) for x in h]}
def open_ro(path):return sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for name in ('baseline','quarantine','oracle'):ap.add_argument(name,type=Path)
 ap.add_argument("--expected-quarantined",type=int,default=428)
 a=ap.parse_args()
 assert digest(a.baseline)=='681b6646053c7d9c2bc17864736b15ccf9d9388f67f7ef839d7ef9f97084796d'
 o=json.loads(a.oracle.read_text()); cases=[x for x in o if x['reverse']];assert len(o)==298 and len(cases)==198
 conA=open_ro(a.baseline);conB=open_ro(a.quarantine)
 assert conB.execute("select count(*) from sense_text where lang='x-audit-quarantine'").fetchone()==(a.expected_quarantined,)
 keys=('old_count','count','unknown','top','lemmas')
 diffs=collections.Counter(); examples=[]; matches=0; mismatches=[]
 for expected in cases:
  q=expected['query']; base=replay(conA,q); trial=replay(conB,q)
  failed=[k for k in keys if base[k]!=expected[k]]
  if failed:mismatches.append({'query':q,'fields':failed})
  else:matches+=1
  changed=[k for k in (*keys,'ordered_ids','full_ranks') if base[k]!=trial[k]]
  if changed:
   diffs.update(changed);examples.append({'query':q,'changed':changed,**({'candidate_counts':[base['old_count'],trial['old_count']]} if 'old_count'in changed else {})})
  diffs['total_old_hits_baseline']+=base['old_count'];diffs['total_old_hits_trial']+=trial['old_count']
  diffs['total_ranked_hits_baseline']+=base['count'];diffs['total_ranked_hits_trial']+=trial['count']
 assert matches==len(cases),mismatches
 print(json.dumps({'oracle':{'cases':len(cases),'exact':matches,'fields':keys,'sha256':digest(a.oracle)},'quarantine_sha256':digest(a.quarantine),'differences':dict(diffs),'changed_queries':examples},indent=2,ensure_ascii=False))
if __name__=='__main__':main()
