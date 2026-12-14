#!/usr/bin/env python3
"""Conservative OCR suggestion audit; never modifies original text."""
import argparse,sqlite3,zipfile,xml.etree.ElementTree as ET,re,json,unicodedata
from pathlib import Path
from collections import Counter

def key(s):
 return ''.join(c for c in unicodedata.normalize('NFD',s.lower()) if not unicodedata.combining(c)).replace('v','u').replace('j','i')
RULES=[('0','o'),('1','l'),('1','i'),('rn','m'),('m','rn'),('cl','d'),('d','cl'),('li','h'),('h','li')]
def alternatives(w):
 for old,new in RULES:
  for m in re.finditer(old,w): yield w[:m.start()]+new+w[m.end():]
def main():
 p=argparse.ArgumentParser();p.add_argument('--db',required=True);p.add_argument('--zip',required=True);p.add_argument('--heads',required=True);p.add_argument('--out',required=True);a=p.parse_args()
 out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
 with sqlite3.connect(a.db) as db:
  vocab={key(r[0]) for q in ['select search_key from entry','select distinct search_key from morphology_form'] for r in db.execute(q) if r[0] and re.fullmatch('[a-zA-Z]+',r[0])}
 italian={key(json.loads(l)['key']) for l in Path(a.heads).open()}
 # Anchors are only heuristic: Italian inflections may overlap Latin.
 latin_only=vocab-italian; anchors={w for w in latin_only if len(w)>=4}
 stats=Counter(); pages=0
 with zipfile.ZipFile(a.zip) as z, z.open('dizionarioitalia00calo_djvu.xml') as f, (out/'suggestions.jsonl').open('w') as dest:
  for _,obj in ET.iterparse(f,events=('end',)):
   if obj.tag!='OBJECT':continue
   pages+=1
   if pages>12:
    for line in obj.findall('.//LINE'):
     words=line.findall('WORD'); raw=[(w.text or '').strip(' .,;:!?()[]{}«»') for w in words]; norm=[key(w) for w in raw]
     for i,(w,k) in enumerate(zip(words,norm)):
      stats['tokens']+=1
      conf=int(w.get('x-confidence','0'))
      if conf>40 or not re.fullmatch('[a-z01]{4,24}',k) or k in vocab or k in italian:continue
      stats['low_confidence_unknown']+=1
      if not any(t in anchors for t in norm[max(0,i-2):i]) or not any(t in anchors for t in norm[i+1:i+3]):continue
      stats['context_eligible']+=1
      choices=sorted(set(alternatives(k))&latin_only)
      if len(choices)!=1:
       stats['ambiguous_or_no_candidate']+=1;continue
      stats['unique_suggestions']+=1
      dest.write(json.dumps({'page':pages,'coordinates':w.get('coords'),'original':raw[i],'candidate_normalized':choices[0],'confidence':conf,'context':' '.join(raw[max(0,i-2):i+3]),'status':'unreviewed_suggestion'},ensure_ascii=False)+'\n')
   obj.clear()
 report={'pages':pages,'latin_normalized_vocabulary':len(vocab),'italian_head_keys':len(italian),**stats,'applied_corrections':0,'status':'candidate_only_no_accuracy_claim'}
 (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
