"""OCR-only boundary proposal, then separate scoring against B133 frozen references."""
import argparse,collections,hashlib,json,re,statistics,zipfile
from pathlib import Path
from b133_frozen_alignment import loading,norm,sha,PIN
GRAM=re.compile(r"\b(?:agg|avv|cong|prep|pron|sost|trans|intr|tr|m|f|n|dep|pl|sing|part|inter)\s*\.",re.I)
def propose(cols,min_top=.065):
    result=[]
    for side in ('L','R'):
        body=sorted((r for r in cols[side] if min_top<=r['top']<=.94),key=lambda r:(r['top'],r['line']))
        if not body:continue
        origin=statistics.median(r['x'] for r in body)
        for r in body:
            if abs(r['x']-origin)>.023:continue
            raw=' '.join(r['words'])
            m=re.match(r"^(?:(\d{1,2})[.)]?\s*)?([^\W\d_][^\s,;:.]*)\s*([,.:;])\s*(.+)",raw)
            if not m or not norm(m[2]).isalpha():continue
            numbered,punct,tail=bool(m[1]),m[3],m[4]
            grammar=bool(GRAM.search(tail[:55]))
            inflection=bool(re.match(r"^(?:[^,;]{1,14},\s*){1,2}(?:[1-4]\b|um\b|e\b)",tail,re.I))
            if (punct==',' and (grammar or inflection)) or (numbered and grammar):
                result.append((side,r['line']))
    return result
def predict(z,scan_inventory):
    # Input permits scan identities/dimensions only, never gold coordinates or spelling.
    return {f'{ed}/{n}':propose(col) for (ed,n),col in sorted(loading(z,{'scans':scan_inventory}).items())}
def score(pred,manifest,sel):
    def counts(rows):
        return {k:sum(r[k] is True for r in rows) for k in ('start','end_detected','exact_span','internal_split')}
    rows=[]
    for s in manifest['slots']:
        ed,win,ordinal=s['slot'].split('/')
        start=(s['start'][0],s['start'][1],sel[s['slot']]['start'])
        end=(s['next_head'][0],s['next_head'][1],sel[s['slot']]['next_head'])
        if start[2] is None or end[2] is None:raise ValueError('missing frozen references')
        # Build page-first, left then right, reading order; propose() order within column is Y.
        ps=[(int(k.rsplit('/',1)[1]),side,line) for k in sorted(pred,key=lambda k:int(k.rsplit('/',1)[1])) if k.startswith(ed+'/') and start[0]<=int(k.rsplit('/',1)[1])<=end[0] for side,line in pred[k]]
        # Line IDs alone are not monotonically increasing in all sources. For the
        # exact-span check, starts and ends use consecutive candidate IDs. Mid-body
        # errors are reported only on same-column spans and only where IDs ascend.
        body=any(page==start[0] and side==start[1] and start[2]<line<end[2] for page,side,line in ps) if start[:2]==end[:2] and start[2]<end[2] else None
        rows.append(dict(slot=s['slot'],start=start in ps,end_detected=end in ps,exact_span=start in ps and ps[ps.index(start)+1:ps.index(start)+2]==[end],internal_split=body))
    groups={}
    for mode,key in [('edition',lambda r:r['slot'].split('/')[0]),('stratum',lambda r:r['slot'].split('/')[1].split('-')[0])]:
        groups[mode]={}
        for name in sorted({key(r) for r in rows}):
            sub=[r for r in rows if key(r)==name]
            groups[mode][name]=dict(n=len(sub),**counts(sub))
    return dict(n=len(rows),**counts(rows),groups=groups,rows=rows)
def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='mode',required=True)
    for mode,args in [('predict',('source','scan_inventory')),('score',('predictions','manifest','selections'))]:
        s=sub.add_parser(mode)
        for a in args:s.add_argument(a,type=Path)
    a=p.parse_args()
    def read(f):return json.loads(f.read_text())
    if a.mode=='predict':
        if sha(a.source)!=PIN:raise ValueError('snapshot mismatch')
        with zipfile.ZipFile(a.source) as z:o=predict(z,read(a.scan_inventory))
    else:o=score(read(a.predictions),read(a.manifest),read(a.selections))
    print(json.dumps(o,indent=2,ensure_ascii=False))
if __name__=='__main__':main()
