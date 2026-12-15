"""Aggregate manual B133 semantic labels without handling dictionary text."""
import argparse,collections,json
from pathlib import Path
CATEGORIES={'author_reference','cited_example','usage_only','not_applicable','unresolved'}
MEANING={'readable','partial','lost','unresolved'}
def score(manifest,bounds,judgments):
    rows=bounds['rows']
    exact_keys=[r['slot'] for r in rows if r['exact_span']]
    exact=set(exact_keys)
    if len(exact_keys)!=len(exact): raise ValueError('duplicate boundary rows')
    declared=[r['slot'] for r in manifest['slots'] if r['slot'].split('/')[1] in {'ordinary-early','page-boundary'}]
    if len(declared)!=24 or set(declared)!=set(judgments): raise ValueError('panel not complete')
    counts=collections.defaultdict(collections.Counter)
    for k in declared:
        v=judgments[k]
        if (set(v)!={'meaning','evidence','incursion'} or v['meaning'] not in MEANING or
            v['evidence'] not in CATEGORIES or type(v['incursion']) is not bool):raise ValueError(k)
        for group in ('all',k.split('/')[0],k.split('/')[1],'exact_span' if k in exact else 'missed_span'):
            c=counts[group];c['n']+=1;c['meaning_'+v['meaning']]+=1;c['evidence_'+v['evidence']]+=1
            c['visible_incursion']+=v['incursion']
    return {'method':'b133-first-semantic-panel-v1','panels':dict(counts)}
def main():
    a=argparse.ArgumentParser(description=__doc__)
    for n in ('manifest','bounds','judgments'): a.add_argument(n,type=Path)
    p=a.parse_args();print(json.dumps(score(*(json.loads(getattr(p,n).read_text()) for n in ('manifest','bounds','judgments'))),indent=2))
if __name__=='__main__':main()
