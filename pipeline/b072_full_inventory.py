#!/usr/bin/env python3
"""Full B071 candidate inventory, isolated from release database."""
import argparse
import json
import sqlite3
import tempfile
from pathlib import Path
from b071_inventory import ROOT, acquire, lila_inventory, ls_inventory, compare

def populate(db, original, lila, common, ls):
    db.execute("""CREATE TABLE candidate (
        search_key TEXT PRIMARY KEY, original INTEGER NOT NULL,
        lila_label INTEGER NOT NULL, lila_common INTEGER NOT NULL,
        lewis_short INTEGER NOT NULL, eligible INTEGER NOT NULL,
        validation TEXT NOT NULL DEFAULT 'UNREVIEWED'
    ) WITHOUT ROWID""")
    universe = original | lila | common | ls
    db.executemany("INSERT INTO candidate VALUES (?,?,?,?,?,?,'UNREVIEWED')",
        ((k, int(k in original), int(k in lila), int(k in common),
          int(k in ls), int(k in original or k in common or k in ls))
         for k in sorted(universe)))
    db.execute("CREATE INDEX candidate_priority ON candidate(eligible,original,lila_common,lewis_short)")
    db.execute("CREATE TABLE source_manifest (source TEXT PRIMARY KEY, metadata TEXT NOT NULL)")
    total, eligible, overlap = db.execute(
        "SELECT count(*),sum(eligible),sum(lila_common*lewis_short) FROM candidate").fetchone()
    if (total, eligible, overlap) != (len(universe),len(original|common|ls),len(common&ls)):
        raise ValueError("Inventory reconciliation failed")
    return {"all_label_keys_imported":total,"eligible_candidate_keys":eligible,
            "additional_noneligible_label_keys":total-eligible,
            "new_eligible_keys":eligible-len(original),"dual_source_keys":overlap}

def self_test():
    with sqlite3.connect(":memory:") as db:
        r=populate(db, {"a"}, {"a","b","c","d"}, {"b","c"}, {"c","e"})
        assert r["all_label_keys_imported"] == 5
        assert r["eligible_candidate_keys"] == 4
        assert r["dual_source_keys"] == 1
        assert db.execute("SELECT validation FROM candidate WHERE search_key='d'").fetchone() == ("UNREVIEWED",)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",type=Path,required=True)
    p.add_argument("--staging",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    args=p.parse_args()
    self_test()
    if args.staging.resolve() == args.db.resolve() or args.staging.exists():
        raise ValueError("Use a new staging database, never overwrite baseline")
    with sqlite3.connect(args.db.resolve().as_uri()+"?mode=ro",uri=True) as db:
        original={x[0] for x in db.execute("SELECT DISTINCT search_key FROM entry")}
        if not original or db.execute("SELECT count(*) FROM source_document").fetchone()[0]:
            raise ValueError("Expected original-only baseline")
    specs={s["key"]:s for s in json.loads((ROOT/"data/licenses/b071-snapshots.json").read_text())["sources"]}
    with tempfile.TemporaryDirectory(prefix="b072-") as tmp:
        lp,lm=acquire(specs["lila-lemma-bank"],Path(tmp))
        sp,sm=acquire(specs["perseus-ls"],Path(tmp))
        lila,common,lc=lila_inventory(lp)
        ls,sc=ls_inventory(sp)
    args.staging.parent.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(args.staging) as db:
        result=populate(db,original,lila,common,ls)
        db.executemany("INSERT INTO source_manifest VALUES (?,?)",
                       ((m["source"],json.dumps(m)) for m in (lm,sm)))
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("SQLite integrity check failed")
    report={"status":"STAGING_ONLY","inventory":result,"comparison":compare(original,lila,common,ls),
            "sources":[lm,sm],"sqlite_integrity":"ok","self_test":"passed",
            "limitations":["Normalized keys, not individual homonym identities or written aliases.",
            "No new Italian translations or linguistic validation.",
            "Staging database must not be published while source approvals are pending."]}
    args.report.parent.mkdir(parents=True,exist_ok=True)
    payload=json.dumps(report,indent=2,ensure_ascii=False)+"\n"
    args.report.write_text(payload,encoding="utf-8")
    print(payload)
if __name__=="__main__":
    main()
