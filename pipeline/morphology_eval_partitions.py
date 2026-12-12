"""Evaluation partitions fixed by surface frequency, never by gold correctness."""
from collections import Counter
import re
def eligible(form):
    return bool(re.fullmatch("[a-z]+",form)) and len(form)<=100

def plan(gold,limit):
    if limit<0:raise ValueError("negative limit")
    freq=Counter(f for rows in gold.values() for f,_,_ in rows)
    ranked=sorted((f for f in freq if eligible(f)),key=lambda f:(-freq[f],f))
    frequent=set(ranked[:3000])
    requested=set(ranked[:limit]) if limit else set(ranked)
    evaluated=requested if limit else set(freq)
    return freq,frequent,requested,evaluated

def split(rows,frequent,development_types):
    groups={"frequent":[],"long_tail":[],"unsupported_engine_form":[],"seen_development_form":[],"new_development_form":[]}
    for r in rows:
        f=r[0]
        groups["unsupported_engine_form" if not eligible(f) else "frequent" if f in frequent else "long_tail"].append(r)
        groups["seen_development_form" if f in development_types else "new_development_form"].append(r)
    return {k:v for k,v in groups.items() if v}
