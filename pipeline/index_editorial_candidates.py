#!/usr/bin/env python3
"""Index source locators for the full pilot in editorial staging, never assign senses automatically."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sqlite3
import tempfile
from build_editorial_review import assemble
from extract_pilot_candidates import extract
from audit_tei_ocr import fetch, SOURCES, metadata
from audit_kaikki import acquire, classify, audit as audit_kaikki, URL
from import_tei import key

LS_SHA="421782f2b444f2705077745e7b0455314bb0ebaee3d66acf0110f88e4b5a121c"
K_SHA="b6c6ea08ed3fc6defa8d8b69cf5d65da6b09e4c24e347692aeea2a6351ead8cb"
DDL="""
CREATE TABLE editorial_source_candidate(
 id INTEGER PRIMARY KEY,
 document_id INTEGER NOT NULL REFERENCES source_document(id),
 normalized_key TEXT NOT NULL, source_entry_key TEXT NOT NULL,
 entry_locator TEXT NOT NULL, locator TEXT NOT NULL,
 role TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'candidate' CHECK(status='candidate'),
 UNIQUE(document_id,locator,role)
);
CREATE INDEX editorial_candidate_key_idx ON editorial_source_candidate(normalized_key);
"""

def register(db,k,title,url,sha,license_label):
    return db.execute("""INSERT INTO source_document(source_key,title,url,version_label,sha256,license_label,attribution,redistribution_status)
     VALUES(?,?,?,?,?,?,?,'pending')""",(k,title,url,"audited snapshot SHA-256",sha,license_label,title)).lastrowid

def index(db_path,ls_path,k_path,candidate_path):
    ls_meta=metadata(ls_path);k_meta=metadata(k_path)
    if ls_meta["sha256"]!=LS_SHA:
        raise ValueError("LS snapshot changed: "+ls_meta["sha256"])
    # Kaikki is a rolling export. Audit the actual new snapshot in full before
    # constructing entirely new locators; never reuse old line numbers.
    kaudit=audit_kaikki(k_path)
    if kaudit["sha256"]!=k_meta["sha256"]:
        raise ValueError("Kaikki snapshot changed during audit")
    changed=k_meta["sha256"]!=K_SHA
    if changed:
        print("Kaikki rolling snapshot changed:",K_SHA,"->",k_meta["sha256"])
    if kaudit["counts"]["latin_records"]<80000 or kaudit["counts"]["gloss_candidate"]<9000:
        raise ValueError("Unexpected Kaikki inventory; inspect source before continuing")
    with sqlite3.connect(db_path) as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript(DDL)
        keys={r[0] for r in db.execute("SELECT DISTINCT search_key FROM entry")}
        ls=register(db,"ls-perseus","Lewis & Short / Perseus",SOURCES["ls1"],LS_SHA,"CC BY-SA 4.0; release attribution pending")
        kk=register(db,"kaikki-it-la","Wikizionario italiano via Kaikki",URL,k_meta["sha256"],"CC BY-SA 4.0 / GFDL; exceptions and attribution pending")
        extraction=extract(ls_path,keys,candidate_path)
        def insert(row):
            db.execute("INSERT INTO editorial_source_candidate(document_id,normalized_key,source_entry_key,entry_locator,locator,role) VALUES(?,?,?,?,?,?)",row)
        with candidate_path.open(encoding="utf-8") as f:
            for line in f:
                r=json.loads(line)
                insert((ls,r["normalized_key"],r["entry_key"],r["entry_locator"],r["locator"],r["role"]))
        with k_path.open(encoding="utf-8") as f:
            for n,line in enumerate(f,1):
                if not line.strip():continue
                r=json.loads(line)
                if r.get("lang_code")!="la":continue
                k=key(r.get("word",""))
                if k not in keys:continue
                for i,s in enumerate(r.get("senses",[])):
                    if classify(s)=="gloss_candidate":
                        insert((kk,k,r["word"],f"line/{n}",f"line/{n}/senses/{i}","italian_gloss_candidate"))
        # Preserve homonym ambiguity: these are key-level candidates, not links to a particular sense.
        db.execute("""UPDATE editorial_review SET task='compare_lexical_candidates_and_verify_sense'
            WHERE task='find_source_and_verify_sense' AND EXISTS(
              SELECT 1 FROM sense s JOIN entry e ON e.id=s.entry_id
              JOIN editorial_source_candidate c ON c.normalized_key=e.search_key
              WHERE s.id=editorial_review.sense_id)""")
        assert db.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
        assert db.execute("SELECT count(*) FROM sense_source").fetchone()[0]==0
        assert db.execute("SELECT count(*) FROM sense_text WHERE review_status='reviewed'").fetchone()[0]==0
        result={"source_snapshots":{"ls":ls_meta,"kaikki":k_meta},"kaikki_previous_sha256":K_SHA,"kaikki_changed":changed,"kaikki_full_reaudit":{"counts":kaudit["counts"],"distinct_surface_words":kaudit["distinct_surface_words"],"distinct_gloss_candidate_words":kaudit["distinct_gloss_candidate_words"]},"headwords":len(keys),
         "source_coverage":{str(k):n for k,n in db.execute("SELECT d.source_key,count(DISTINCT c.normalized_key) FROM editorial_source_candidate c JOIN source_document d ON d.id=c.document_id GROUP BY d.source_key")},
         "candidate_counts":dict(db.execute("SELECT role,count(*) FROM editorial_source_candidate GROUP BY role")),
         "review_tasks":dict(db.execute("SELECT task,count(*) FROM editorial_review GROUP BY task")),
         "verified_senses":0,"integrity":"ok","release_status":"EDITORIAL_STAGING_ONLY",
         "limitations":["Locators only: no source text retained in candidate table.","Normalized keys do not establish homonym identity or equivalence of senses.","No translation or citation validated; no release promotion."]}
        return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--report",type=Path,required=True);args=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        d=Path(d);db=d/"review.sqlite";ls=d/"ls.xml";kk=d/"kaikki.jsonl"
        fetch(SOURCES["ls1"],ls);acquire(kk);assemble(db)
        r=index(db,ls,kk,d/"ls-candidates.jsonl")
    args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(json.dumps(r,indent=2)+"\n")
    print(json.dumps(r,indent=2))
if __name__=="__main__":main()
