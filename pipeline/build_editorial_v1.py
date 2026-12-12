#!/usr/bin/env python3
"""Materialize original editorial proposals as an isolated, blocked v1 draft."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sqlite3
import tempfile
from build_pilot_draft import build, ROOT
from import_tei import key

DELTA=ROOT/"data/pilot/editorial-delta-v1.json"
BASE=ROOT/"data/pilot/draft-v0.jsonl"
def require(condition,message):
    if not condition:raise ValueError(message)
def apply(output,delta):
    require(delta["version"] in (1,2,3) and delta["base"]=="data/pilot/draft-v0.jsonl","wrong base")
    require(delta["status"]=="proposed_pending_independent_review","not a draft")
    base={r["id"]:r for r in map(json.loads,BASE.read_text(encoding="utf-8").splitlines())}
    seen=set()
    for e in delta["edits"]:
        d=e["draft_id"]
        require(d in base and d not in seen and e["lemma"]==base[d]["lemma"],"invalid or duplicate identity")
        seen.add(d)
        require(e["reason"].strip() and all(s in delta["sources"] for s in e["source_refs"]),"missing reason or reference")
        orders=set()
        for r in e["replacements"]:
            n=r["order"]
            require(type(n)==int and 1<=n<=len(base[d]["senses"]) and n not in orders,"invalid or duplicate sense order")
            require(r["expected"]==base[d]["senses"][n-1]["gloss"] and r["gloss"].strip(),"stale or empty gloss")
            orders.add(n)
        if "paradigm" in e:
            require(e["paradigm"]["expected"]==base[d]["paradigm"] and e["paradigm"]["value"].strip(),"stale paradigm")
        require(all(isinstance(g,str) and g.strip() for g in e["append"]),"empty new gloss")
        require(all(all(isinstance(c.get(k),str) and c[k].strip() for k in ("latin","italian","explanation")) for c in e["constructions"]),"invalid construction")
    for e in delta["additions"]:
        require(e["id"] not in base and e["id"] not in seen,"duplicate new identity")
        require(e["lemma"] in {r["lemma"] for r in base.values()},"not a pilot lemma")
        require(e["review_status"]=="draft" and e["origin"]=="original_editorial_draft" and not e["verified_source_locators"],"not an original draft")
        require(e["source_refs"] and all(s in delta["sources"] for s in e["source_refs"]),"missing source references")
        require(e["senses"] and all(s["order"]==n and s["status"]=="draft" and s["gloss"].strip() for n,s in enumerate(e["senses"],1)),"invalid new senses")
        seen.add(e["id"])
    if delta["version"]==3:
        require(seen==set(base)|{e["id"] for e in delta["additions"]},"v3 missing editorial observations")
    build(output)
    counts=Counter()
    try:
        with sqlite3.connect(output) as db:
            db.execute("PRAGMA foreign_keys=ON")
            db.executescript("""CREATE TABLE editorial_proposal_v1(
              entry_id INTEGER PRIMARY KEY REFERENCES entry(id), reason TEXT NOT NULL, refs_json TEXT NOT NULL,
              status TEXT NOT NULL CHECK(status='pending_independent_review'));
              CREATE TABLE editorial_sense_queue(sense_id INTEGER PRIMARY KEY REFERENCES sense(id),
              state TEXT NOT NULL CHECK(state IN ('new_proposal','changed_proposal','awaiting_review')));
              CREATE TABLE editorial_construction_review(construction_id INTEGER PRIMARY KEY REFERENCES construction(id),
              status TEXT NOT NULL CHECK(status='pending_independent_review'), illustrative INTEGER NOT NULL CHECK(illustrative=1));""")
            db.execute("UPDATE build_metadata SET value='EDITORIAL_STAGING_ONLY' WHERE key='release_status'")
            db.execute("INSERT INTO build_metadata VALUES('editorial_version',?)",(f'v{delta["version"]}-proposed',))
            db.execute("INSERT INTO editorial_sense_queue SELECT id,'awaiting_review' FROM sense")
            def proposal(eid,e):
                refs={s:delta["sources"][s] for s in e["source_refs"]}
                db.execute("INSERT INTO editorial_proposal_v1 VALUES(?,?,?,'pending_independent_review')",(eid,e["reason"],json.dumps(refs,ensure_ascii=False)))
            def add_sense(eid,order,gloss):
                sid=db.execute("INSERT INTO sense(entry_id,sort_order,review_status) VALUES(?,?,'draft')",(eid,order)).lastrowid
                db.execute("INSERT INTO sense_text(sense_id,lang,text,text_role,review_status) VALUES(?,'it',?,'editorial','draft')",(sid,gloss))
                db.execute("INSERT INTO editorial_sense_queue VALUES(?,'new_proposal')",(sid,))
                counts["new_sense_groups"]+=1
            for e in delta["edits"]:
                eid=db.execute("SELECT entry_id FROM draft_identity WHERE draft_id=?",(e["draft_id"],)).fetchone()[0]
                proposal(eid,e)
                for r in e["replacements"]:
                    sid=db.execute("SELECT id FROM sense WHERE entry_id=? AND sort_order=?",(eid,r["order"])).fetchone()[0]
                    cur=db.execute("UPDATE sense_text SET text=? WHERE sense_id=? AND lang='it' AND text=? AND review_status='draft'",(r["gloss"],sid,r["expected"]))
                    require(cur.rowcount==1,"unexpected DB sense")
                    db.execute("UPDATE editorial_sense_queue SET state='changed_proposal' WHERE sense_id=?",(sid,))
                    counts["changed_sense_groups"]+=1
                for n,g in enumerate(e["append"],len(base[e["draft_id"]]["senses"])+1):
                    add_sense(eid,n,g)
                if "paradigm" in e:
                    cur=db.execute("UPDATE entry SET paradigm=? WHERE id=? AND paradigm=?",(e["paradigm"]["value"],eid,e["paradigm"]["expected"]))
                    require(cur.rowcount==1,"unexpected DB paradigm")
                    counts["changed_paradigms"]+=1
                for c in e["constructions"]:
                    cid=db.execute("INSERT INTO construction(entry_id,construction_latin,explanation_it) VALUES(?,?,?)",(eid,c["latin"],c["italian"]+". "+c["explanation"])).lastrowid
                    db.execute("INSERT INTO editorial_construction_review VALUES(?,'pending_independent_review',1)",(cid,))
                    counts["new_constructions"]+=1
            for e in delta["additions"]:
                eid=db.execute("INSERT INTO entry(lemma,search_key,pos,paradigm,review_status) VALUES(?,?,?,?,'draft')",(e["lemma"],key(e["lemma"]),e["pos"],e["paradigm"])).lastrowid
                db.execute("INSERT INTO draft_identity VALUES(?,?)",(eid,e["id"]))
                proposal(eid,e)
                for s in e["senses"]:add_sense(eid,s["order"],s["gloss"])
                counts["new_identities"]+=1
            assert db.execute("PRAGMA integrity_check").fetchall()==[("ok",)]
            assert not db.execute("PRAGMA foreign_key_check").fetchall()
            assert db.execute("SELECT count(*) FROM entry WHERE search_key='fides'").fetchone()[0]==2
            assert db.execute("SELECT count(*) FROM entry WHERE search_key='ius'").fetchone()[0]==2
            assert db.execute("SELECT count(*) FROM entry WHERE review_status='reviewed'").fetchone()[0]==0
            assert db.execute("SELECT count(*) FROM sense_text WHERE review_status='reviewed'").fetchone()[0]==0
            assert db.execute("SELECT count(*) FROM sense_source").fetchone()[0]==0
            total=db.execute("SELECT count(*) FROM sense").fetchone()[0]
            queue=dict(db.execute("SELECT state,count(*) FROM editorial_sense_queue GROUP BY state"))
            assert sum(queue.values())==total
            report={"lemma_keys":db.execute("SELECT count(DISTINCT search_key) FROM entry").fetchone()[0],
                "draft_identities":db.execute("SELECT count(*) FROM entry").fetchone()[0],
                "draft_sense_groups":total,"proposed_identities":len(seen),"changes":dict(counts),
                "review_queue":queue,"reviewed_senses":0,"integrity":"ok","release_status":"EDITORIAL_STAGING_ONLY"}
        return report
    except BaseException:
        output.unlink(missing_ok=True)
        raise
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--db",type=Path);p.add_argument("--delta",type=Path,default=DELTA);args=p.parse_args()
    delta=json.loads(args.delta.read_text(encoding="utf-8"))
    if args.db:result=apply(args.db,delta)
    else:
        with tempfile.TemporaryDirectory() as d:result=apply(Path(d)/"editorial-v1.sqlite",delta)
    print(json.dumps(result,ensure_ascii=False))
if __name__=="__main__":main()
