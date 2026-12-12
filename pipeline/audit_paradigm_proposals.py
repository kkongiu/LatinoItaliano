#!/usr/bin/env python3
"""C02: reversible identity-specific paradigm proposals; never promote the underlying draft."""
import argparse,json,sqlite3,tempfile
from pathlib import Path
from contextlib import closing
from build_expansion_manifest import build,load_manifest
from build_editorial_v1 import ROOT
from build_sense_review_packets import tasks
PATH=ROOT/"data/expansion/paradigm-proposals-v1.json"
STATE="pending_independent_review"
def need(ok,msg):
    if not ok:raise ValueError(msg)
def audit(db,data):
    need(data["version"]==1 and data["status"]==STATE,"invalid proposal status")
    before=tasks(db)
    rows={r[0]:r[1:] for r in db.execute("SELECT d.draft_id,e.lemma,e.pos,e.paradigm FROM draft_identity d JOIN entry e ON e.id=d.entry_id")}
    sources=data["sources"]
    seen=set()
    for p in data["proposals"]:
        ident=p["id"]
        need(ident not in seen,"duplicate proposal")
        seen.add(ident)
        need(rows[ident]==(p["lemma"],p["old_pos"],p["old_paradigm"]),"stale draft identity")
        need((p["old_pos"],p["old_paradigm"])!=(p["new_pos"],p["new_paradigm"]),"no change")
        need(all(p[k].strip() for k in ("new_pos","new_paradigm","reason")),"empty proposal")
        need(p["source"] in sources,"missing source")
    for p in data["cautions"]:
        need(p["id"] not in seen,"duplicate caution or proposal")
        seen.add(p["id"])
        need(rows[p["id"]][0]==p["lemma"] and p["note"].strip() and p["source"] in sources,"invalid caution")
    for s in sources.values():
        need(s["url"].startswith("https://") and s["locator"].strip(),"invalid reference")
    # Data are a review overlay: no mutation of the baseline.
    need(tasks(db)==before,"unexpected task change")
    return {"keys":len({t["search_key"] for t in before.values()}),"identities":len(rows),"senses":len(before),
        "paradigm_proposals":len(data["proposals"]),"cautions":len(data["cautions"]),
        "references":len(sources),"reviewed_senses":0,"original_fingerprints_unchanged":True,"status":STATE}
def main():
    p=argparse.ArgumentParser(description=__doc__);args=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"draft.sqlite";build(path,load_manifest())
        with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)) as db:
            report=audit(db,json.loads(PATH.read_text()))
        print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
