"""C19: original phrase proposals and source-checked short classical excerpts."""
import json,re
from pathlib import Path
from build_editorial_v1 import ROOT
from import_tei import key
from audit_generated_forms import norm
FILE=ROOT/"data/expansion/c19-proposals.json"
def words(s):return [norm(x) for x in re.findall(r"[^\W\d_]+",s)]
def has_sequence(tokens,pattern):
    return bool(pattern) and any(tokens[i:i+len(pattern)]==pattern for i in range(len(tokens)-len(pattern)+1) if tokens[i]==pattern[0])
def evaluate(data,ts,corpus,previous):
    if data["status"]!="pending_independent_review":raise ValueError("invalid status")
    known={key(x["latin"]) for x in previous["locutions"]}
    seen=set();matches=[];misses=[]
    for group in ("locutions","examples"):
        for p in data[group]:
            tid=f'{p["id"]}:{p["order"]}'
            if ts[tid]["gloss"]!=p["expected_gloss"]:raise ValueError("stale gloss "+tid)
            k=(group,tid,key(p["latin"]))
            if k in seen:raise ValueError("duplicate")
            seen.add(k)
            if group=="locutions":
                if key(p["latin"]) in known:raise ValueError("duplicate existing locution")
                known.add(key(p["latin"]))
            else:
                if norm(p["surface"]) not in words(p["latin"]):raise ValueError("surface absent")
                target=matches if has_sequence(corpus[p["author"]],words(p["latin"])) else misses
                target.append((tid,p["author"],p["locator"]))
    phrase_keys={(p["id"],p["order"],p["latin"]) for p in data["locutions"]}
    syntax_keys=set()
    for p in data["syntax"]:
        tid=f'{p["id"]}:{p["order"]}'
        if p["status"]!="pending_independent_review" or ts[tid]["gloss"]!=p["expected_gloss"]:raise ValueError("invalid syntax proposal")
        if (p["id"],p["order"],p["latin"]) not in phrase_keys or p["frame"] not in {"acc","acc_predicative","gen_value"}:raise ValueError("invalid syntax link")
        k=(tid,p["frame"],p["role"])
        if k in syntax_keys:raise ValueError("duplicate syntax proposal")
        syntax_keys.add(k)
    return {"new_syntax_proposals":len(syntax_keys),"new_locutions":len(data["locutions"]),"new_example_associations":len(data["examples"]),
        "distinct_passages":len({(p["author"],p["locator"],p["latin"]) for p in data["examples"]}),
        "associations_with_exact_corpus_sequence":len(matches),"unmatched_associations":misses,
        "verified_semantic_associations":0,"status":"pending_independent_review"}
