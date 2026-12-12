#!/usr/bin/env python3
"""Internal review packets: one task per sense, sources remain unassigned candidates."""
import argparse,hashlib,json,sqlite3,tempfile
from collections import Counter,defaultdict
from pathlib import Path
from build_editorial_v1 import ROOT,apply
from audit_tei_ocr import fetch,metadata,SOURCES
from extract_pilot_candidates import extract
from audit_kaikki import acquire,classify,URL
from import_tei import key

LS_SHA="421782f2b444f2705077745e7b0455314bb0ebaee3d66acf0110f88e4b5a121c"
def tasks(db):
    rows=db.execute("""SELECT d.draft_id,e.lemma,e.search_key,e.pos,e.paradigm,
      s.sort_order,t.text,q.state FROM draft_identity d JOIN entry e ON e.id=d.entry_id
      JOIN sense s ON s.entry_id=e.id JOIN sense_text t ON t.sense_id=s.id AND t.lang='it'
      JOIN editorial_sense_queue q ON q.sense_id=s.id ORDER BY d.draft_id,s.sort_order""")
    out={}
    for ident,lemma,k,pos,paradigm,order,gloss,state in rows:
        task_id=f"{ident}:{order}"
        if task_id in out:raise ValueError("duplicate sense task")
        payload={"draft_id":ident,"order":order,"lemma":lemma,"pos":pos,"paradigm":paradigm,"gloss":gloss}
        fingerprint=hashlib.sha256(json.dumps(payload,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
        out[task_id]={**payload,"search_key":k,"task_id":task_id,"fingerprint":fingerprint,
            "proposal_state":state,"review_status":"pending","evidence":[]}
    return out

def validate_evidence(task,record):
    # This contract validates input shape only; it cannot certify reviewer identity or meaning.
    if record.get("task_id")!=task["task_id"] or record.get("fingerprint")!=task["fingerprint"]:
        raise ValueError("stale or mismatched task")
    if record.get("status") not in {"supports","contradicts","insufficient"}:
        raise ValueError("invalid assessment")
    for f in ("source_key","locator","reviewer","reason","checked_at"):
        if not isinstance(record.get(f),str) or not record[f].strip():raise ValueError("missing "+f)
    if record.get("relation") not in {"sense_specific","lemma_only","classical_context","grammar_rule"}:
        raise ValueError("invalid relation")
    if record["status"]=="supports" and record["relation"]=="lemma_only":
        raise ValueError("lemma-only evidence cannot support a sense")
    h=record.get("source_sha256","")
    if len(h)!=64 or any(c not in "0123456789abcdef" for c in h):raise ValueError("invalid snapshot hash")
    return True

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--report",type=Path,required=True)
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        folder=Path(d);dbpath=folder/"draft.sqlite"
        delta=json.loads((ROOT/"data/pilot/editorial-delta-v3.json").read_text())
        apply(dbpath,delta)
        with sqlite3.connect(dbpath) as db:t=tasks(db)
        keys={x["search_key"] for x in t.values()}
        ls=folder/"ls.xml";ka=folder/"kaikki.jsonl";cand=folder/"ls-candidates.jsonl"
        fetch(SOURCES["ls1"],ls)
        if metadata(ls)["sha256"]!=LS_SHA:raise ValueError("LS snapshot changed")
        extract(ls,keys,cand)
        ls_loc=defaultdict(list);ka_loc=defaultdict(list)
        for line in cand.open(encoding="utf-8"):
            row=json.loads(line)
            # Exact source entry and sense paths; no quotation or definition in packet.
            ls_loc[row["normalized_key"]].append({f:row[f] for f in ("entry_key","entry_locator","sense_locator","locator","role")})
        acquire(ka);ka_meta=metadata(ka)
        for n,line in enumerate(ka.open(encoding="utf-8"),1):
            if not line.strip():continue
            row=json.loads(line)
            if row.get("lang_code")!="la":continue
            k=key(row.get("word",""))
            if k not in keys:continue
            for i,sense in enumerate(row.get("senses",[])):
                if classify(sense)=="gloss_candidate":
                    ka_loc[k].append({"word":row["word"],"pos":row.get("pos"),"locator":f"line/{n}/senses/{i}"})
        # Distinct candidate indices, joined only in memory to task key. All ambiguities retained.
        homonyms=Counter()
        for x in { (r["draft_id"],r["search_key"]) for r in t.values()}:homonyms[x[1]]+=1
        historical=json.loads((ROOT/"data/audit/calonghi-entry-spans.json").read_text())
        previous=json.loads((ROOT/"data/audit/pilot-sense-review.json").read_text())
        hist=defaultdict(list)
        for span in historical:
            ident=previous["identities"].get(span["anchor"])
            if ident:hist[ident].append({f:span[f] for f in ("source","start","next_start","anchor")})
        references=Counter()
        for task in t.values():
            k=task["search_key"];ident=task["draft_id"]
            task["candidate_references"]={"ls":len(ls_loc[k]),"kaikki":len(ka_loc[k]),"calonghi_spans":len(hist[ident])}
            task["identity_ambiguous"]=homonyms[k]>1
            task["review_questions"]=["meaning and register","identity and part of speech","source locator and context","Italian rendering","omissions and constructions"]
            for src,n in task["candidate_references"].items():references[src]+=bool(n)
        assert all(not x["evidence"] and x["review_status"]=="pending" for x in t.values())
        # Actual task packets and source locators exist only in the temporary directory.
        packet=folder/"review-packets.json"
        packet.write_text(json.dumps({"tasks":list(t.values()),"candidate_indices":{"ls":dict(ls_loc),"kaikki":dict(ka_loc),"calonghi":dict(hist)}},ensure_ascii=False))
        report={"tasks":len(t),"identities":len({x["draft_id"] for x in t.values()}),"lemma_keys":len(keys),
         "tasks_with_candidate_references":dict(references),"tasks_with_ambiguous_identity":sum(x["identity_ambiguous"] for x in t.values()),
         "ls_unique_locator_count":sum(map(len,ls_loc.values())),"kaikki_unique_locator_count":sum(map(len,ka_loc.values())),
         "source_snapshots":{"ls":metadata(ls),"kaikki":ka_meta},"historical_spans":len(historical),
         "sense_specific_evidence":0,"independently_reviewed":0,"packet_bytes":packet.stat().st_size,
         "status":"pending; packets not exported; references are candidates, not sense evidence"}
    args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,ensure_ascii=False))
if __name__=="__main__":main()
