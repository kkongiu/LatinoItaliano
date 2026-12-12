#!/usr/bin/env python3
"""Manifest-driven original editorial build; source comparisons never promote entries."""
import argparse,hashlib,json,sqlite3,tempfile,os
from collections import Counter
from pathlib import Path
from build_editorial_v1 import ROOT,apply
from build_expansion_lot_a import load_lot
from build_sense_review_packets import tasks
from import_tei import key

MANIFEST=ROOT/"data/expansion/manifest.json"

def require(ok,msg):
    if not ok:raise ValueError(msg)

def load_manifest(path=MANIFEST):
    data=json.loads(path.read_text(encoding="utf-8"))
    require(data["version"]==1 and data["status"]=="draft_only","unsupported manifest")
    ids=set();specs=[]
    for spec in data["lots"]:
        lot=spec["id"]
        require(isinstance(lot,str) and lot.isascii() and lot.isalnum() and lot not in ids,"invalid lot id")
        ids.add(lot)
        expected=ROOT/"data/expansion"/f"lot-{lot.lower()}-original.jsonl"
        require(spec["path"]==str(expected.relative_to(ROOT)),"unexpected lot path")
        raw=expected.read_bytes()
        require(hashlib.sha256(raw).hexdigest()==spec["sha256"],"lot checksum mismatch")
        specs.append((spec,load_lot(expected)))
    require(bool(specs),"empty manifest")
    return specs

def validate_lots(specs,existing_keys,existing_ids):
    keys=set(existing_keys);ids=set(existing_ids);prepared=[]
    lots=set()
    for spec,rows in specs:
        lot=spec["id"]
        require(lot not in lots,"duplicate lot");lots.add(lot)
        local_keys=Counter();signatures=set();count=0
        for r in rows:
            ident=r["id"];k=key(r["lemma"]);sig=(k,r["pos"],r["paradigm"])
            require(ident.startswith(f"l07-{lot.lower()}-") and ident not in ids and sig not in signatures,"duplicate or invalid identity")
            require(k and k not in keys,"key collides with existing lot or pilot")
            require(r["origin"]=="original_editorial_draft" and r["review_status"]=="draft" and not r["verified_source_locators"],"non-draft or external content")
            require(r["pos"].strip() and r["paradigm"].strip() and r["senses"],"incomplete entry")
            for i,s in enumerate(r["senses"],1):
                require(s["order"]==i and s["status"]=="draft" and s["gloss"].strip(),"invalid sense")
            ids.add(ident);signatures.add(sig);local_keys[k]+=1;count+=len(r["senses"])
        require(len(local_keys)==spec["keys"] and len(rows)==spec["identities"] and count==spec["senses"],"lot count mismatch")
        require(dict((k,n) for k,n in local_keys.items() if n>1)==spec["homonyms"],"unexpected homonyms")
        keys.update(local_keys)
        prepared.append((lot,rows,dict(local_keys)))
    return prepared

def build(output,specs):
    if output.exists():raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    # Build in a private same-filesystem directory, publish only a complete staging database.
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        p=Path(temp)/"draft.sqlite"
        delta=json.loads((ROOT/"data/pilot/editorial-delta-v3.json").read_text())
        apply(p,delta)
        with sqlite3.connect(p) as db:
            db.execute("PRAGMA foreign_keys=ON")
            before=tasks(db)
            prepared=validate_lots(specs,{x["search_key"] for x in before.values()},
                {x["draft_id"] for x in before.values()})
            db.execute("CREATE TABLE expansion_lot(entry_id INTEGER PRIMARY KEY REFERENCES entry(id),lot_id TEXT NOT NULL,review_state TEXT NOT NULL CHECK(review_state='pending_independent_review'))")
            reports={}
            for lot,rows,keys in prepared:
                prior=tasks(db)
                for r in rows:
                    eid=db.execute("INSERT INTO entry(lemma,search_key,pos,paradigm,review_status) VALUES(?,?,?,?,'draft')",
                        (r["lemma"],key(r["lemma"]),r["pos"],r["paradigm"])).lastrowid
                    db.execute("INSERT INTO draft_identity VALUES(?,?)",(eid,r["id"]))
                    db.execute("INSERT INTO expansion_lot VALUES(?,?,'pending_independent_review')",(eid,lot))
                    for s in r["senses"]:
                        sid=db.execute("INSERT INTO sense(entry_id,sort_order,review_status) VALUES(?,?,'draft')",(eid,s["order"])).lastrowid
                        db.execute("INSERT INTO sense_text(sense_id,lang,text,text_role,review_status) VALUES(?,'it',?,'editorial','draft')",(sid,s["gloss"]))
                        db.execute("INSERT INTO editorial_sense_queue VALUES(?,'new_proposal')",(sid,))
                after=tasks(db)
                require(all(after[k]==v for k,v in prior.items()),"previous draft changed")
                reports[lot]={"keys":len(keys),"identities":len(rows),"senses":len(after)-len(prior),"previous_unchanged":True}
            db.execute("INSERT INTO build_metadata VALUES('expansion_lot',?)",("manifest:"+",".join(reports),))
            final=tasks(db)
            require(db.execute("PRAGMA integrity_check").fetchall()==[("ok",)],"integrity")
            require(not db.execute("PRAGMA foreign_key_check").fetchall(),"foreign keys")
            require(db.execute("SELECT count(*) FROM sense_source").fetchone()[0]==0,"unexpected evidence promotion")
            require(db.execute("SELECT count(*) FROM sense_text WHERE review_status<>'draft'").fetchone()[0]==0,"unexpected reviewed text")
            require(db.execute("SELECT count(*) FROM entry WHERE review_status<>'draft'").fetchone()[0]==0,"unexpected reviewed entry")
            report={"lots":reports,"total_keys":len({t["search_key"] for t in final.values()}),
                "total_identities":len({t["draft_id"] for t in final.values()}),"total_senses":len(final),
                "review_tasks":len(final),"reviewed_senses":0,"integrity":"ok","release_status":"EDITORIAL_STAGING_ONLY"}
        # Hard-link fails on existing target; never overwrite a database even on a concurrent build.
        os.link(p,output)
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--db",type=Path);args=p.parse_args()
    specs=load_manifest()
    if args.db:report=build(args.db,specs)
    else:
        with tempfile.TemporaryDirectory() as d:report=build(Path(d)/"draft.sqlite",specs)
    print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
