"""Aggregate the three scan-aligned B133 semantic panels. No source text."""
import argparse, collections, json
from pathlib import Path
CATEGORIES={'author_reference','cited_example','usage_only','not_applicable','unresolved'}
MEANING={'readable','partial','lost','unresolved'}
STRATA={'ordinary-early','ordinary-mid','ordinary-late','column-boundary','page-boundary'}
def score(manifest,bounds,panels):
    slots=[r['slot'] for r in manifest['slots']]
    b={r['slot']:r['exact_span'] for r in bounds['rows']}
    if len(slots)!=60 or len(set(slots))!=60 or set(b)!=set(slots) or len(bounds['rows'])!=60:
        raise ValueError('inconsistent boundary baseline')
    labels={}
    for panel in panels:
        if labels.keys() & panel.keys(): raise ValueError('duplicate label')
        labels.update(panel)
    if set(labels)!=set(slots): raise ValueError('incomplete panel')
    counts=collections.defaultdict(collections.Counter)
    for k in slots:
        edition,stratum,_=k.split('/')
        v=labels[k]
        if (stratum not in STRATA or set(v)!={'meaning','evidence','incursion'} or
                v['meaning'] not in MEANING or v['evidence'] not in CATEGORIES or
                type(v['incursion']) is not bool): raise ValueError(k)
        for group in ('all',edition,stratum,'exact_span' if b[k] else 'missed_span'):
            c=counts[group];c['n']+=1;c['meaning_'+v['meaning']]+=1
            c['evidence_'+v['evidence']]+=1;c['visible_incursion']+=v['incursion']
    return {'method':'b133-complete-semantic-panel-v1','panels':dict(counts)}
def main():
    a=argparse.ArgumentParser(description=__doc__)
    for n in ('manifest','bounds'):a.add_argument(n,type=Path)
    a.add_argument('labels',nargs=3,type=Path)
    p=a.parse_args()
    rd=lambda f:json.loads(f.read_text())
    print(json.dumps(score(rd(p.manifest),rd(p.bounds),list(map(rd,p.labels))),indent=2))
if __name__=='__main__':main()
