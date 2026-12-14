"""Measure candidate draft guards against B130, without editing the product or exporting any text."""
import argparse, collections, hashlib, json, re, sqlite3, sys, xml.etree.ElementTree as ET
from pathlib import Path

BASE='681b6646053c7d9c2bc17864736b15ccf9d9388f67f7ef839d7ef9f97084796d'
TEI='421782f2b444f2705077745e7b0455314bb0ebaee3d66acf0110f88e4b5a121c'
RULES=('length_flag','short_source','short_and_repeated','short_and_technical','short_and_repeated_technical')
def file_hash(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def hash_text(t):return hashlib.sha256(t.encode()).hexdigest()
def open_ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
def candidate(flags,source_chars,output_count,technical):
 if 'LENGTH_OUTLIER' not in flags.split(','):return set()
 have={'length_flag'}
 if source_chars is not None and 1<=source_chars<=2:
  have.add('short_source')
  if technical:have.add('short_and_technical')
  if output_count>=2:
   have.add('short_and_repeated')
   if technical:have.add('short_and_repeated_technical')
 return have
def resolve_lengths(src,pipeline,look):
 sys.path.insert(0,str(pipeline.resolve()))
 from b074_translation import senses,tag
 wanted=collections.defaultdict(dict)
 for loc,h in look:
  _,idx,sub=loc.split('/',2)
  wanted[int(idx)].setdefault(sub,set()).add(h)
 lengths={}
 i=0
 for _,el in ET.iterparse(src,events=('end',)):
  if tag(el) not in ('entry','entryFree'):continue
  i+=1
  if i in wanted:
   for sub,glosses in senses(el):
    for text in glosses:
     h=hash_text(text)
     if h in wanted[i].get(sub,set()):
      lengths[(f'entry/{i}/{sub}',h)]=len(text)
  el.clear()
 return lengths
def build_index(rows):
 owners={}
 sc=collections.Counter()
 ec=collections.Counter()
 for i,s,e in rows:
  owners[i]=(s,e)
  sc[s]+=1
  ec[e]+=1
 return owners,sc,ec
def effects(index,ids):
 owners,sc,ec=index
 removed_s=collections.Counter()
 removed_e=collections.Counter()
 for i in ids:
  s,e=owners[i]
  removed_s[s]+=1
  removed_e[e]+=1
 return {'senses':len(removed_s),'entries':len(removed_e),
         'senses_losing_last_italian_gloss':sum(n==sc[s] for s,n in removed_s.items()),
         'entries_losing_last_italian_gloss':sum(n==ec[e] for e,n in removed_e.items())}
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for field in ('baseline','quarantine','tei','pipeline'):ap.add_argument(field,type=Path)
 ap.add_argument('--review-manifest',type=Path,help='Optional local SQLite staging manifest; refuses to overwrite')
 a=ap.parse_args()
 assert file_hash(a.baseline)==BASE and file_hash(a.tei)==TEI
 assert file_hash(a.quarantine)=='748b72763db35b298efefae389f28d27fce7925ba0c634cda29cf0d89d5aee34'
 db=open_ro(a.baseline)
 db.execute('attach database ? as prior',(a.quarantine.resolve().as_uri()+'?mode=ro',))
 technical={i for i, in db.execute("select id from prior.sense_text where lang='x-audit-quarantine'")}
 assert len(technical)==428
 rows=db.execute("""select t.id,t.locator,r.source_hash,r.flags,t.text
 from sense_text t join machine_translation_review r on r.sense_text_id=t.id join source_document d on d.id=t.document_id
 where t.lang='it' and t.text_role='translation' and t.review_status='draft' and d.source_key='perseus-ls'
 and length(trim(t.text))>0
 and instr(',' || r.flags || ',',',LENGTH_OUTLIER,')>0""").fetchall()
 lengths=resolve_lengths(a.tei,a.pipeline,{(loc,h) for _,loc,h,_,_ in rows})
 index=build_index(db.execute("""select t.id,t.sense_id,s.entry_id from sense_text t join sense s on s.id=t.sense_id
 where t.lang='it' and length(trim(t.text))>0"""))
 tech=re.compile(r'\b[0-9][A-E][0-9]{3}(?:\.[a-z])?\b',re.I)
 freq=collections.Counter()
 for tid,loc,h,flags,t in rows:freq[t]+=1
 groups={r:set() for r in RULES}
 for tid,loc,h,flags,t in rows:
  for rule in candidate(flags,lengths.get((loc,h)),freq[t],len(tech.findall(t))>=3):groups[rule].add(tid)
 assert technical<=groups['short_source']
 assert groups['short_and_technical']==technical
 def summarize(ids):
  text_hashes={hash_text(t) for i,_,_,_,t in rows if i in ids}
  return {'rows':len(ids),'known_anomaly_rows':len(ids&technical),'other_rows_unreviewed':len(ids-technical),
          'distinct_output_hashes':len(text_hashes),**effects(index,ids)}
 report={'baseline_sha256':BASE,'tei_sha256':TEI,'verified_reference_anomalies':len(technical),
  'length_flag_rows':len(rows),'resolved_source_rows':sum((loc,h) in lengths for _,loc,h,_,_ in rows),
  'rule_results':{r:summarize(ids) for r,ids in groups.items()},'exact_prior_selection':summarize(technical),
  'other_short_distinct_outputs':len({hash_text(t) for i,_,_,_,t in rows if i in (groups['short_source']-technical)})}
 if a.review_manifest:
  a.review_manifest.touch(exist_ok=False)
  q=sqlite3.connect(a.review_manifest)
  with q:
   q.execute('create table metadata(baseline_sha256 text primary key, mode text not null)')
   q.execute("insert into metadata values(?,'REVIEW_ONLY')",(BASE,))
   q.execute('create table candidate(row_id integer primary key, source_hash text not null, output_hash text not null, reason text not null)')
   q.executemany("insert into candidate values(?,?,?,?)",((i,h,hash_text(t),'INCIDENT_CONFIRMED' if i in technical else 'NEEDS_EDITORIAL_REVIEW') for i,_,h,_,t in rows if i in groups['short_source']))
  assert q.execute('pragma quick_check').fetchall()==[('ok',)]
  assert q.execute('select count(*) from candidate').fetchone()==(len(groups['short_source']),)
 assert file_hash(a.baseline)==BASE
 print(json.dumps(report,indent=2))
if __name__=='__main__':main()
