#!/usr/bin/env python3
"""Prove append-only output equivalence and measure cost; use one baseline."""
import argparse,hashlib,json,sqlite3,tempfile,time
from pathlib import Path
from build_b067 import build as baseline
from build_b070 import build
def digest(path):
    h=hashlib.sha256()
    with sqlite3.connect(path) as db:
        for line in db.iterdump():
            h.update(line.encode("utf-8"));h.update(b"\n")
    return h.hexdigest()
def compare(folder):
    folder.mkdir(parents=True,exist_ok=True)
    base=folder/"baseline.sqlite";t=time.perf_counter()
    baseline(base);base_time=time.perf_counter()-t
    old=folder/"reference.sqlite";new=folder/"fast.sqlite"
    a=build(old,base,True);b=build(new,base,False)
    x,y=digest(old),digest(new)
    assert x==y,(x,y)
    assert {k:v for k,v in a.items() if k!="timing_s"}=={k:v for k,v in b.items() if k!="timing_s"}
    return {"logical_database_equal":True,"sha256":x,"baseline_s":round(base_time,4),"reference":a["timing_s"],"optimized":b["timing_s"],"append_speedup":round(a["timing_s"]["append"]/max(b["timing_s"]["append"],0.0001),2),"keys":b["keys"]}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--report",type=Path)
    a=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:r=compare(Path(tmp))
    if a.report:
        a.report.parent.mkdir(parents=True,exist_ok=True)
        a.report.write_text(json.dumps(r,indent=2)+"\n")
    print(json.dumps(r),flush=True)
