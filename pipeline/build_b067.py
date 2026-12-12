#!/usr/bin/env python3
"""B067: classical examples as distinct, sense-linked original translations."""
import argparse,json,os,sqlite3,tempfile
from pathlib import Path
from contextlib import closing
from build_b065 import build as previous
from build_sense_review_packets import tasks
from audit_b067 import FILE
from release_audit import audit
def build(output):
    if output.exists():raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    data=json.loads(FILE.read_text())
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        path=Path(tmp)/"demo.sqlite";r=previous(path)
        with closing(sqlite3.connect(path)) as db:
            db.execute("PRAGMA foreign_keys=ON")
            old=tasks(db);ids=dict(db.execute("SELECT draft_id,entry_id FROM draft_identity"))
            with db:
                db.execute("""CREATE TABLE classical_example(sense_id INTEGER NOT NULL REFERENCES sense(id),fingerprint TEXT NOT NULL,author TEXT NOT NULL,work TEXT NOT NULL,locus TEXT NOT NULL,latin TEXT NOT NULL,italian TEXT NOT NULL,status TEXT NOT NULL,PRIMARY KEY(sense_id,author,work,locus,latin))""")
                for e in data["examples"]:
                    t=old[f'{e["id"]}:{e["order"]}'];assert t["gloss"]==e["expected_gloss"],e
                    assert e["status"]=="pending_independent_review" and e["latin"] and e["italian"]
                    sid=db.execute("SELECT id FROM sense WHERE entry_id=? AND sort_order=?",(ids[e["id"]],e["order"])).fetchone()[0]
                    s=data["sources"][e["source"]]
                    db.execute("INSERT INTO classical_example VALUES(?,?,?,?,?,?,?,?)",(sid,t["fingerprint"],s["author"],s["work"],e["locus"],e["latin"],e["italian"],e["status"]))
                db.execute("UPDATE build_metadata SET value='biennio-b067-original-draft' WHERE key='demo_version'")
            assert tasks(db)==old and not db.execute("PRAGMA foreign_key_check").fetchall()
            assert db.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
            assert not db.execute("SELECT count(*) FROM source_document").fetchone()[0]
            r["classical_associations"]=db.execute("SELECT count(*) FROM classical_example").fetchone()[0]
        assert not audit(path)["release_ready"]
        os.link(path,output)
    return r
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--db",type=Path,required=True);a=p.parse_args()
    print(json.dumps(build(a.db),ensure_ascii=False))
