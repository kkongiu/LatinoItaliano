#!/usr/bin/env python3
"""Separate student evidence from answer keys and evaluator judgments."""
import argparse,json,hashlib
from pathlib import Path
from statistics import mean
DIMENSIONS={"lexical":30,"morphology":20,"syntax":25,"meaning":20,"italian":5}
def read(p):return json.loads(Path(p).read_text())
def write(p,x):Path(p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+"\n")
def packet(evidence,arm,seed):
    return [{"case_id":c["id"],"school":c["school"],"year":c["year"],"latin":c["latin"],"arm":arm,"seed":seed,
      "consultations":[{"token":t["token"],"choices":t["choices"] if arm!="no_dictionary" else []} for t in c["targets"]]}
      for c in evidence]
def validate_submission(p,s):
    assert s["case_id"]==p["case_id"] and s["arm"]==p["arm"] and s["seed"]==p["seed"]
    assert isinstance(s["translation"],str) and s["translation"].strip()
    tokens={x["token"]:x["choices"] for x in p["consultations"]}
    for x in s["decisions"]:
        assert x["token"] in tokens
        if x.get("choice_index") is not None:
            assert type(x["choice_index"]) is int and 0<=x["choice_index"]<len(tokens[x["token"]])
    assert len({x["token"] for x in s["decisions"]})==len(s["decisions"])
def main():
    p=argparse.ArgumentParser()
    p.add_argument("command",choices=["prepare","score"])
    p.add_argument("--evidence",required=True)
    p.add_argument("--out",required=True)
    p.add_argument("--cases")
    p.add_argument("--submissions")
    p.add_argument("--judgments")
    p.add_argument("--arm",default="latinoitaliano")
    p.add_argument("--seed",type=int,default=53)
    a=p.parse_args()
    packets=packet(read(a.evidence),a.arm,a.seed)
    if a.command=="prepare":
        write(a.out,packets)
        return
    cases={c["id"]:c for c in read(a.cases)}
    submissions={s["case_id"]:s for s in read(a.submissions)}
    judgments={j["case_id"]:j for j in read(a.judgments)}
    assert len(submissions)==len(judgments)==len(packets)
    results=[]
    for item in packets:
        cid=item["case_id"];s=submissions[cid];j=judgments[cid]
        validate_submission(item,s)
        assert j["translation_sha256"]==hashlib.sha256(s["translation"].encode()).hexdigest()
        assert j["reference_sha256"]==hashlib.sha256(cases[cid]["italian"].encode()).hexdigest()
        assert set(j["scores"])==set(DIMENSIONS)
        assert all(type(v) in (int,float) and 0<=v<=100 for v in j["scores"].values())
        assert j.get("evaluator") and j.get("rationale")
        results.append({"case_id":cid,"school":item["school"],"year":item["year"],"arm":a.arm,
            "score":sum(j["scores"][k]*w/100 for k,w in DIMENSIONS.items()),"scores":j["scores"],
            "evaluator":j["evaluator"],"rationale":j["rationale"]})
    write(a.out,{"mean":mean(r["score"] for r in results),"cases":results,"status":"submitted_judgments_not_independently_authenticated"})
if __name__=="__main__":main()
