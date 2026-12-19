#!/usr/bin/env python3
"""B160: local-only extraction of the Perseus lane; no distribution approval."""
import argparse, hashlib, json, re, sqlite3
from pathlib import Path
from collections import Counter
BASES={
 '76ed1dc0d958bd3f6b486d9a82391ce8f6bbfef398b8636a5d32d7cb90c6fe96':'B088',
 '681b6646053c7d9c2bc17864736b15ccf9d9388f67f7ef839d7ef9f97084796d':'B130',
}
SOURCE='421782f2b444f2705077745e7b0455314bb0ebaee3d66acf0110f88e4b5a121c'
BODY='0155e59ac2472fd17d852299548823897a674aa81be8371b534f9693ae7a5b05'
TABLES=('source_document','entry','entry_source','sense','sense_source','sense_text')
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def contaminated(t):
 return bool(re.search(r'unit synonyms for matching user input',t,re.I) or (re.search(r'software.{0,80}appositamente progettato o modificato',t,re.I|re.S) and re.search(r'\b9A004\b',t,re.I)))
def run(src,out):
 digest=sha(src);assert digest in BASES, 'unrecognized input snapshot'
 if out.exists():raise FileExistsError(out)
 with sqlite3.connect(out) as db:
  db.execute('pragma foreign_keys=on');db.execute('attach ? as src',(src.resolve().as_uri()+'?mode=ro',))
  n=lambda q:db.execute(q).fetchone()[0]
  doc=db.execute('select id,sha256,redistribution_status from src.source_document where source_key=?',('perseus-ls',)).fetchall();assert doc==[(1,SOURCE,'pending')],doc
  for t in TABLES:db.execute(db.execute('select sql from src.sqlite_master where name=?',(t,)).fetchone()[0])
  db.execute('insert into source_document select * from src.source_document where id=1')
  # B130 POS enrichment has mixed evidence; omit it rather than relabel as Perseus.
  db.execute("insert into entry(id,lemma,search_key,pos,review_status) select e.id,e.lemma,e.search_key,'unknown','draft' from src.entry e where exists(select 1 from src.entry_source x where x.entry_id=e.id and x.document_id=1)")
  db.execute('insert into entry_source select * from src.entry_source where document_id=1')
  db.execute('insert into sense select s.* from src.sense s join main.entry e on e.id=s.entry_id order by s.id')
  db.execute('insert into sense_source select x.* from src.sense_source x join main.sense s on s.id=x.sense_id where x.document_id=1')
  assert n('select count(*) from entry')==51596 and n('select count(*) from sense')==101992
  assert n('select count(*) from entry_source')==51596 and n('select count(*) from sense_source')==101992
  # Locators must match the entry's source prefix and the exact sense association.
  assert n("select count(*) from main.sense_source x join main.sense s on s.id=x.sense_id join main.entry_source e on e.entry_id=s.entry_id where substr(x.locator,1,length(e.locator)+1)<>e.locator||'/'")==0
  assert all(re.fullmatch(r'entry/[1-9]\d*',r[0]) for r in db.execute('select locator from entry_source'))
  assert all(re.fullmatch(r'entry/[1-9]\d*(?:/sense\[[1-9]\d*\])+',r[0]) for r in db.execute('select locator from sense_source'))
  db.execute('create temp table recovery as select a.sense_id,a.locator,c.italian from src.recovery_association a join src.recovery_candidate c using(hash,kind)')
  db.execute('create index temp.recovery_lookup on recovery(sense_id,locator,italian)')
  counts=Counter();ids=[]
  query="""select t.*,exists(select 1 from src.machine_translation_review m where m.sense_text_id=t.id),exists(select 1 from temp.recovery r where r.sense_id=t.sense_id and r.locator=t.locator and r.italian=t.text) from src.sense_text t join main.sense_source s on s.sense_id=t.sense_id and s.document_id=t.document_id and s.locator=t.locator where t.document_id=1 order by t.id"""
  for r in db.execute(query):
   counts['input']+=1
   assert r[2]=='it' and r[4]=='translation' and r[5]=='draft'
   counts['first_pass' if r[8] else 'recovery_matched' if r[9] else 'untraced']+=1
   if contaminated(r[3]):counts['quarantined']+=1;continue
   if not(r[8] or r[9]):counts['untraced_excluded']+=1;continue
   ids.append(r[:8])
  assert counts['input']==223648 and counts['quarantined']==567
  db.executemany('insert into sense_text values(?,?,?,?,?,?,?,?)',ids)
  db.execute('create index entry_lookup on entry(search_key)');db.execute('create index sense_lookup on sense(entry_id)');db.execute('create index gloss_lookup on sense_text(sense_id)')
  assert n('select count(*) from sense_text')==len(ids)
  assert n('select count(*) from sense_text where review_status<>\'draft\'')==0
  assert n('select count(*) from sense_text t join src.sense_text s on s.id=t.id where t.text is not s.text or t.locator is not s.locator')==0
  assert db.execute('pragma main.quick_check').fetchall()==[('ok',)] and not db.execute('pragma main.foreign_key_check').fetchall()
  assert {r[0] for r in db.execute("select name from main.sqlite_master where type='table'")}==set(TABLES)
  probes={}
  for k in ('amo','rosa','sum','bellum','res','zzzznonexistent'):
   probes[k]=n('select count(*) from entry where search_key='+"'"+k+"'")
  assert all(probes[k]>0 for k in ('amo','rosa','sum','bellum','res')) and probes['zzzznonexistent']==0
  report={'status':'LOCAL_ONLY_PENDING_RIGHTS_AND_EDITORIAL','input':BASES[digest],'input_sha256':digest,'source_sha256':SOURCE,'authorized_body_sha256_reported_b158':BODY,'authorized_xml_rechecked':False,'counts':dict(counts),'entries':51596,'senses':101992,'exported_draft_glosses':len(ids),'senses_without_gloss':n('select count(*) from sense s where not exists(select 1 from sense_text t where t.sense_id=s.id)'),'tables':list(TABLES),'pos':'unknown; external enrichment excluded','probes':probes,'quick_check':'ok','foreign_key_violations':0,'release_ready':False}
 report.update(export_sha256=sha(out),export_bytes=out.stat().st_size)
 return report
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('output',type=Path);p.add_argument('report',type=Path);a=p.parse_args();r=run(a.input,a.output);a.report.write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
