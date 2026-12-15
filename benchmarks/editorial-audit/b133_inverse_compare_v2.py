"""Score frozen visual full-column labels against the unmodified B133 candidate."""
import argparse, json, zipfile
from pathlib import Path
from b133_boundary_baseline import propose
from b133_frozen_alignment import PIN, access_map, loading, sha
from b133_inverse_candidates import inverse_candidates
from b133_inverse_candidates_v2 import inverse_candidates_v2
from b133_layout_headers import prepare

def align(rows, centers):
    aligned=[]
    for y in centers:
        near=[r['line'] for r in rows if abs(r['center']-y)<=.006]
        aligned.append(near[0] if len(near)==1 else None)
    mapped=[r for r in aligned if r is not None]
    if len(set(mapped))!=len(mapped):
        raise ValueError('duplicate alignment')
    return aligned

def evaluate(pred, aligned, rows):
    pos={r['line']:i for i,r in enumerate(sorted(rows,key=lambda r:r['center']))}
    detected=set(pred)
    reference=set(aligned)-{None}
    spans=sum(a is not None and b is not None and a in detected and b in detected
              and not any(pos[a]<pos[p]<pos[b] for p in detected)
              for a,b in zip(aligned,aligned[1:]))
    return dict(correct=len(detected&reference), extras=len(detected-reference),
                predicted=len(detected), internal_spans=spans)

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('source',type=Path);a.add_argument('annotations',type=Path)
    p=a.parse_args()
    if sha(p.source)!=PIN: raise ValueError('unexpected source')
    gold=json.loads(p.annotations.read_text()); ed=gold['edition']
    with zipfile.ZipFile(p.source) as z:
        mapping=access_map(z,ed)
        scans=[]
        for c in gold['columns']:
            leaf,w,h=mapping[c['page']]
            if [w,h]!=c['dimensions']: raise ValueError('image dimensions mismatch')
            scans.append(dict(edition=ed,bookreader_page=c['page'],djvu_leaf=leaf,dimensions=[w,h]))
        pages=loading(z,{'scans':list({s['bookreader_page']:s for s in scans}.values())})
    result=[]
    for col in gold['columns']:
        n,s=col['page'],col['column']; rows=pages[ed,n][s]
        aligned=align(rows,[y/col['dimensions'][1] for y in col['centers_px']])
        cleaned,_=prepare(pages[ed,n])
        old=propose({k:[r for r in a if r['top']>=.065] for k,a in pages[ed,n].items()},min_top=0)
        new=inverse_candidates(cleaned)
        v2=inverse_candidates_v2(cleaned)
        row=dict(page=n,column=s,starts=len(aligned),unmapped=aligned.count(None),
                 numbered=len(col['numbered_start_indexes']),span_total=len(aligned)-1,
                 baseline=evaluate([i for k,i in old if k==s],aligned,rows),
                 inverse=evaluate([i for k,i in new if k==s],aligned,rows),
                 inverse_v2=evaluate([i for k,i in v2 if k==s],aligned,rows))
        if not row['unmapped']:
            row['missed_indexes']=[i for i,v in enumerate(aligned) if (s,v) not in new]
        result.append(row)
    print(json.dumps({'gold_sha256':sha(p.annotations),'results':result},indent=2))
if __name__=='__main__':main()
