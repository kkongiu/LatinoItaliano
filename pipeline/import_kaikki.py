#!/usr/bin/env python3
"""Stage Kaikki records, classify senses, and link only unambiguous orthographic candidates."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sqlite3
import tempfile
from audit_kaikki import acquire,classify,digest
from import_tei import key

DDL="""
CREATE TABLE IF NOT EXISTS kaikki_record(
 id INTEGER PRIMARY KEY, source_line INTEGER NOT NULL UNIQUE,
 word TEXT NOT NULL, search_key TEXT NOT NULL, pos TEXT NOT NULL, raw_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS kaikki_sense(
 record_id INTEGER NOT NULL REFERENCES kaikki_record(id), ordinal INTEGER NOT NULL,
 kind TEXT NOT NULL, raw_json TEXT NOT NULL, PRIMARY KEY(record_id,ordinal)
);
CREATE TABLE IF NOT EXISTS kaikki_form_target(
 record_id INTEGER NOT NULL, ordinal INTEGER NOT NULL, target_word TEXT NOT NULL,
 target_key TEXT NOT NULL, raw_json TEXT NOT NULL,
 FOREIGN KEY(record_id,ordinal) REFERENCES kaikki_sense(record_id,ordinal)
);
CREATE INDEX IF NOT EXISTS kaikki_lookup ON kaikki_record(search_key,pos);
CREATE INDEX IF NOT EXISTS kaikki_target_lookup ON kaikki_form_target(target_key);
"""
def stage(path,dbpath):
    if dbpath.exists(): raise FileExistsError(dbpath)
    dbpath.parent.mkdir(parents=True,exist_ok=True)
    stats=Counter()
    try:
        with sqlite3.connect(dbpath) as db, path.open(encoding="utf-8") as f:
            db.execute("PRAGMA foreign_keys=ON")
            db.executescript(DDL)
            for n,line in enumerate(f,1):
                if not line.strip():continue
                r=json.loads(line)
                if r.get("lang_code")!="la" or not r.get("word"):continue
                word=r["word"]
                eid=db.execute("INSERT INTO kaikki_record(source_line,word,search_key,pos,raw_json) VALUES(?,?,?,?,?)",
                   (n,word,key(word),r.get("pos",""),line.rstrip("\n"))).lastrowid
                stats["records"]+=1
                for i,s in enumerate(r.get("senses",[])):
                    kind=classify(s)
                    db.execute("INSERT INTO kaikki_sense VALUES(?,?,?,?)",(eid,i,kind,json.dumps(s,ensure_ascii=False)))
                    stats["senses"]+=1; stats[kind]+=1
                    for target in s.get("form_of",[]):
                        if isinstance(target,dict) and isinstance(target.get("word"),str) and target["word"].strip():
                            w=target["word"]
                            db.execute("INSERT INTO kaikki_form_target VALUES(?,?,?,?,?)",
                                  (eid,i,w,key(w),json.dumps(target,ensure_ascii=False)))
                            stats["form_targets"]+=1
            if not stats["records"]: raise ValueError("No records")
            db.commit()
            fk=db.execute("PRAGMA foreign_key_check").fetchall()
            integrity=db.execute("PRAGMA integrity_check").fetchone()[0]
            assert not fk and integrity=="ok"
            assert db.execute("SELECT COUNT(*) FROM kaikki_sense").fetchone()[0]==stats["senses"]
            stats["distinct_gloss_keys"]=db.execute("SELECT COUNT(DISTINCT r.search_key) FROM kaikki_record r JOIN kaikki_sense s ON s.record_id=r.id WHERE kind='gloss_candidate'").fetchone()[0]
            stats["form_target_keys_without_gloss"]=db.execute("""SELECT count(DISTINCT f.target_key) FROM kaikki_form_target f WHERE NOT EXISTS(
                SELECT 1 FROM kaikki_record r JOIN kaikki_sense s ON s.record_id=r.id WHERE r.search_key=f.target_key AND s.kind='gloss_candidate')""").fetchone()[0]
        return {"source_sha256":digest(path),"counts":dict(stats),"db_bytes":dbpath.stat().st_size,"integrity":integrity,
                "limitations":["All source records retained in staging; no validated Italian definitions.",
                "Form targets are source assertions, not independently validated.",
                "Normalized target matches are not semantic links. Do not distribute staging database."]}
    except BaseException:
        dbpath.unlink(missing_ok=True);raise

def self_test():
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"f.jsonl"
        rows=[{"lang_code":"la","word":"rosa","pos":"noun","senses":[{"glosses":["rosa"]}]},{"lang_code":"la","word":"rosae","pos":"noun","senses":[{"form_of":[{"word":"rosa"}],"glosses":["forma"]}]}]
        path.write_text("\n".join(map(json.dumps,rows)),encoding="utf-8")
        r=stage(path,Path(d)/"f.sqlite")
        assert r["counts"]["records"]==2 and r["counts"]["senses"]==2
        assert r["counts"]["form_targets"]==1 and r["counts"]["form_target_keys_without_gloss"]==0
    print("Kaikki staging fixture PASS")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--self-test",action="store_true");p.add_argument("--output",type=Path)
    args=p.parse_args()
    if args.self_test: self_test();return
    if not args.output:p.error("--output required")
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"kaikki.jsonl";acquire(path);r=stage(path,Path(d)/"staging.sqlite")
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(r,indent=2)+"\n")
    print(json.dumps(r,indent=2))
if __name__=="__main__":main()
