#!/usr/bin/env python3
"""C10: recheck pinned OCR anchors and compare two historical editions without copying text."""
import argparse,json,tempfile
from pathlib import Path
from collections import Counter
from audit_tei_ocr import fetch,metadata
from audit_entry_spans import index_lines,audit,loc,norm
from build_editorial_v1 import ROOT
from review_pilot_senses import span_tokens,tokenize
def anchor_results(path,definition):
    points={loc(v) for v in definition["anchors"].values()}
    lines=index_lines(path,definition,points)
    return {a:norm(a.split(":")[0]) in lines[loc(p)][:3] for a,p in definition["anchors"].items()}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--report",type=Path,required=True);args=p.parse_args()
    base=ROOT/"data/audit";defs=json.loads((base/"calonghi-anchor-sample.json").read_text())
    spans=json.loads((base/"calonghi-entry-spans.json").read_text())
    findings=json.loads((base/"pilot-sense-review.json").read_text())
    with tempfile.TemporaryDirectory() as d:
        folder=Path(d);checks={};terms={}
        for source in sorted({s["source"] for s in spans}):
            f=folder/(source+".xml")
            fetch(f"https://archive.org/download/{source}/{source}_djvu.xml",f)
            checks[source]=anchor_results(f,defs[source])
            terms[source]=span_tokens(f,defs[source],[s for s in spans if s["source"]==source])
        audited=audit(spans,defs,folder)
        rev={v:k for k,v in findings["identities"].items()}
        hits=Counter()
        for row in findings["findings"]:
            a=rev[row["draft_id"]];probe=set().union(*(tokenize(w) for w in row["terms"]))
            flags=[bool(probe & x[a]) for x in terms.values()]
            hits["probes"]+=1;hits["any_edition"]+=any(flags);hits["both_editions"]+=all(flags)
        report={"anchors_checked":sum(map(len,checks.values())),"anchor_headword_matches":sum(sum(v.values()) for v in checks.values()),
          "editions":{k:{"sha256":defs[k]["sha256"],"anchors_checked":len(v),"matched":sum(v.values())} for k,v in checks.items()},
          "spans_rechecked":len(audited),"marker_matches":sum(e["ocr_marker_match"] for r in audited for e in r["evidence"]),
          "probe_overlap":dict(hits),"verified_senses":0,"limitations":"OCR recheck and token overlap only; not scan-image verification, nor independent semantic validation."}
        args.report.parent.mkdir(parents=True,exist_ok=True);args.report.write_text(json.dumps(report,indent=2)+"\n")
        print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
