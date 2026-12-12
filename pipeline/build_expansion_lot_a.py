#!/usr/bin/env python3
"""Build original editorial expansion A, never import external glosses or promote review."""
import argparse,json,sqlite3,tempfile
from collections import Counter
from pathlib import Path
from build_editorial_v1 import ROOT,apply
from build_sense_review_packets import tasks
from import_tei import key

LOT=ROOT/"data/expansion/lot-a-original.jsonl"

def load_lot(path=LOT):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]

def validate(rows,pilot_keys):
    ids=set();identities=set();keys=set()
    for r in rows:
        ident=r["id"];k=key(r["lemma"]);signature=(k,r["pos"],r["paradigm"])
        if not ident.startswith("l07-a-") or ident in ids or signature in identities:
            raise ValueError("invalid or duplicate identity")
        if not k or k in pilot_keys:raise ValueError("pilot collision or empty key")
        if r["review_status"]!="draft" or r["origin"]!="original_editorial_draft" or r["verified_source_locators"]:
            raise ValueError("only original unreviewed content permitted")
        if not r["pos"].strip() or not r["paradigm"].strip() or not r["senses"]:raise ValueError("incomplete draft")
        for i,s in enumerate(r["senses"],1):
            if s["order"]!=i or s["status"]!="draft" or not s["gloss"].strip():raise ValueError("invalid draft sense")
        ids.add(ident);identities.add(signature);keys.add(k)
    if len(keys)!=100 or len(ids)!=104:raise ValueError("unexpected lot A coverage")
    return keys

def build(output,rows):
    if output.exists():raise FileExistsError(output)
    delta=json.loads((ROOT/"data/pilot/editorial-delta-v3.json").read_text())
    pilot={key(json.loads(l)["lemma"]) for l in (ROOT/"data/pilot/draft-v0.jsonl").read_text().splitlines() if l.strip()}
    keys=validate(rows,pilot)
    base=apply(output,delta)
    try:
        with sqlite3.connect(output) as db:
            db.execute("PRAGMA foreign_keys=ON")
            before=tasks(db)
            db.execute("CREATE TABLE expansion_lot(entry_id INTEGER PRIMARY KEY REFERENCES entry(id),lot_id TEXT NOT NULL,review_state TEXT NOT NULL CHECK(review_state='pending_independent_review'))")
            for r in rows:
                eid=db.execute("INSERT INTO entry(lemma,search_key,pos,paradigm,review_status) VALUES(?,?,?,?,'draft')",
                    (r["lemma"],key(r["lemma"]),r["pos"],r["paradigm"])).lastrowid
                db.execute("INSERT INTO draft_identity VALUES(?,?)",(eid,r["id"]))
                db.execute("INSERT INTO expansion_lot VALUES(?,'A','pending_independent_review')",(eid,))
                for s in r["senses"]:
                    sid=db.execute("INSERT INTO sense(entry_id,sort_order,review_status) VALUES(?,?,'draft')",(eid,s["order"])).lastrowid
                    db.execute("INSERT INTO sense_text(sense_id,lang,text,text_role,review_status) VALUES(?,'it',?,'editorial','draft')",(sid,s["gloss"]))
                    db.execute("INSERT INTO editorial_sense_queue VALUES(?,'new_proposal')",(sid,))
            db.execute("INSERT INTO build_metadata VALUES('expansion_lot','A-original-draft')")
            after=tasks(db)
            assert all(after[k]==v for k,v in before.items())
            assert db.execute("PRAGMA integrity_check").fetchall()==[("ok",)]
            assert not db.execute("PRAGMA foreign_key_check").fetchall()
            assert db.execute("SELECT count(*) FROM sense_source").fetchone()[0]==0
            assert db.execute("SELECT count(*) FROM sense_text WHERE review_status='reviewed'").fetchone()[0]==0
            assert db.execute("SELECT count(*) FROM entry WHERE review_status<>'draft'").fetchone()[0]==0
            homonyms={k:n for k,n in db.execute("SELECT e.search_key,count(*) FROM entry e JOIN expansion_lot x ON x.entry_id=e.id GROUP BY e.search_key HAVING count(*)>1")}
            assert set(homonyms)=={"lego","populus","liber","latus"}
            return {"pilot_unchanged":True,"pilot_keys":base["lemma_keys"],"new_keys":len(keys),
                "total_keys":len(pilot|keys),"new_identities":len(rows),"total_identities":base["draft_identities"]+len(rows),
                "new_senses":len(after)-len(before),"total_senses":len(after),"new_homonym_keys":len(homonyms),
                "review_tasks":len(after),"reviewed_senses":0,"integrity":"ok","release_status":"EDITORIAL_STAGING_ONLY",
                "pos_counts":dict(Counter(r["pos"] for r in rows))}
    except BaseException:
        output.unlink(missing_ok=True)
        raise
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--db",type=Path);args=p.parse_args()
    if args.db:result=build(args.db,load_lot())
    else:
        with tempfile.TemporaryDirectory() as d:result=build(Path(d)/"lot-a.sqlite",load_lot())
    print(json.dumps(result,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
