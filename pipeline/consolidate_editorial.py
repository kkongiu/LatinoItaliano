#!/usr/bin/env python3
"""Materialize reversible editorial proposals; no source payload or review promotion."""
import argparse,json,sqlite3,tempfile,os
from contextlib import closing
from pathlib import Path
from build_expansion_manifest import build,load_manifest
from build_editorial_v1 import ROOT
from build_sense_review_packets import tasks
PROPOSALS=ROOT/"data/expansion/consolidation-v1.json"
STATE="pending_independent_review"
def require(ok,msg):
    if not ok:raise ValueError(msg)
def prepare(db,data):
    require(data["version"]==1 and data["status"]=="model_assisted_proposals_pending_independent_review","invalid proposal status")
    before=tasks(db)
    entries={r[0]:r[1:] for r in db.execute("SELECT d.draft_id,e.id,e.lemma,e.pos,e.paradigm FROM draft_identity d JOIN entry e ON e.id=d.entry_id")}
    sources=data["sources"]
    def ref(r):
        s=sources[r["source"]]
        require(s["url"].startswith("https://") and all(s.get(k) for k in ("locator","consulted","kind")),"invalid source reference")
        require(bool(r["note"].strip()),"empty note")
        return r["source"]
    links=[];edges={};seen=set()
    for r in data["links"]:
        f,t=entries[r["from"]],entries[r["to"]]
        require(f[1]==r["lemma"] and t[1]==r["target"] and t[2]==r["target_pos"],"stale identity or wrong homonym")
        require(f[0]!=t[0] and r["relation"] in {"variant","inflection","comparative","superlative"},"invalid relation")
        k=(f[0],t[0],r["relation"]);require(k not in seen,"duplicate link");seen.add(k)
        edges.setdefault(f[0],set()).add(t[0])
        links.append((*k,ref(r),r["note"],STATE))
    for start in edges:
        pending=list(edges[start]);visited=set()
        while pending:
            n=pending.pop();require(n!=start,"cyclic proposal")
            if n not in visited:visited.add(n);pending.extend(edges.get(n,()))
    notes=[];seen=set()
    for r in data["notes"]:
        tid=f'{r["id"]}:{r["order"]}';t=before[tid]
        require(t["gloss"]==r["expected_gloss"],"stale sense")
        require(tid not in seen and r["category"].strip() and r["governance"] in {"Dat","Abl","Dat + Inf","Subj"},"invalid grammar proposal")
        seen.add(tid)
        sid=db.execute("SELECT id FROM sense WHERE entry_id=? AND sort_order=?",(entries[r["id"]][0],r["order"])).fetchone()[0]
        notes.append((sid,t["fingerprint"],r["category"],r["governance"],ref(r),r["note"],STATE))
    ens=[];seen=set()
    for r in data["entry_notes"]:
        e=entries[r["id"]];require(e[1]==r["lemma"] and e[0] not in seen,"stale or duplicate entry note")
        seen.add(e[0]);ens.append((e[0],ref(r),r["note"],STATE))
    return before,links,notes,ens
def apply(db,data):
    before,links,notes,ens=prepare(db,data)
    db.executescript("""
    CREATE TABLE grammar_reference_proposal(source_key TEXT PRIMARY KEY,url TEXT NOT NULL,locator TEXT NOT NULL,consulted TEXT NOT NULL,kind TEXT NOT NULL);
    CREATE TABLE entry_link_proposal(from_entry INTEGER REFERENCES entry(id),to_entry INTEGER REFERENCES entry(id),relation TEXT,source_key TEXT REFERENCES grammar_reference_proposal(source_key),note TEXT,status TEXT CHECK(status='pending_independent_review'),PRIMARY KEY(from_entry,to_entry,relation),CHECK(from_entry<>to_entry));
    CREATE TABLE sense_grammar_proposal(sense_id INTEGER PRIMARY KEY REFERENCES sense(id),fingerprint TEXT NOT NULL,category TEXT NOT NULL,governance TEXT NOT NULL,source_key TEXT REFERENCES grammar_reference_proposal(source_key),note TEXT NOT NULL,status TEXT CHECK(status='pending_independent_review'));
    CREATE TABLE entry_note_proposal(entry_id INTEGER PRIMARY KEY REFERENCES entry(id),source_key TEXT REFERENCES grammar_reference_proposal(source_key),note TEXT NOT NULL,status TEXT CHECK(status='pending_independent_review'));
    """)
    db.executemany("INSERT INTO grammar_reference_proposal VALUES(?,?,?,?,?)",[(k,s["url"],s["locator"],s["consulted"],s["kind"]) for k,s in data["sources"].items()])
    db.executemany("INSERT INTO entry_link_proposal VALUES(?,?,?,?,?,?)",links)
    db.executemany("INSERT INTO sense_grammar_proposal VALUES(?,?,?,?,?,?,?)",notes)
    db.executemany("INSERT INTO entry_note_proposal VALUES(?,?,?,?)",ens)
    require(tasks(db)==before,"original task changed")
    require(db.execute("PRAGMA integrity_check").fetchall()==[("ok",)],"integrity")
    require(not db.execute("PRAGMA foreign_key_check").fetchall(),"foreign keys")
    require(db.execute("SELECT count(*) FROM sense_source").fetchone()[0]==0,"unexpected evidence promotion")
    require(db.execute("SELECT count(*) FROM sense WHERE review_status<>'draft'").fetchone()[0]==0,"unexpected review promotion")
    return {"keys":len({t["search_key"] for t in before.values()}),"identities":len({t["draft_id"] for t in before.values()}),
        "senses":len(before),"links":len(links),"sense_grammar_notes":len(notes),"entry_notes":len(ens),"references":len(data["sources"]),
        "original_fingerprints_unchanged":True,"reviewed_senses":0,"status":"EDITORIAL_STAGING_ONLY"}
def build_consolidated(output,data):
    if output.exists():raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        p=Path(temp)/"draft.sqlite";build(p,load_manifest())
        with closing(sqlite3.connect(p)) as db:
            db.execute("PRAGMA foreign_keys=ON")
            with db:report=apply(db,data)
        os.link(p,output)
    return report
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--db",type=Path);args=p.parse_args()
    data=json.loads(PROPOSALS.read_text(encoding="utf-8"))
    if args.db:report=build_consolidated(args.db,data)
    else:
        with tempfile.TemporaryDirectory() as d:report=build_consolidated(Path(d)/"draft.sqlite",data)
    print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
