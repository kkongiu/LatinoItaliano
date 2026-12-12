#!/usr/bin/env python3
"""C03: non-destructive sense-level category alternatives for editorial review."""
import argparse,json,os,sqlite3,tempfile
from collections import Counter
from contextlib import closing
from pathlib import Path
from build_editorial_v1 import ROOT
from build_sense_review_packets import tasks
from consolidate_editorial import build_consolidated,PROPOSALS

DATA=ROOT/"data/expansion/sense-pos-proposals-v1.json"
STATE="pending_independent_review"
ALLOWED={"ADJ","ADP","ADV","CCONJ","SCONJ","NOUN","NUM","PART","PRON","VERB"}
def require(ok,msg):
    if not ok:raise ValueError(msg)
def prepare(db,data):
    require(data["version"]==1 and data["status"]==STATE,"invalid proposal status")
    before=tasks(db);sources=data["sources"];seen=set();rows=[];counts=Counter();ids=set()
    for source in sources.values():
        require(source["url"].startswith("https://") and source["locator"].strip(),"invalid reference")
    for p in data["proposals"]:
        tid=f'{p["id"]}:{p["order"]}';t=before[tid]
        require(p["status"]==STATE and t["lemma"]==p["lemma"] and t["gloss"]==p["expected_gloss"],"stale or invalid proposal")
        require(tid not in seen,"duplicate sense");seen.add(tid);ids.add(p["id"])
        cats=p["categories"]
        require(isinstance(cats,list) and cats and len(cats)==len(set(cats)) and set(cats)<=ALLOWED,"invalid categories")
        require(p["note"].strip() and p["source"] in sources,"missing note or reference")
        sid=db.execute("SELECT s.id FROM sense s JOIN draft_identity d ON d.entry_id=s.entry_id WHERE d.draft_id=? AND s.sort_order=?",(p["id"],p["order"])).fetchone()[0]
        rows.append((sid,t["fingerprint"],p["note"],p["source"],STATE,cats))
        counts["multi_category_senses" if len(cats)>1 else "single_category_senses"]+=1
        counts["category_assignments"]+=len(cats)
    return before,rows,ids,counts
def apply(db,data):
    before,rows,ids,counts=prepare(db,data)
    db.executescript("""
    CREATE TABLE sense_pos_reference(source_key TEXT PRIMARY KEY,url TEXT NOT NULL,locator TEXT NOT NULL);
    CREATE TABLE sense_pos_proposal(sense_id INTEGER PRIMARY KEY REFERENCES sense(id),fingerprint TEXT NOT NULL,note TEXT NOT NULL,source_key TEXT NOT NULL REFERENCES sense_pos_reference(source_key),status TEXT NOT NULL CHECK(status='pending_independent_review'));
    CREATE TABLE sense_pos_option(sense_id INTEGER NOT NULL REFERENCES sense_pos_proposal(sense_id),category TEXT NOT NULL,PRIMARY KEY(sense_id,category));
    """)
    db.executemany("INSERT INTO sense_pos_reference VALUES(?,?,?)",[(k,v["url"],v["locator"]) for k,v in data["sources"].items()])
    for sid,fp,note,source,status,cats in rows:
        db.execute("INSERT INTO sense_pos_proposal VALUES(?,?,?,?,?)",(sid,fp,note,source,status))
        db.executemany("INSERT INTO sense_pos_option VALUES(?,?)",[(sid,c) for c in cats])
    require(tasks(db)==before,"original task changed")
    require(db.execute("PRAGMA integrity_check").fetchall()==[("ok",)],"integrity")
    require(not db.execute("PRAGMA foreign_key_check").fetchall(),"foreign keys")
    require(db.execute("SELECT count(*) FROM sense_source").fetchone()[0]==0,"unexpected evidence promotion")
    require(db.execute("SELECT count(*) FROM sense WHERE review_status<>'draft'").fetchone()[0]==0,"unexpected review promotion")
    return {"keys":len({t["search_key"] for t in before.values()}),"identities":len({t["draft_id"] for t in before.values()}),"senses":len(before),"annotated_identities":len(ids),"annotated_senses":len(rows),**counts,"original_fingerprints_unchanged":True,"reviewed_senses":0,"status":"EDITORIAL_STAGING_ONLY"}
def build_pos(output,data):
    if output.exists():raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        p=Path(temp)/"draft.sqlite"
        build_consolidated(p,json.loads(PROPOSALS.read_text(encoding="utf-8")))
        with closing(sqlite3.connect(p)) as db:
            db.execute("PRAGMA foreign_keys=ON")
            with db:report=apply(db,data)
        os.link(p,output)
    return report
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--db",required=True,type=Path);args=parser.parse_args()
    print(json.dumps(build_pos(args.db,json.loads(DATA.read_text(encoding="utf-8"))),ensure_ascii=False),flush=True)
if __name__=="__main__":main()
