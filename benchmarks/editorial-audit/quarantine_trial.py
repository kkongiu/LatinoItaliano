"""Reversible B130 audit copy only. Never writes to the original."""
import argparse, collections, hashlib, json, sqlite3
from pathlib import Path
from off_domain_drafts import audit

PIN="681b6646053c7d9c2bc17864736b15ccf9d9388f67f7ef839d7ef9f97084796d"
TAG="x-audit-quarantine"
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline",type=Path)
    parser.add_argument("sandbox_copy",type=Path)
    args=parser.parse_args()
    with args.baseline.open("rb") as f:
        assert hashlib.file_digest(f,"sha256").hexdigest()==PIN, "wrong baseline"
    args.sandbox_copy.touch(exist_ok=False)
    read=sqlite3.connect(args.baseline.resolve().as_uri()+"?mode=ro",uri=True)
    copy=sqlite3.connect(args.sandbox_copy.resolve().as_uri() + "?mode=rw", uri=True)
    read.backup(copy)
    copy.execute("PRAGMA foreign_keys=ON")
    evidence=audit(read)
    rows=evidence.pop("rows")
    assert len(rows)==428 and len(evidence["text_groups"])==7 and evidence["status_counts"]=={"draft":428}
    assert read.execute("select count(*) from sense_text where lang=?",(TAG,)).fetchone()==(0,)
    with copy:
        for x in rows:
            cur=copy.execute("update sense_text set lang=? where id=? and lang='it' and review_status='draft' and text_role='translation'",
                (TAG,x["row_id"]))
            assert cur.rowcount==1
    assert copy.execute("pragma quick_check").fetchall()==[("ok",)]
    assert not copy.execute("pragma foreign_key_check").fetchall()
    assert audit(copy)["candidate_rows"]==0
    copy.execute("attach database ? as baseline",(args.baseline.resolve().as_uri()+"?mode=ro",))
    # Row counts are not enough: inspect both directions of differences, keeping every field except lang identical.
    q="select id,sense_id,text,text_role,review_status,document_id,locator from "
    for a,b in (("main","baseline"),("baseline","main")):
        assert not copy.execute(q+a+".sense_text except "+q+b+".sense_text limit 1").fetchone()
    assert copy.execute("select count(*) from main.sense_text where lang=?",(TAG,)).fetchone()==(428,)
    for table in ("entry","sense","form","morphology_form","source_document"):
        for a,b in (("main","baseline"),("baseline","main")):
            assert not copy.execute(f"select * from {a}.{table} except select * from {b}.{table} limit 1").fetchone()
    n=copy.execute("""select count(*) from (select distinct e.id from entry e join sense s on s.entry_id=e.id
        join sense_text t on t.sense_id=s.id where t.lang=? and not exists
        (select 1 from sense s2 join sense_text t2 on t2.sense_id=s2.id where s2.entry_id=e.id and t2.lang='it'))""",
        (TAG,)).fetchone()[0]
    print(json.dumps({**evidence,"entries_without_remaining_italian_text":n},sort_keys=True,indent=2))
if __name__=="__main__":
    main()
