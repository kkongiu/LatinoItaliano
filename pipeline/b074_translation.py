#!/usr/bin/env python3
"""Extract evidence-bound translation units; optional local translation backend."""
import argparse
import hashlib
import json
import sqlite3
import xml.etree.ElementTree as ET
from pathlib import Path
from audit_tei_ocr import tag

SKIP={"cit","quote","bibl","ref","sense","orth","gramGrp","etym","note"}
GLOSS={"hi","gloss","def","tr"}
def units(node):
    # Only explicitly marked gloss/definition or italic text; never use citations.
    for child in node:
        t=tag(child)
        if t in SKIP:
            continue
        if t in GLOSS:
            if t=="hi" and child.get("rend","").lower() not in ("ital","italic","italics","i"):
                continue
            lang=child.get("{http://www.w3.org/XML/1998/namespace}lang",child.get("lang",""))
            if lang and lang not in ("en","eng"):
                continue
            if any(tag(x) in SKIP for x in child.iter() if x is not child):
                continue
            s=" ".join("".join(child.itertext()).split())
            if s and any(c.isalpha() for c in s):
                yield s
        else:
            yield from units(child)

def senses(node,path=()):
    for i,child in enumerate(node):
        t=tag(child)
        p=path+(f"{t}[{i}]",)
        if t=="sense":
            yield "/".join(p),list(dict.fromkeys(units(child)))
        yield from senses(child,p)

def self_test():
    e=ET.fromstring('<entry><sense><hi rend="ital">to love</hi><cit><hi rend="ital">not a gloss</hi></cit><sense><gloss>to like</gloss></sense></sense></entry>')
    assert list(senses(e))==[("sense[0]",["to love"]),("sense[0]/sense[2]",["to like"])]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    p.add_argument("--model",help="Optional local English-Italian Marian model directory")
    args=p.parse_args()
    self_test()
    if args.output.exists() or args.output.resolve()==args.source.resolve():
        raise ValueError("Use a new output database")
    with sqlite3.connect(args.source.resolve().as_uri()+"?mode=ro",uri=True) as src, sqlite3.connect(args.output) as dst:
        dst.execute("""CREATE TABLE unit(id TEXT PRIMARY KEY, sense_id INTEGER NOT NULL,
            entry_id INTEGER NOT NULL, locator TEXT NOT NULL, ordinal INTEGER NOT NULL,
            source_text TEXT NOT NULL, italian TEXT, engine TEXT,
            status TEXT NOT NULL DEFAULT 'UNREVIEWED_SOURCE',
            UNIQUE(sense_id,ordinal))""")
        mapping={loc:(sid,eid) for loc,sid,eid in src.execute("SELECT ss.locator,s.id,s.entry_id FROM sense_source ss JOIN sense s ON s.id=ss.sense_id")}
        covered=set()
        seen=set()
        for eid,xml,loc in src.execute("SELECT r.entry_id,r.source_xml,e.locator FROM tei_entry_raw r JOIN entry_source e ON e.entry_id=r.entry_id"):
            for path,glosses in senses(ET.fromstring(xml)):
                locator=loc+"/"+path
                sid,owner=mapping[locator]
                if owner!=eid or sid in seen:
                    raise ValueError("Sense locator mismatch")
                seen.add(sid)
                for i,gloss in enumerate(glosses):
                    uid=hashlib.sha256((locator+"|"+str(i)+"|"+gloss).encode()).hexdigest()
                    dst.execute("INSERT INTO unit(id,sense_id,entry_id,locator,ordinal,source_text) VALUES (?,?,?,?,?,?)",(uid,sid,eid,locator,i,gloss))
                    covered.add(sid)
        if len(seen)!=len(mapping):
            raise ValueError("Sense coverage reconciliation failed")
        if args.model:
            from transformers import MarianMTModel, MarianTokenizer
            import torch
            tok=MarianTokenizer.from_pretrained(args.model,local_files_only=True)
            model=MarianMTModel.from_pretrained(args.model,local_files_only=True).eval()
            cur=dst.execute("SELECT id,source_text FROM unit ORDER BY id")
            while batch:=cur.fetchmany(32):
                inputs=tok([x[1] for x in batch],return_tensors="pt",padding=True)
                if inputs.input_ids.shape[1]>512:
                    continue
                with torch.inference_mode():
                    pred=model.generate(**inputs,max_new_tokens=256)
                translations=tok.batch_decode(pred,skip_special_tokens=True)
                dst.executemany("UPDATE unit SET italian=?,engine=?,status='MACHINE_DRAFT' WHERE id=?",
                    ((t,args.model,uid) for (uid,s),t in zip(batch,translations) if t.strip()))
        count,translated=dst.execute("SELECT count(*),count(italian) FROM unit").fetchone()
        if dst.execute("PRAGMA integrity_check").fetchone()[0]!="ok":
            raise ValueError("Integrity check failed")
    report={"status":"STAGING_ONLY","source_senses":len(seen),"senses_with_candidate_gloss":len(covered),
        "senses_without_candidate_gloss":len(seen)-len(covered),"translation_units":count,
        "machine_drafts":translated,"verified_translations":0,"self_test":"passed",
        "limitations":["Italic markup is only a heuristic; source language and gloss role require review.",
                       "No translation backend runs unless a local model is supplied.",
                       "No source text or draft translations exported."]}
    payload=json.dumps(report,indent=2)+"\n"
    args.report.write_text(payload)
    print(payload)
if __name__=="__main__":
    main()
