#!/usr/bin/env python3
"""Compare observed search outputs with independently recorded reference judgments.
No scraping, no reference definitions, no fabricated judgments."""
import argparse,json,statistics,math
from pathlib import Path
from collections import defaultdict

def read(p):return json.loads(Path(p).read_text(encoding="utf-8"))
def evaluate(results,judgments):
    index={(r["query"],bool(r["reverse"])):r for r in results}
    groups=defaultdict(list)
    seen=set()
    for j in judgments:
        key=(j["query"],bool(j["reverse"]))
        assert j["reference"] in ("Olivetti","Hoepli")
        assert j.get("url","").startswith("https://")
        assert (key,j["reference"]) not in seen
        seen.add((key,j["reference"]))
        r=index[key]
        # Counts must use the same normalized unit (unique lemmas, not senses).
        relevant=j["relevant_returned"]
        total=j["reference_unique_lemmas"]
        returned=j["returned_unique_lemmas"]
        assert returned==len(set(r["lemmas"]))
        assert 0<=relevant<=min(total,returned)
        precision=relevant/returned if returned else 0
        recall=relevant/total if total else None
        f1=2*precision*recall/(precision+recall) if recall is not None and precision+recall else 0 if recall is not None else None
        first=j.get("first_relevant_rank")
        assert first is None or 1<=first<=len(r["top"])
        groups[j["reference"]].append({"query":key[0],"reverse":key[1],"precision":precision,"recall":recall,"f1":f1,"mrr_at_10":1/first if first else 0,"returned":returned,"reference_total":total})
    summary={}
    for source,rows in groups.items():
        summary[source]={"n":len(rows),"coverage":len(rows)/len(results),"metrics":{k:statistics.mean(v) if (v:=[r[k] for r in rows if r[k] is not None]) else None for k in ("precision","recall","f1","mrr_at_10")},"cases":rows}
    return {"benchmark_queries":len(results),"reference_comparisons":summary,"status":"partial" if len(seen)<2*len(results) else "complete","note":"Overlap with reference is not absolute linguistic correctness."}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--results",required=True)
    p.add_argument("--judgments",required=True)
    p.add_argument("--out",required=True)
    a=p.parse_args()
    report=evaluate(read(a.results),read(a.judgments))
    Path(a.out).write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k!="reference_comparisons"}))
if __name__=="__main__":main()
