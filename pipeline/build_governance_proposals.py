#!/usr/bin/env python3
"""C04 original draft valency frames, preserving competing frames per sense."""
import argparse,json,os,sqlite3,tempfile
from collections import Counter
from pathlib import Path
from contextlib import closing
from build_editorial_v1 import ROOT
from build_sense_review_packets import tasks
from build_sense_pos_proposals import build_pos,DATA as POS_DATA
DATA=ROOT/"data/expansion/governance-proposals-v1.json"
STATE="pending_independent_review"
FRAMES={"acc","dat","gen","abl","double_acc","acc_inf","aci","inf","ut_clause","ne_clause","fear_clause","indirect_question","subj_clause"}
def require(ok,msg):
    if not ok:raise ValueError(msg)
def prepare(db,data):
    require(data["version"]==1 and data["status"]==STATE,"invalid proposal status")
    before=tasks(db);seen=set();rows=[];ids=set();senses=set();counts=Counter()
    for source in data["sources"].values():
        require(source["url"].startswith("https://") and source["locator"].strip(),"invalid reference")
    for p in data["proposals"]:
        tid=f'{p["id"]}:{p["order"]}';t=before[tid]
        require(p["status"]==STATE and t["gloss"]==p["expected_gloss"],"stale sense")
        require(p["frame"] in FRAMES and p["role"].strip() and p["note"].strip() and p["source"] in data["sources"],"invalid frame")
        k=(tid,p["frame"],p["role"]);require(k not in seen,"duplicate frame");seen.add(k)
        sid=db.execute("SELECT s.id FROM sense s JOIN draft_identity d ON d.entry_id=s.entry_id WHERE d.draft_id=? AND s.sort_order=?",(p["id"],p["order"])).fetchone()[0]
        rows.append((sid,t["fingerprint"],p["frame"],p["role"],p["source"],p["note"],STATE))
        ids.add(p["id"]);senses.add(tid);counts[p["frame"]]+=1
    return before,rows,ids,senses,counts
def apply(db,data):
    before,rows,ids,senses,counts=prepare(db,data)
    db.executescript("""
    CREATE TABLE governance_reference_proposal(source_key TEXT PRIMARY KEY,url TEXT NOT NULL,locator TEXT NOT NULL);
    CREATE TABLE sense_governance_proposal(sense_id INTEGER NOT NULL REFERENCES sense(id),fingerprint TEXT NOT NULL,frame TEXT NOT NULL,role TEXT NOT NULL,source_key TEXT NOT NULL REFERENCES governance_reference_proposal(source_key),note TEXT NOT NULL,status TEXT NOT NULL CHECK(status='pending_independent_review'),PRIMARY KEY(sense_id,frame,role));
    """)
    db.executemany("INSERT INTO governance_reference_proposal VALUES(?,?,?)",[(k,v["url"],v["locator"]) for k,v in data["sources"].items()])
    db.executemany("INSERT INTO sense_governance_proposal VALUES(?,?,?,?,?,?,?)",rows)
    require(tasks(db)==before,"original task changed")
    require(db.execute("PRAGMA integrity_check").fetchall()==[("ok",)],"integrity")
    require(not db.execute("PRAGMA foreign_key_check").fetchall(),"foreign keys")
    require(db.execute("SELECT count(*) FROM sense_source").fetchone()[0]==0,"unexpected evidence promotion")
    require(db.execute("SELECT count(*) FROM sense WHERE review_status<>'draft'").fetchone()[0]==0,"unexpected review promotion")
    return {"keys":len({t["search_key"] for t in before.values()}),"identities":len({t["draft_id"] for t in before.values()}),"senses":len(before),"annotated_identities":len(ids),"annotated_senses":len(senses),"frames":len(rows),"by_frame":dict(counts),"original_fingerprints_unchanged":True,"reviewed_senses":0,"status":"EDITORIAL_STAGING_ONLY"}
def build_governance(output,data):
    if output.exists():raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        p=Path(temp)/"draft.sqlite"
        build_pos(p,json.loads(POS_DATA.read_text(encoding="utf-8")))
        with closing(sqlite3.connect(p)) as db:
            db.execute("PRAGMA foreign_keys=ON")
            with db:report=apply(db,data)
        os.link(p,output)
    return report
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--db",required=True,type=Path);args=parser.parse_args()
    print(json.dumps(build_governance(args.db,json.loads(DATA.read_text(encoding="utf-8"))),ensure_ascii=False),flush=True)
if __name__=="__main__":main()
