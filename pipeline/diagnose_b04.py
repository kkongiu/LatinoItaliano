"""B04/B06: ephemeral union diagnostics, never merge or ship source data."""
from collections import Counter
from benchmark_b01 import index,measure
from contextlib import closing
from build_b04 import build
import sqlite3
def classify(words,local,selected,heads,links,available):
    counts=Counter();review=Counter()
    for w in words:
        candidates=links.get(w,set())|({w} if w in heads else set())
        if w in local:label="original_demo"
        elif candidates&selected:label="staged_candidate_only"
        elif candidates&available:label="italian_candidate_outside_frozen_inventory"
        elif candidates:label="headword_candidate_no_italian_in_staged_pool"
        else:label="no_headword_or_form_candidate"
        counts[label]+=1
        if label not in ("original_demo","staged_candidate_only"):review[w]+=1
    return dict(counts),review
def diagnose(folder,groups,selected,heads,links,available):
    p=folder/"b04-demo.sqlite";build(p)
    with closing(sqlite3.connect(p)) as db:
        direct,forms=index(db)
    local={w for w in direct if direct[w]}|{w for w in forms if forms[w]}
    total,review=classify((w for ws in groups.values() for w in ws),local,selected,heads,links,available)
    n=sum(total.values());covered=total.get("original_demo",0)+total.get("staged_candidate_only",0)
    return {"tokens":n,"partition":total,"ephemeral_union_covered":covered,"ephemeral_union_pct":round(100*covered/n,2),
        "remaining_to_95pct":max(0,(95*n+99)//100-covered),
        "uncovered_surface_review_queue":review.most_common(30),
        "limitations":["Union is a retrieval diagnostic only; not a merged inventory, packaged app or semantic accuracy.","Available means Italian candidate within C20's restricted priority pool, not all source data.","B01 development sample; not an independent school test."]}
