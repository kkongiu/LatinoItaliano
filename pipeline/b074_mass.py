#!/usr/bin/env python3
"""Local inference pilot; no third-party text or draft export."""
import argparse
import hashlib
import json
import sqlite3
import time
from pathlib import Path
from collections import Counter

def sample(rows,n):
    # Stratify by source length, then deterministically sample each stratum.
    groups=[[],[],[],[]]
    for s,f in rows:
        k=0 if len(s)<=20 else 1 if len(s)<=60 else 2 if len(s)<=150 else 3
        groups[k].append((s,f))
    for g in groups:
        g.sort(key=lambda r:hashlib.sha256(r[0].encode()).digest())
    out=[]
    while len(out)<n and any(groups):
        for g in groups:
            if g and len(out)<n:
                out.append(g.pop())
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    p.add_argument("--model",required=True)
    p.add_argument("--draft-export",type=Path,required=True)
    p.add_argument("--shard",type=int,required=True)
    p.add_argument("--shards",type=int,default=16)
    args=p.parse_args()
    if not 0<=args.shard<args.shards: raise ValueError("Invalid shard")
    assert len(sample([("a",2),("b"*70,1)],2))==2
    from transformers import MarianMTModel, MarianTokenizer
    import torch
    torch.set_num_threads(2)
    with sqlite3.connect(args.db) as db:
        rows=db.execute("SELECT source_text,count(*) FROM unit GROUP BY source_text").fetchall()
        total=sum(f for s,f in rows)
        chosen=[(s,f) for s,f in rows if int.from_bytes(hashlib.sha256(s.encode()).digest()[:8],"big")%args.shards==args.shard]
        chosen.sort(key=lambda r:(len(r[0]),r[0]))
        start=time.monotonic()
        tok=MarianTokenizer.from_pretrained(args.model,local_files_only=True)
        model=MarianMTModel.from_pretrained(args.model,local_files_only=True,use_safetensors=False).eval()
        load_s=time.monotonic()-start
        counts=Counter()
        start=time.monotonic()
        db.execute("CREATE TABLE IF NOT EXISTS pilot_draft(source_text TEXT PRIMARY KEY, italian TEXT NOT NULL, engine TEXT NOT NULL, status TEXT NOT NULL)")
        for i in range(0,len(chosen),16):
            batch=chosen[i:i+16]
            batch=[(s,f) for s,f in batch if not db.execute("SELECT 1 FROM pilot_draft WHERE source_text=?",(s,)).fetchone()]
            accepted=[]
            for s,f in batch:
                if len(tok(s).input_ids)>512:
                    counts["too_long"]+=1
                else:
                    accepted.append((s,f))
            if not accepted:
                continue
            inputs=tok([s for s,f in accepted],return_tensors="pt",padding=True)
            with torch.inference_mode():
                pred=model.generate(**inputs,max_new_tokens=192,num_beams=2)
            result=tok.batch_decode(pred,skip_special_tokens=True)
            for (s,f),t in zip(accepted,result):
                t=t.strip()
                if not t:
                    counts["empty"]+=1
                    continue
                counts["generated"]+=1
                counts["linked_unit_occurrences"]+=f
                if s.casefold()==t.casefold():
                    counts["unchanged"]+=1
                if len(t)>max(40,4*len(s)):
                    counts["length_outliers"]+=1
                db.execute("INSERT OR REPLACE INTO pilot_draft VALUES (?,?,?,'MACHINE_DRAFT')",(s,t,args.model))
            db.commit()
        elapsed=time.monotonic()-start
        assert db.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
        # Export only translated adaptations, keyed by deterministic source hash.
        with args.draft_export.open("w",encoding="utf-8") as f:
            for s,t in db.execute("SELECT source_text,italian FROM pilot_draft ORDER BY source_text"):
                if int.from_bytes(hashlib.sha256(s.encode()).digest()[:8],"big")%args.shards==args.shard:
                    f.write(json.dumps({"source_sha256":hashlib.sha256(s.encode()).hexdigest(),"italian":t,"status":"MACHINE_DRAFT"},ensure_ascii=False)+"\n")
    report={"shard":args.shard,"shards":args.shards,"assigned_occurrences":sum(f for s,f in chosen),"status":"STAGING_ONLY","units":total,"unique_strings":len(rows),
        "deduplicated_occurrences":total-len(rows),"sample_size":len(chosen),
        "counts":dict(counts),"model_load_seconds":round(load_s,2),
        "inference_seconds":round(elapsed,2),
        "unique_strings_per_second":round(counts["generated"]/max(elapsed,0.001),3),
        "verified_translations":0,
        "limitations":["Exact-string deduplication may merge context-dependent senses; drafts are not final translations.",
        "Length and unchanged-string checks are diagnostics, not linguistic evaluation.",
        "Candidate gloss language and role remain unverified. No original source text exported; draft adaptations separately licensed."]}
    payload=json.dumps(report,indent=2)+"\n"
    args.report.write_text(payload)
    print(payload)
if __name__=="__main__":
    main()
