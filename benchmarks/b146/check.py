import hashlib, json, sqlite3, sys, re
from pathlib import Path
GOLD=[["finestra","fenestra"],["cipolla","cepa"],["pontefice","pontifex"],["tartaruga","testudo"],["fabbro","faber"],["colomba","columba"],["nuvola","nubes"],["sudore","sudor"]]
def inspect(fn):
 p=Path(fn).resolve()
 with p.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
 with sqlite3.connect(p.as_uri()+'?mode=ro', uri=True) as db:
  assert db.execute('pragma quick_check').fetchall()==[('ok',)]
  assert not db.execute('pragma foreign_key_check').fetchone()
  db.create_function('has_word',2, lambda t,q: bool(re.search(r'(?<!\w)'+re.escape(q)+r'(?!\w)',t,re.I)))
  out={}
  for q,a in GOLD:
   rows=db.execute("""select distinct e.lemma from sense_text t join sense s on s.id=t.sense_id join entry e on e.id=s.entry_id
      where t.lang='it' and t.review_status<>'rejected' and t.text_role in ('translation','editorial')
      and lower(t.text) like ? and has_word(t.text,?)""",('%'+q+'%',q))
   hits={r[0].lower() for r in rows};out[q]=[len(hits),a in hits]
  return dict(sha256=digest, quick_check='ok', fk_check='ok', holdout=out,
   docs=db.execute("""select source_key,sha256,redistribution_status,
   (select count(*) from entry_source where document_id=d.id),
   (select count(*) from sense_source where document_id=d.id),
   (select count(*) from sense_text where document_id=d.id),
   (select count(*) from form where document_id=d.id) from source_document d""").fetchall(),
   target_forms=db.execute("select e.lemma, f.analysis_it from form f join entry e on e.id=f.entry_id where f.search_key='discipulis' order by 1,2").fetchall())
b,s=map(inspect,sys.argv[1:])
assert b['sha256']=='681b6646053c7d9c2bc17864736b15ccf9d9388f67f7ef839d7ef9f97084796d'
assert s['sha256']=='d952cbf0d89a439c0891aa7e687e65c75557e975cce7a02fa485bbde2c15e8e6'
assert b['holdout']==s['holdout'] and not b['target_forms'] and len(s['target_forms'])==4
print(json.dumps(dict(baseline=b, staging=s),indent=2,ensure_ascii=False))
