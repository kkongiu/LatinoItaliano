"""Experimental, geometry-gated running-heading removal for B133 DjVu rows."""
import argparse, json, statistics, zipfile
from pathlib import Path
from b133_boundary_baseline import propose, score
from b133_inverse_candidates import inverse_candidates
from b133_frozen_alignment import PIN, loading, sha

def infer_cut(rows):
    ordered=sorted(rows,key=lambda r:(r['top'],r['line']))
    body=[r['top'] for r in ordered if .22<=r['top']<=.70]
    if len(body)<12: return None
    gaps=[b-a for a,b in zip(body,body[1:]) if b-a>.004]
    if not gaps: return None
    pitch=statistics.median(gaps)
    for i,r in enumerate(ordered[1:4],1):
        header=ordered[:i]
        gap=r['top']-header[-1]['top']
        if (header[0]['top']<=.051 and header[-1]['top']-header[0]['top']<=.009
            and .033<=r['top']<=.08 and 1.33*pitch<=gap<=3.3*pitch
            and all(len(h['words'])<=4 for h in header)
            and len(r['words'])>=3):
            return r['top']
    return None

def prepare(cols):
    cuts={s:infer_cut(rows) for s,rows in cols.items()}
    agreed=all(v is not None for v in cuts.values()) and abs(cuts['L']-cuts['R'])<=.012
    return {s:[r for r in rows if r['top']>=(cuts[s] if agreed else .065)] for s,rows in cols.items()}, agreed

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('source',type=Path);a.add_argument('pages',type=Path)
    a.add_argument('--baseline',action='store_true'); a.add_argument('--score',type=Path)
    a.add_argument('--selection',type=Path); a.add_argument('--inverse',action='store_true')
    p=a.parse_args()
    if sha(p.source)!=PIN:raise ValueError('unexpected OCR input')
    m=json.loads(p.pages.read_text())
    with zipfile.ZipFile(p.source) as z: pages=loading(z,m if isinstance(m,dict) else {'scans':m})
    pred={}; audit=[]
    for (ed,n),rows in sorted(pages.items()):
        corrected,agreed=prepare(rows)
        old={s:[r for r in rs if r['top']>=.065] for s,rs in rows.items()}
        new=old if p.baseline else corrected
        pred[f'{ed}/{n}']=(inverse_candidates(new) if p.inverse and ed=='dizionarioitalia00calo' else propose(new,min_top=0))
        audit.append(dict(edition=ed,page=n,agreed=agreed,
            newly_included={s:sorted({r['line'] for r in corrected[s]}-{r['line'] for r in old[s]}) for s in rows},
            top_excluded={s:sorted({r['line'] for r in rows[s] if r['top']<.08}-{r['line'] for r in corrected[s]}) for s in rows}))
    out={'baseline':p.baseline,'inverse':p.inverse,'audit':audit,'predictions':pred}
    if p.score:
        if not p.selection:raise ValueError('missing frozen selection')
        out['score']=score(pred,json.loads(p.score.read_text()),json.loads(p.selection.read_text()))
    print(json.dumps(out,indent=2))
if __name__=='__main__':main()
