"""Trace flagged B130 rows to original translation artifacts and pinned TEI by hashes only."""
import argparse, collections, hashlib, json, sqlite3, sys, xml.etree.ElementTree as ET
from pathlib import Path

def sha(s): return hashlib.sha256(s.encode()).hexdigest()
def file_sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
 a=argparse.ArgumentParser(description=__doc__)
 for field in ('baseline','quarantine','earlier_drafts','tei','pipeline'):a.add_argument(field,type=Path)
 x=a.parse_args()
 assert file_sha(x.baseline)=='681b6646053c7d9c2bc17864736b15ccf9d9388f67f7ef839d7ef9f97084796d'
 assert file_sha(x.earlier_drafts)=='9073626bba3d1d85ba2dee593ae72bc02ce88a5da886c4135731fba6921dec06'
 assert file_sha(x.tei)=='421782f2b444f2705077745e7b0455314bb0ebaee3d66acf0110f88e4b5a121c'
 sys.path.insert(0,str(x.pipeline.resolve()))
 from b074_translation import senses,tag
 db=sqlite3.connect(x.baseline.resolve().as_uri()+'?mode=ro',uri=True)
 for name,f in [('q',x.quarantine),('e',x.earlier_drafts)]:
  db.execute('attach database ? as '+name,(f.resolve().as_uri()+'?mode=ro',))
 rows=db.execute("""select t.locator,t.text,m.source_hash,m.flags,d.source_key,et.italian,et.flags,et.status,
 exists(select 1 from e.association ea where ea.locator=t.locator and ea.source_sha256=m.source_hash)
 from q.sense_text q join main.sense_text t using(id)
 left join main.machine_translation_review m on t.id=m.sense_text_id
 left join main.source_document d on d.id=t.document_id
 left join e.draft et on et.source_sha256=m.source_hash
 where q.lang='x-audit-quarantine' and t.lang='it'""").fetchall()
 assert len(rows)==428 and all(r[4]=='perseus-ls' and r[2] for r in rows)
 locs=collections.defaultdict(dict)
 for loc,out,h,*_ in rows:
  _,idx,path=loc.split('/',2);locs[int(idx)].setdefault(path,set()).add(h)
 matched={}; n=0
 for _,el in ET.iterparse(x.tei,events=('end',)):
  if tag(el) not in ('entry','entryFree'):continue
  n+=1
  if n in locs:
   for path,glosses in senses(el):
    for g in glosses:
     h=sha(g)
     if h in locs[n].get(path,set()):
      assert h not in matched or matched[h]==len(g)
      matched[h]=len(g)
      locs[n][path].remove(h)
  el.clear()
 pending={(i,p,h) for i,paths in locs.items() for p,hs in paths.items() for h in hs}
 groups=collections.Counter((sha(out),h,flags,prior is not None,prior==out,priorflags,status,bool(assoc)) for (loc,out,h,flags,doc,prior,priorflags,status,assoc) in rows)
 print(json.dumps({'rows':len(rows),'distinct_inputs':len({r[2] for r in rows}),'distinct_outputs':len({r[1] for r in rows}),
  'tei_entries':n,'tei_exact_locator_hash_match_rows':sum((int(r[0].split('/')[1]),r[0].split('/',2)[2],r[2]) not in pending for r in rows),
  'draft_match_rows':sum(r[1]==r[5] and r[8] for r in rows),'build_meta_earlier':dict(db.execute('select * from e.metadata')),
  'groups':[{'output_sha256':out,'input_sha256':h,'input_chars':matched.get(h),'count':count,'flags':flags,
   'same_output_earlier':same,'prior_flags':priorflag,'prior_status':status,'present_prior_at_locator':assoc}
   for (out,h,flags,prior,same,priorflag,status,assoc),count in sorted(groups.items())]},indent=2))
if __name__=='__main__':main()
