import re,json,argparse,hashlib
from pathlib import Path
from collections import Counter
HEAD=re.compile(r'^(?:[1-9]\.\s+)?[^,.:;]+[,.:;]\s*')
SENSE=re.compile(r'(?<!\w)([1-9]\d?)[)ì](?=\s|[a-z])')
SEP=re.compile(r'\s+-\s*|\n+')
def segment(r):
 raw=r['text_ocr']; m=HEAD.match(raw); start=m.end() if m else 0
 chunks=[]; cursor=start; sense=None
 for delim in SEP.finditer(raw,start):
  if delim.start()>cursor: chunks.append((cursor,delim.start()))
  cursor=delim.end()
 if cursor<len(raw):chunks.append((cursor,len(raw)))
 out=[]
 for a,b in chunks:
  t=raw[a:b]; mark=SENSE.match(t.lstrip()); kind='unclassified'
  if mark:
   sense=mark[1];kind='numbered_sense_candidate'
  elif not out:kind='opening_gloss_candidate'
  elif ',' in t and re.match(r'^\s*[a-zàèéìòù]+(?:\s+[a-zàèéìòù]+){1,8}\s*,',t):kind='phrase_candidate'
  elif re.match(r'^\s*(?:V\.|Vedi\b)',t):kind='cross_reference_candidate'
  elif re.match(r'^\s*[a-z]+\s*[({\[]',t):kind='gloss_with_note_candidate'
  out.append({'start':a,'end':b,'sense_hint':sense,'kind':kind,'text':t})
 return {'lemma':r['lemma_ocr'],'key':r['key'],'page':r['page'],'column':r['column'],'head_confidence':r['head_confidence'],'source_status':r['status'],'source_sha256':hashlib.sha256(raw.encode()).hexdigest(),'raw':raw,'segments':out}
def main():
 p=argparse.ArgumentParser();p.add_argument('--input',required=True);p.add_argument('--out',required=True);a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
 stats=Counter(); pilot={}; keys=set()
 with (out/'segments.jsonl').open('w') as f:
  for line in Path(a.input).open():
   r=segment(json.loads(line));stats['entries']+=1;keys.add(r['key']);stats['segments']+=len(r['segments']);stats['entries_with_numbered_sense']+=any(s['kind']=='numbered_sense_candidate' for s in r['segments'])
   for s in r['segments']:
    assert r['raw'][s['start']:s['end']]==s['text'];stats[s['kind']]+=1
   if r['key'] in ['casa','amore','guerra','acqua','uomo','donna','tempo','terra','vedere','andare']:pilot.setdefault(r['key'],[]).append({'page':r['page'],'segments':len(r['segments']),'kinds':dict(Counter(s['kind'] for s in r['segments']))})
   f.write(json.dumps(r,ensure_ascii=False)+'\n')
 report={**stats,'unique_keys':len(keys),'pilot':pilot,'status':'unreviewed_segmentation_only','automatic_ocr_changes':0};(out/'report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':main()
