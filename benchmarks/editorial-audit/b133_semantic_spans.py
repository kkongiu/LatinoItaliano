"""Generate private OCR spans from the frozen manually aligned line IDs.
Never send this output to the public repository. Does not score meaning.
"""
import argparse,json,zipfile
from pathlib import Path
from b133_frozen_alignment import PIN,loading,sha

def span(pages,e,start,end,sel):
    stream=[]
    for pg in range(start[0],end[0]+1):
        for side in ('L','R'):
            stream.extend((pg,side,r['line'],r['words']) for r in sorted(pages[e,pg][side],key=lambda x:(x['center'],x['line'])))
    def locate(v,line):
        matches=[i for i,r in enumerate(stream) if tuple(r[:3])==(v[0],v[1],line)]
        if len(matches)!=1: raise ValueError(f'line not unique: {v}, {line}')
        return matches[0]
    a,b=locate(start,sel['start']),locate(end,sel['next_head'])
    if a>=b: raise ValueError('invalid span')
    # OCR may still include headers, merged columns, or lost inline boundaries.
    return stream[a:b]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source','manifest','selection'):p.add_argument(name,type=Path)
    p.add_argument('--window',choices=['ordinary-early','ordinary-mid','ordinary-late','column-boundary','page-boundary'])
    q=p.parse_args()
    if sha(q.source)!=PIN:raise ValueError('snapshot checksum mismatch')
    m=json.loads(q.manifest.read_text())
    sels=json.loads(q.selection.read_text())
    with zipfile.ZipFile(q.source) as z: pages=loading(z,m)
    for r in m['slots']:
        e,w,_=r['slot'].split('/')
        if q.window and w!=q.window:continue
        print(json.dumps({'slot':r['slot'],'lines':span(pages,e,r['start'],r['next_head'],sels[r['slot']])},ensure_ascii=False))
if __name__=='__main__':main()
