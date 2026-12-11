#!/usr/bin/env python3
"""Build a test-only Italian draft dictionary, not a release artifact."""
import argparse
import csv
import json
from pathlib import Path
import sqlite3
import tempfile
from import_tei import key

ROOT=Path(__file__).resolve().parents[1]
PILOT=ROOT/"pipeline/pilot100.csv"
DRAFT=ROOT/"data/pilot/draft-v0.jsonl"
SCHEMA=ROOT/"pipeline/schema.sql"

def build(output):
    with PILOT.open(encoding="utf-8") as f:
        expected={r["lemma"] for r in csv.DictReader(f)}
    rows=[json.loads(line) for line in DRAFT.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(expected)==100
    assert {r["lemma"] for r in rows}==expected
    assert len({r["id"] for r in rows})==len(rows)
    if output.exists(): raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    try:
        with sqlite3.connect(output) as db:
            db.execute("PRAGMA foreign_keys=ON")
            db.executescript(SCHEMA.read_text(encoding="utf-8"))
            db.execute("CREATE TABLE draft_identity(entry_id INTEGER PRIMARY KEY REFERENCES entry(id),draft_id TEXT NOT NULL UNIQUE)")
            db.execute("CREATE TABLE build_metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL)")
            db.executemany("INSERT INTO build_metadata VALUES(?,?)",[("release_status","DEMONSTRATION_ONLY"),("editorial_status","draft"),("source_verification","none")])
            for row in rows:
                assert row["review_status"]=="draft" and row["origin"]=="original_editorial_draft"
                assert not row["verified_source_locators"]
                assert row["pos"]!="forma verbale"
                eid=db.execute("INSERT INTO entry(lemma,search_key,pos,paradigm,review_status) VALUES(?,?,?,?,'draft')",
                              (row["lemma"],key(row["lemma"]),row["pos"],row["paradigm"])).lastrowid
                db.execute("INSERT INTO draft_identity VALUES(?,?)",(eid,row["id"]))
                assert row["senses"]
                for i,s in enumerate(row["senses"],1):
                    assert s["order"]==i and s["status"]=="draft" and s["gloss"].strip()
                    sid=db.execute("INSERT INTO sense(entry_id,sort_order,review_status) VALUES(?,?,'draft')",(eid,i)).lastrowid
                    db.execute("INSERT INTO sense_text(sense_id,lang,text,text_role,review_status) VALUES(?,'it',?,'editorial','draft')",(sid,s["gloss"]))
            assert not db.execute("PRAGMA foreign_key_check").fetchall()
            assert db.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
            assert db.execute("SELECT COUNT(*) FROM entry WHERE search_key=?",(key("cum"),)).fetchone()[0]==2
            assert db.execute("SELECT COUNT(*) FROM entry WHERE search_key=?",(key("jus"),)).fetchone()[0]==2
            assert db.execute("SELECT COUNT(*) FROM entry WHERE search_key=?",(key("vis"),)).fetchone()[0]==1
            assert db.execute("SELECT COUNT(*) FROM sense_text WHERE review_status='reviewed'").fetchone()[0]==0
            stats={"headwords":len(expected),"draft_records":len(rows),
                   "draft_gloss_groups":db.execute("SELECT COUNT(*) FROM sense_text").fetchone()[0],
                   "verified_italian_definitions":0,"integrity":"ok","release_status":"DEMONSTRATION_ONLY",
                   "limitations":["Independent draft, not source-aligned or validated.",
                    "Not comprehensive dictionary entries; no verified citations, frequency or curriculum labels.",
                    "No automatic promotion to release."]}
        stats["db_bytes"]=output.stat().st_size
        return stats
    except BaseException:
        output.unlink(missing_ok=True)
        raise

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",type=Path)
    p.add_argument("--report",type=Path)
    args=p.parse_args()
    if args.db:
        stats=build(args.db)
    else:
        with tempfile.TemporaryDirectory() as d:
            stats=build(Path(d)/"pilot.sqlite")
    if args.report:
        args.report.parent.mkdir(parents=True,exist_ok=True)
        args.report.write_text(json.dumps(stats,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(stats,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
