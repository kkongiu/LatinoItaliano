#!/usr/bin/env python3
"""Build a reproducible candidate-reference queue for every original draft sense.
Only counts are emitted. Source text and cross-source references stay temporary.
Exact Italian word overlap is a review-priority signal, never semantic evidence.
"""
import json,re,sqlite3,tempfile,unicodedata
from collections import Counter,defaultdict
from pathlib import Path
from build_expansion_manifest import build,load_manifest
from build_sense_review_packets import tasks
from audit_tei_ocr import fetch,metadata,SOURCES
from audit_kaikki import acquire,classify
from extract_pilot_candidates import extract
from import_tei import key

LS_SHA="421782f2b444f2705077745e7b0455314bb0ebaee3d66acf0110f88e4b5a121c"
KA_SHA="1f2c6ebea4aa569057a5d2ff53906d74c3d47eeeae10f31021acfa2fff9d713d"
STOP=set("della delle degli dello dalla dalle alla alle agli nello nella nelle come anche essere avere valore forma plurale singolare secondo contesto".split())

def words(s):
    s=unicodedata.normalize("NFC",s).casefold()
    return {w for w in re.findall(r"[^\W\d_]+",s) if len(w)>=4 and w not in STOP}

def queue(task_map,ls_index,ka_index,lot_by_id):
    counts=defaultdict(Counter);packets=[]
    identities=defaultdict(set)
    for t in task_map.values():identities[t["search_key"]].add(t["draft_id"])
    for t in task_map.values():
        k=t["search_key"];lot=lot_by_id.get(t["draft_id"],"pilot")
        ls=ls_index.get(k,[]);ka=ka_index.get(k,[])
        probe=words(t["gloss"])
        # Link to individual sense locators; no automatic equivalence or POS mapping.
        hits=[r["locator"] for r in ka if probe & r["words"]]
        ambiguous=len(identities[k])>1
        priority="identity" if ambiguous else "no_italian_candidate" if not ka else "no_exact_probe" if not hits else "compare_candidate"
        packet={"task_id":t["task_id"],"fingerprint":t["fingerprint"],"lot":lot,
            "ls_candidate_count":len(ls),"kaikki_candidate_count":len(ka),
            "kaikki_probe_candidate_locators":hits,"identity_ambiguous":ambiguous,
            "priority":priority,"review_status":"pending","evidence":[]}
        packets.append(packet)
        for group in (lot,"all"):
            c=counts[group];c["tasks"]+=1;c["with_ls_candidate"]+=bool(ls)
            c["with_kaikki_candidate"]+=bool(ka);c["with_exact_word_probe"]+=bool(hits)
            c["ambiguous_identity"]+=ambiguous;c["priority_"+priority]+=1
    return packets,{k:dict(v) for k,v in counts.items()}

def main():
    with tempfile.TemporaryDirectory() as d:
        folder=Path(d);dbpath=folder/"draft.sqlite";report=build(dbpath,load_manifest())
        with sqlite3.connect(dbpath) as db:
            task_map=tasks(db)
            lots=dict(db.execute("SELECT d.draft_id,x.lot_id FROM expansion_lot x JOIN draft_identity d ON d.entry_id=x.entry_id"))
        keys={t["search_key"] for t in task_map.values()}
        ls=folder/"ls.xml";ka=folder/"kaikki.jsonl";cand=folder/"ls-candidates.jsonl"
        fetch(SOURCES["ls1"],ls);acquire(ka)
        if metadata(ls)["sha256"]!=LS_SHA or metadata(ka)["sha256"]!=KA_SHA:
            raise ValueError("source snapshot changed; re-audit required")
        extract(ls,keys,cand)
        ls_index=defaultdict(list);ka_index=defaultdict(list)
        for line in cand.open(encoding="utf-8"):
            row=json.loads(line)
            ls_index[row["normalized_key"]].append({k:row[k] for k in ("entry_key","entry_locator","sense_locator","locator","role")})
        for n,line in enumerate(ka.open(encoding="utf-8"),1):
            if not line.strip():continue
            row=json.loads(line);k=key(row.get("word",""))
            if row.get("lang_code")!="la" or k not in keys:continue
            for i,sense in enumerate(row.get("senses",[])):
                if classify(sense)!="gloss_candidate":continue
                ka_index[k].append({"locator":f"line/{n}/senses/{i}","pos":row.get("pos"),"words":words(" ".join(sense.get("glosses",[])))})
        packets,counts=queue(task_map,ls_index,ka_index,lots)
        assert len(packets)==report["total_senses"] and all(not p["evidence"] and p["review_status"]=="pending" for p in packets)
        # No raw source gloss or cross-license index in repository or logs.
        path=folder/"candidate-queue.json"
        path.write_text(json.dumps(packets,ensure_ascii=False))
        print(json.dumps({"build":report,"queue":counts,"ls_locators":sum(map(len,ls_index.values())),
            "kaikki_locators":sum(map(len,ka_index.values())),"snapshots":{"ls":metadata(ls),"kaikki":metadata(ka)},
            "validated_senses":0,"status":"diagnostic only; no source payload exported; exact overlap is not sense validation"},ensure_ascii=False),flush=True)
if __name__=="__main__":main()
