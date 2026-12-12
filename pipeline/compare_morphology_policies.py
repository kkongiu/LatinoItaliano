#!/usr/bin/env python3
"""Compare source unions, fallbacks and deterministic ranking without training.
No persistent combined lexical dataset. Gold labels used only in evaluation."""
from collections import Counter

def policies(base,w,l):
    base=set(base);w=set(w);l=set(l);bw=base|w
    union=bw|l
    # Stable tie break; sources can be correlated, not independent votes.
    ranking=sorted(union,key=lambda x:(-sum(x in s for s in (base,w,l)),
        -int(x in base),-int(x in w),x))
    return {
        "base":sorted(base),
        "base_w":sorted(bw),
        "base_l":sorted(base|l),
        "union":ranking,
        "empty_fallback":sorted(bw or l),
        "agreement_fallback":sorted((bw|(l if not base or not w or not base&w else set()))),
        "consensus_top1":ranking[:1],
        "consensus_top3":ranking[:3],
        "consensus_top5":ranking[:5],
    }

def compare(gold,heads,kaikki,generated,whitaker,lemlat,failed=()):
    counts=Counter();metrics={};by_pos={};overlap=Counter()
    for f,truth,pos in gold:
        base=({f} if f in heads else set())|kaikki.get(f,set())|generated.get(f,set())
        w=whitaker.get(f,set());l=lemlat.get(f,set())
        counts["tokens"]+=1
        counts["memory_failed_tokens"]+=f in failed
        if truth not in base:
            overlap["baseline_misses"]+=1
            label=("both" if truth in w and truth in l else "whitaker_only" if truth in w else "lemlat_only" if truth in l else "neither")
            overlap[label]+=1
        for policy,choices in policies(base,w,l).items():
            m=metrics.setdefault(policy,Counter())
            m["tokens"]+=1;m["covered"]+=bool(choices);m["gold_recalled"]+=truth in choices
            m["ambiguous"]+=len(choices)>1;m["candidate_count"]+=len(choices)
            m["max_candidates"]=max(m["max_candidates"],len(choices))
            if policy in {"union","consensus_top1","consensus_top3","empty_fallback"}:
                p=by_pos.setdefault(pos,{}).setdefault(policy,Counter())
                p["tokens"]+=1;p["gold_recalled"]+=truth in choices
    return {"counts":dict(counts),"overlap":dict(overlap),"policies":{k:dict(v) for k,v in metrics.items()},
        "by_pos":{p:{k:dict(v) for k,v in m.items()} for p,m in by_pos.items()}}

def aggregate(results):
    metrics={};overlap=Counter();counts=Counter()
    for r in results.values():
        overlap.update(r["overlap"]);counts.update(r["counts"])
        for policy,m in r["policies"].items():
            q=metrics.setdefault(policy,Counter())
            for k,v in m.items():
                if k=="max_candidates":q[k]=max(q[k],v)
                else:q[k]+=v
    return {"counts":dict(counts),"overlap":dict(overlap),"policies":{k:dict(v) for k,v in metrics.items()}}
