#!/usr/bin/env python3
"""Consolidate B074.2 drafts; preserve source identity and review flags."""
import argparse
import hashlib
import json
import sqlite3
from pathlib import Path
from collections import Counter

def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()

def consolidate(queue, evidence, artifacts, output):
    if output.exists():
        raise FileExistsError(output)
    drafts={}
    reports=[]
    for shard in range(16):
        folder=artifacts/f"b074-mass-shard-{shard}"
        report=json.loads((folder/"report.json").read_text())
        if report["shard"]!=shard or report["shards"]!=16:
            raise ValueError("Wrong shard report")
        reports.append(report)
        n=0
        for line in (folder/"drafts.jsonl").open(encoding="utf-8"):
            row=json.loads(line)
            h=row["source_sha256"]
            t=row["italian"].strip()
            if len(h)!=64 or int(h[:16],16)%16!=shard or h in drafts or not t or row["status"]!="MACHINE_DRAFT":
                raise ValueError("Invalid or duplicate draft")
            drafts[h]=t
            n+=1
        if n!=report["counts"]["generated"]:
            raise ValueError("Shard count mismatch")
    with sqlite3.connect(queue.resolve().as_uri()+"?mode=ro",uri=True) as src:
        src.execute("ATTACH DATABASE ? AS ls",(evidence.resolve().as_uri()+"?mode=ro",))
        rows=src.execute("""SELECT u.id,u.sense_id,u.entry_id,u.locator,u.ordinal,u.source_text,e.lemma,e.search_key
          FROM unit u JOIN ls.entry e ON e.id=u.entry_id
          JOIN ls.sense s ON s.id=u.sense_id AND s.entry_id=u.entry_id
          JOIN ls.sense_source ss ON ss.sense_id=s.id AND ss.locator=u.locator""")
        expected=src.execute("SELECT count(*) FROM unit").fetchone()[0]
        expected_unique=src.execute("SELECT count(DISTINCT source_text) FROM unit").fetchone()[0]
        output.parent.mkdir(parents=True,exist_ok=True)
        with sqlite3.connect(output) as dst:
            dst.execute("PRAGMA foreign_keys=ON")
            dst.executescript("""
            CREATE TABLE draft(source_sha256 TEXT PRIMARY KEY, italian TEXT NOT NULL, flags TEXT NOT NULL, status TEXT NOT NULL);
            CREATE TABLE association(unit_id TEXT PRIMARY KEY, sense_id INTEGER NOT NULL, entry_id INTEGER NOT NULL,
                locator TEXT NOT NULL, ordinal INTEGER NOT NULL, lemma TEXT NOT NULL, search_key TEXT NOT NULL,
                source_sha256 TEXT NOT NULL REFERENCES draft(source_sha256), UNIQUE(sense_id,ordinal));
            CREATE INDEX association_key ON association(search_key);
            CREATE INDEX association_sense ON association(sense_id);
            CREATE TABLE metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL);
            """)
            seen=set()
            counts=Counter()
            for uid,sid,eid,loc,ordinal,s,lemma,key in rows:
                counts["queue_rows"]+=1
                h=digest(s)
                seen.add(h)
                if h not in drafts:
                    counts["missing_occurrences"]+=1
                    continue
                t=drafts[h]
                flags=[]
                if s.casefold()==t.casefold(): flags.append("UNCHANGED")
                if len(t)>max(40,4*len(s)): flags.append("LENGTH_OUTLIER")
                dst.execute("INSERT OR IGNORE INTO draft VALUES (?,?,?,?)",(h,t,",".join(flags),"MACHINE_DRAFT"))
                dst.execute("INSERT INTO association VALUES (?,?,?,?,?,?,?,?)",(uid,sid,eid,loc,ordinal,lemma,key,h))
            if counts["queue_rows"]!=expected or len(seen)!=expected_unique or set(drafts)-seen:
                raise ValueError("Source reconciliation failed")
            if sum(r["sample_size"] for r in reports)!=expected_unique or sum(r["assigned_occurrences"] for r in reports)!=expected:
                raise ValueError("Partition coverage mismatch")
            dst.executemany("INSERT INTO metadata VALUES (?,?)",[
                ("source","Lewis & Short (1879), Perseus Digital Library"),
                ("source_revision","1c34cdf756c63cf37db61bd366d733431dbd7aa0"),
                ("translation_run","49030842892"),("license","CC BY-SA 4.0"),
                ("status","MACHINE_DRAFT; not independently validated")])
            for name,query in {
                "drafts":"SELECT count(*) FROM draft",
                "associated_units":"SELECT count(*) FROM association",
                "covered_senses":"SELECT count(DISTINCT sense_id) FROM association",
                "covered_entries":"SELECT count(DISTINCT entry_id) FROM association",
                "covered_search_keys":"SELECT count(DISTINCT search_key) FROM association",
                "flagged_drafts":"SELECT count(*) FROM draft WHERE flags<>''",
                "unchanged":"SELECT count(*) FROM draft WHERE flags LIKE '%UNCHANGED%'",
                "length_outliers":"SELECT count(*) FROM draft WHERE flags LIKE '%LENGTH_OUTLIER%'",
                "flagged_occurrences":"SELECT count(*) FROM association a JOIN draft d USING(source_sha256) WHERE d.flags<>''"
            }.items():
                counts[name]=dst.execute(query).fetchone()[0]
            if counts["drafts"]!=len(drafts) or counts["associated_units"]+counts["missing_occurrences"]!=expected:
                raise ValueError("Output reconciliation failed")
            if dst.execute("PRAGMA integrity_check").fetchone()[0]!="ok" or dst.execute("PRAGMA foreign_key_check").fetchone():
                raise ValueError("Database integrity failure")
    return {"status":"MACHINE_DRAFT","expected_units":expected,"expected_unique":expected_unique,
        "missing_unique":expected_unique-len(drafts),"verified_translations":0,
        "counts":dict(counts),"integrity":"ok"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("queue","evidence","artifacts","output","report"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    result=consolidate(a.queue,a.evidence,a.artifacts,a.output)
    payload=json.dumps(result,indent=2)+"\n"
    a.report.write_text(payload)
    print(payload)
if __name__=="__main__":
    main()
