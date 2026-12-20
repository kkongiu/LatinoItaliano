import json,sys,hashlib,unicodedata,re
from pathlib import Path
from reverse_replay import replay,open_ro
root=Path(sys.argv[1])
load=lambda name:json.loads((root/(name+'.json')).read_text())
fixture=load('fixture')
assert hashlib.sha256((root/'fixture.json').read_bytes()).hexdigest()=='78d43e2596cafe344731248c2c6cdb32bf09cda7ce4b1d22f75c3c8c234a92b8'
for name,sha in {'b130.sqlite':'681b6646053c7d9c2bc17864736b15ccf9d9388f67f7ef839d7ef9f97084796d','beta.json':'a3310edf79289d775ce658df09a62263f8e923426b700e11d94e69099b0464f9','beta.js':'a71a0086cf93d2ca4c7ef1a0d2f2d9ecdbea4dfc0386e6e5f34d98c3d7cb1797'}.items():
 with (root/name).open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==sha,name
norm=lambda s:''.join(c for c in unicodedata.normalize('NFD',s.lower()) if unicodedata.category(c)!='Mn').translate(str.maketrans('jv','iu'))
prior={row['query'] for name in ['prior-holdout','prior-queries'] for row in load(name)}
holdout=fixture['holdout']; overlap=sorted(set(holdout)&prior)
db=open_ro(root/'b130.sqlite')
dbkeys={norm(l) for (l,) in db.execute('select lemma from entry')}
betakeys={norm(row[0]) for row in load('beta').values()}
b=load('results-beta')
def stats(ordered,keys,expect):
 rank=next((i for i,l in enumerate(ordered,1) if norm(l) in expect),None)
 return {'rank':rank,'status':('ranked' if rank is not None else 'present_not_retrieved' if keys&expect else 'targets_absent'),'count':len(ordered)}
groups={'new':{},'prior_overlap':{},'dev':{}}
for q,targets in (holdout|fixture['dev']).items():
 exp={norm(l) for l in targets}
 row=replay(db,q)
 stable=[norm(l) for (l,) in (db.execute('select lemma from entry where id=?',(i,)).fetchone() for i in row['ordered_ids'])]
 group='dev' if q in fixture['dev'] else 'prior_overlap' if q in overlap else 'new'
 groups[group][q]={'stable_replay':stats(stable,dbkeys,exp),'beta':stats(b['base'][q],betakeys,exp),'beta_trial':stats(b['variant'][q],betakeys,exp)}
def agg(data,key):
 rows=[x[key] for x in data.values()]
 return {**{f'top{k}':sum(x['rank'] is not None and x['rank']<=k for x in rows) for k in (1,5,60)},'absent':sum(x['status']=='targets_absent' for x in rows),'unretrieved':sum(x['status']=='present_not_retrieved' for x in rows)}
print(json.dumps({'overlap':overlap,'summary':{group:{k:agg(groupdata,k) for k in ('stable_replay','beta','beta_trial')} for group,groupdata in groups.items()},'probes':groups},ensure_ascii=False,indent=2))
