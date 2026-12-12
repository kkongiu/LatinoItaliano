#!/usr/bin/env python3
"""C07 review routing: draft assessments, examples and historical entry anchors stay distinct."""
import argparse,json,sqlite3,tempfile
from collections import Counter,defaultdict
from contextlib import closing
from pathlib import Path
from build_editorial_v1 import ROOT
from build_sense_review_packets import tasks
from build_c05_c07 import build_enrichment,DATA
def route(db,spans,identity_map):
    ts=tasks(db);ids=defaultdict(set);history=defaultdict(list)
    for t in ts.values():ids[t["search_key"]].add(t["draft_id"])
    valid={t["draft_id"] for t in ts.values()}
    for span in spans:
        ident=identity_map.get(span["anchor"])
        if ident not in valid:continue
        history[ident].append({k:span[k] for k in ("source","start","next_start","anchor")})
    by_task=defaultdict(dict)
    for table,label in (("semantic_assessment_proposal","lexical_assessments"),("classical_example_proposal","classical_examples"),("locution_proposal","locutions"),("sense_governance_proposal","governance"),("sense_pos_proposal","pos")):
        for ident,order,n in db.execute(f"SELECT d.draft_id,s.sort_order,count(*) FROM {table} p JOIN sense s ON s.id=p.sense_id JOIN draft_identity d ON d.entry_id=s.entry_id GROUP BY d.draft_id,s.sort_order"):
            by_task[f"{ident}:{order}"][label]=n
    counts=Counter();packets=[]
    for tid,t in ts.items():
        annot=by_task[tid];historical=history.get(t["draft_id"],[])
        ambiguous=len(ids[t["search_key"]])>1
        priority="identity" if ambiguous else "assess_existing" if annot.get("lexical_assessments") else "context_check" if annot.get("classical_examples") else "grammar_or_phrase" if annot else "source_comparison_needed"
        packet={"task_id":tid,"fingerprint":t["fingerprint"],"priority":priority,"identity_ambiguous":ambiguous,"proposal_counts":annot,
                "historical_entry_candidates":historical,"status":"pending_independent_review","verified_evidence":[]}
        packets.append(packet);counts["tasks"]+=1;counts["priority_"+priority]+=1
        for label,n in annot.items():counts["tasks_with_"+label]+=bool(n)
        counts["tasks_with_historical_candidates"]+=bool(historical)
    return packets,{"counts":dict(counts),"historical_entry_spans":sum(map(len,history.values())),"identities_with_historical_candidates":len(history),
                    "independently_reviewed":0,"verified_evidence":0,"status":"candidate_review_routing_only"}
def main():
    parser=argparse.ArgumentParser(description=__doc__);args=parser.parse_args()
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"enrichment.sqlite";build_enrichment(path,json.loads(DATA.read_text()))
        spans=json.loads((ROOT/"data/audit/calonghi-entry-spans.json").read_text())
        mapping=json.loads((ROOT/"data/audit/pilot-sense-review.json").read_text())["identities"]
        with closing(sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)) as db:
            packets,report=route(db,spans,mapping)
        assert len(packets)==2038 and all(not p["verified_evidence"] for p in packets)
        # Review routing metadata only. External source text is not stored here.
        (Path(d)/"review-routing.json").write_text(json.dumps(packets,ensure_ascii=False))
        print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
