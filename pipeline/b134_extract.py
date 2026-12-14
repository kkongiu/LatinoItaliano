#!/usr/bin/env python3
import argparse,zipfile,xml.etree.ElementTree as ET,re,json,statistics,unicodedata
from collections import Counter
from pathlib import Path

def key(s):return ''.join(c for c in unicodedata.normalize('NFD',s.lower()) if not unicodedata.combining(c))
def extract(stream):
    page=0; candidates=[]; current=None
    for _,obj in ET.iterparse(stream,events=('end',)):
        if obj.tag!='OBJECT':continue
        page+=1
        if page>12:
            for colno,col in enumerate(obj.findall('.//PAGECOLUMN'),1):
                for para in col.findall('.//PARAGRAPH'):
                    words=para.findall('.//WORD')
                    if not words:continue
                    lines=[' '.join((w.text or '').strip() for w in line.findall('WORD')) for line in para.findall('LINE')]
                    text=' '.join(lines).strip()
                    if not text:continue
                    m=re.match(r'^(?:[1-9]\.\s+)?([A-ZÀÈÉÌÒÙ][a-zàèéìòù]{1,35})\s*[,.:;]\s*(\S.*)',text)
                    if m and len(words)>=3:
                        if current:candidates.append(current)
                        current={'lemma_ocr':m[1],'key':key(m[1]),'page':page,'column':colno,'text_ocr':text,'head_confidence':int(words[0].get('x-confidence','0')),'status':'unreviewed_candidate'}
                    elif current:current['text_ocr']+='\n'+text
        obj.clear()
    if current:candidates.append(current)
    # Recover numbered internal heads only between alphabetical neighbours.
    output=[]
    for i,r in enumerate(candidates):
        upper=candidates[i+1]['key'] if i+1<len(candidates) else 'zzzz'
        original=r['text_ocr']; hits=[]
        for m in re.finditer(r'(?<=[.!?])\s+([A-ZÀÈÉÌÒÙ][a-zàèéìòù]{1,35}),\s+(?=[1-9]\))',original):
            k=key(m[1])
            if r['key']<k<upper:hits.append((m,k))
        start=0; row=r
        for m,k in hits:
            if k<=row['key']:continue
            row['text_ocr']=original[start:m.start(1)]
            output.append(row.copy())
            row={**r,'lemma_ocr':m[1],'key':k,'head_confidence':0,'status':'internal_head_candidate','page_precision':'parent_entry_page'}
            start=m.start(1)
        if hits and start:row['text_ocr']=original[start:]
        output.append(row)
    return output,page

def main():
    p=argparse.ArgumentParser();p.add_argument('--zip',required=True);p.add_argument('--out',required=True);a=p.parse_args()
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(a.zip) as z:
        n=next(n for n in z.namelist() if n.endswith('dizionarioitalia00calo_djvu.xml'))
        with z.open(n) as f: rows,pages=extract(f)
    counts=Counter(r['key'] for r in rows)
    for i,r in enumerate(rows):
        prev=rows[i-1]['key'] if i else ''; nxt=rows[i+1]['key'] if i+1<len(rows) else 'zzzz'
        r['alphabetical_local']=prev<=r['key']<=nxt
    report={'pages':pages,'candidates':len(rows),'unique_keys':len(counts),'local_order_consistent':sum(r['alphabetical_local'] for r in rows),'median_head_confidence':statistics.median(r['head_confidence'] for r in rows),'pilot':{k:[{'page':r['page'],'head_confidence':r['head_confidence'],'alphabetical_local':r['alphabetical_local']} for r in rows if r['key']==k] for k in ['casa','amore','guerra','acqua','uomo','donna','tempo','terra','vedere','andare']},'status':'unreviewed_extraction_not_release'}
    (out/'candidates.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows));(out/'report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':main()
