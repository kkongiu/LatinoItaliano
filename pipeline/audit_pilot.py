#!/usr/bin/env python3
"""Measure source alignment of the frozen pilot, not translation quality."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import sqlite3
import tempfile
import xml.etree.ElementTree as ET
from audit_kaikki import classify, acquire
from audit_tei_ocr import tag, fetch, SOURCES
from import_tei import import_tei, key

def audit(db_path, kaikki_path, pilot_path):
    with pilot_path.open(encoding="utf-8") as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==100 and len({key(r["lemma"]) for r in rows})==100
    by_key={key(r["lemma"]):{**r,"kaikki_gloss_candidates":0,
                            "kaikki_surface_variants":set(),"ls_entries":0,
                            "ls_senses":0,"ls_citations":0} for r in rows}
    with kaikki_path.open(encoding="utf-8") as f:
        for line in f:
            if not line.strip(): continue
            row=json.loads(line)
            if row.get("lang_code")!="la": continue
            k=key(row.get("word",""))
            if k not in by_key: continue
            n=sum(classify(s)=="gloss_candidate" for s in row.get("senses",[]))
            if n:
                by_key[k]["kaikki_gloss_candidates"]+=n
                by_key[k]["kaikki_surface_variants"].add(row["word"])
    inventory=Counter()
    with sqlite3.connect(db_path) as db:
        for k,r in by_key.items():
            es=db.execute("SELECT id,lemma FROM entry WHERE search_key=?",(k,)).fetchall()
            r["ls_entries"]=len(es)
            r["ls_surface_variants"]=[s for _,s in es]
            for eid,_ in es:
                r["ls_senses"]+=db.execute("SELECT COUNT(*) FROM sense WHERE entry_id=?",(eid,)).fetchone()[0]
                r["ls_citations"]+=db.execute("SELECT COUNT(*) FROM tei_citation_raw WHERE entry_id=?",(eid,)).fetchone()[0]
                raw=db.execute("SELECT source_xml FROM tei_entry_raw WHERE entry_id=?",(eid,)).fetchone()[0]
                inventory.update(tag(e) for e in ET.fromstring(raw).iter())
    results=list(by_key.values())
    for r in results:
        r["kaikki_surface_variants"]=sorted(r["kaikki_surface_variants"])
    return {"pilot_count":len(results),
            "ls_match":sum(r["ls_entries"]>0 for r in results),
            "kaikki_gloss_match":sum(r["kaikki_gloss_candidates"]>0 for r in results),
            "both_match":sum(r["ls_entries"]>0 and r["kaikki_gloss_candidates"]>0 for r in results),
            "ls_sense_elements":sum(r["ls_senses"] for r in results),
            "ls_citation_elements":sum(r["ls_citations"] for r in results),
            "ls_tag_inventory":dict(inventory.most_common()),
            "missing_ls":[r["lemma"] for r in results if not r["ls_entries"]],
            "missing_kaikki":[r["lemma"] for r in results if not r["kaikki_gloss_candidates"]],
            "rows":results,"limitations":["Normalized matches are candidates, not verified equivalences.",
                                         "Fixed editorial sample, not frequency-representative.",
                                         "No translations or citations validated."]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        raw=Path(d)/"ls.xml"
        k=Path(d)/"kaikki.jsonl"
        db=Path(d)/"staging.sqlite"
        fetch(SOURCES["ls1"],raw)
        acquire(k)
        import_tei(raw,db)
        r=audit(db,k,Path(__file__).with_name("pilot100.csv"))
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        print(json.dumps({k:v for k,v in r.items() if k!="rows"},ensure_ascii=False,indent=2))
if __name__=="__main__":
    main()
