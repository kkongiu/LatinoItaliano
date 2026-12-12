#!/usr/bin/env python3
"""C07c-f/C08: reproducible review inventory, never semantic promotion."""
import argparse, hashlib, json, sqlite3, tempfile
from collections import Counter, defaultdict
from pathlib import Path
from contextlib import closing
from build_editorial_v1 import ROOT
from build_c05_c07 import build_enrichment, DATA
from build_sense_review_packets import tasks, LS_SHA
from route_semantic_review import route
from extract_pilot_candidates import extract
from audit_tei_ocr import metadata, fetch, SOURCES
NOTES=ROOT/"data/expansion/c08-identity-notes.json"
def digest(obj):
    return hashlib.sha256(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def source_index(path, keys, expected_sha):
    if metadata(path)["sha256"] != expected_sha:
        raise ValueError("source snapshot changed")
    result=defaultdict(set)
    with tempfile.TemporaryDirectory() as d:
        out=Path(d)/"candidates.jsonl"
        extract(path,keys,out)
        for line in out.open(encoding="utf-8"):
            x=json.loads(line)
            # Retain exact source entry and sense path, not definitions or quotation text.
            if x["role"]=="sense_prose_candidate" and x["sense_locator"]:
                result[x["normalized_key"]].add((x["entry_key"],x["entry_locator"],x["sense_locator"]))
    return {k:[{"entry_key":a,"entry_locator":b,"sense_locator":c} for a,b,c in sorted(v)] for k,v in sorted(result.items())}
def consolidate(db,index,notes,spans,mapping,source_sha):
    before=tasks(db)
    packets,routing=route(db,spans,mapping)
    groups=defaultdict(dict)
    for t in before.values():
        groups[t["search_key"]][t["draft_id"]]=(t["lemma"],t["pos"],t["paradigm"])
    ambiguous={k:v for k,v in groups.items() if len(v)>1}
    if set(notes)!=set(ambiguous) or any(not v.strip() for v in notes.values()):
        raise ValueError("identity notes do not cover ambiguous keys")
    identity=[{"key":k,"identities":[{"id":i,"lemma":v[0],"pos":v[1],"paradigm":v[2]} for i,v in sorted(g.items())],
        "note":notes[k],"status":"pending_independent_review"} for k,g in sorted(ambiguous.items())]
    historical=defaultdict(list)
    for span in spans:
        if span["anchor"] not in mapping:raise ValueError("unmapped historical anchor")
        historical[span["anchor"]].append(span)
    comparisons=[]
    for anchor,items in sorted(historical.items()):
        codes=[{(x["kind"],x["code"]) for x in s["evidence"]} for s in items]
        shared=set.intersection(*codes) if len(codes)>1 else set()
        comparisons.append({"anchor":anchor,"identity":mapping[anchor],"edition_count":len({s["source"] for s in items}),
            "shared_marker_codes":[list(x) for x in sorted(shared)],
            "status":"previously_recorded_entry_markers_only"})
    gaps=Counter();review=[]
    for p in packets:
        t=before[p["task_id"]];k=t["search_key"];n=len(index.get(k,[]));flags=[]
        if not n:flags.append("no_ls_sense_locator_candidate")
        if not p["proposal_counts"].get("lexical_assessments"):flags.append("no_editorial_semantic_assessment")
        if not p["proposal_counts"].get("classical_examples"):flags.append("no_classical_context_proposal")
        if not p["historical_entry_candidates"]:flags.append("no_historical_entry_candidate")
        if p["identity_ambiguous"]:flags.append("identity_disambiguation_required")
        flags.append("no_verified_sense_evidence")
        gaps.update(flags)
        review.append({**p,"candidate_key":k,"ls_locator_count":n,"gap_flags":flags})
    if tasks(db)!=before or db.execute("SELECT count(*) FROM sense_source").fetchone()[0] or db.execute("SELECT count(*) FROM sense WHERE review_status<>'draft'").fetchone()[0]:
        raise ValueError("unexpected evidence promotion")
    manifest={"version":1,"status":"review_inventory_only","source_sha256":source_sha,"identity_groups":identity,
       "historical_comparison":comparisons,"source_index":index,"tasks":review}
    report={"keys":len(groups),"identities":sum(map(len,groups.values())),"senses":len(before),
       "ambiguous_groups":len(identity),"ambiguous_identities":sum(len(x["identities"]) for x in identity),
       "ambiguous_tasks":sum(x["identity_ambiguous"] for x in review),
       "historical_groups":len(comparisons),"historical_shared_marker_codes":sum(len(x["shared_marker_codes"]) for x in comparisons),
       "ls_keys_with_locators":sum(bool(index.get(k)) for k in groups),
       "ls_distinct_sense_locators":sum(map(len,index.values())),
       "tasks_with_ls_locator_candidates":sum(bool(x["ls_locator_count"]) for x in review),
       "gap_counts":dict(gaps),"routing":routing["counts"],"reviewed":0,"verified_evidence":0,
       "source_sha256":source_sha,"manifest_sha256":digest(manifest),"status":"EDITORIAL_STAGING_ONLY"}
    return manifest,report
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path)
    parser.add_argument("--report",type=Path,required=True)
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);dbpath=root/"draft.sqlite"
        build_enrichment(dbpath,json.loads(DATA.read_text()))
        ls=args.source or root/"ls.xml"
        if not args.source:fetch(SOURCES["ls1"],ls)
        with closing(sqlite3.connect(dbpath.resolve().as_uri()+"?mode=ro",uri=True)) as db:
            keys={t["search_key"] for t in tasks(db).values()}
            index=source_index(ls,keys,LS_SHA)
            spans=json.loads((ROOT/"data/audit/calonghi-entry-spans.json").read_text())
            mapping=json.loads((ROOT/"data/audit/pilot-sense-review.json").read_text())["identities"]
            manifest,report=consolidate(db,index,json.loads(NOTES.read_text()),spans,mapping,LS_SHA)
        # No source text or full source locator inventory exported from temporary staging.
        (root/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False))
        args.report.parent.mkdir(parents=True,exist_ok=True)
        args.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
        print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
