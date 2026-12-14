import argparse,sqlite3,json,re,unicodedata
from collections import defaultdict,Counter
from pathlib import Path
def key(s):return ''.join(c for c in unicodedata.normalize('NFD',s.lower()) if not unicodedata.combining(c)).replace('v','u').replace('j','i')
def run(dbfile,source,out):
 db=sqlite3.connect(dbfile); lex=defaultdict(list)
 for eid,lemma,k in db.execute('select id,lemma,search_key from entry where id not in (select entry_id from app_morphology_entry)'):
  if re.fullmatch('[a-z]+',key(k)):lex[key(k)].append(eid)
 stats=Counter(); index=defaultdict(dict)
 for line in open(source):
  row=json.loads(line); stats['entries']+=1; q=row['key']; phase=True
  for seg in row['segments']:
   t=re.sub(r'(?<=\w)-\s+(?=\w)','',seg['text']).strip(); kind=seg['kind']
   if kind in ('phrase_candidate','cross_reference_candidate'):phase=False;continue
   if kind=='numbered_sense_candidate':phase=True
   if not phase:continue
   t=re.sub(r'^\s*[1-9]\d?[)ì]\s*','',t)
   for fragment in t.split(';'):
    head=re.split(r'[({\[]',fragment,maxsplit=1)[0].strip(' .,:')
    m=re.fullmatch(r'([A-Za-zÀ-ž]+)(?:\s*,\s*[A-Za-zÀ-ž]+(?:\s*,\s*[mfn]\.?)?)?',head)
    if not m:continue
    w=m[1];k=key(w)
    if k not in lex or len(k)<2 or k==key(q):continue
    if k not in index[q]:index[q][k]={'lemma_ocr':w,'key':k,'entry_ids':lex[k],'page':row['page'],'offset':[seg['start'],seg['end']],'status':'unreviewed_exact_lexical_candidate'}
    stats['matched_fragments']+=1
 result={q:list(v.values()) for q,v in index.items()}; report={**stats,'keys_with_candidates':len(result),'distinct_pairs':sum(map(len,result.values())),'ambiguous_pairs':sum(len(v['entry_ids'])>1 for vs in result.values() for v in vs),'status':'unreviewed_not_for_release'}
 out=Path(out);out.mkdir(parents=True,exist_ok=True);(out/'index.json').write_text(json.dumps(result,ensure_ascii=False));(out/'report.json').write_text(json.dumps(report,indent=2)); print(report)
 for q in ['casa','amore','guerra','acqua','uomo','donna','tempo','terra','vedere','andare']: print(q,[v['key'] for v in result.get(q,[])][:25])
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--db',required=True);p.add_argument('--source',required=True);p.add_argument('--out',required=True);a=p.parse_args();run(a.db,a.source,a.out)
