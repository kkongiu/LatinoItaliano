#!/usr/bin/env python3
"""C05-C07 staged original locutions, passage references and semantic review candidates."""
import argparse,json,os,sqlite3,tempfile
from collections import Counter
from pathlib import Path
from contextlib import closing
from build_editorial_v1 import ROOT
from build_governance_proposals import build_governance,DATA as GOV_DATA
from build_sense_review_packets import tasks
from import_tei import key
DATA=ROOT/"data/expansion/c05-c07-proposals-v1.json"
STATE="pending_independent_review"
def need(ok,msg):
    if not ok:raise ValueError(msg)
def apply(db,data):
    need(data["version"]==1 and data["status"]==STATE,"invalid proposal status")
    before=tasks(db);sources=data["sources"]
    for s in sources.values():
        need(s["url"].startswith("https://") and s["author"].strip() and s["work"].strip(),"invalid source")
    db.executescript("""
    CREATE TABLE enrichment_reference(source_key TEXT PRIMARY KEY,author TEXT NOT NULL,work TEXT NOT NULL,url TEXT NOT NULL);
    CREATE TABLE locution_proposal(sense_id INTEGER REFERENCES sense(id),fingerprint TEXT NOT NULL,latin TEXT NOT NULL,italian TEXT NOT NULL,note TEXT NOT NULL,origin TEXT NOT NULL CHECK(origin='original_illustrative'),status TEXT NOT NULL CHECK(status='pending_independent_review'),PRIMARY KEY(sense_id,latin));
    CREATE TABLE classical_example_proposal(sense_id INTEGER REFERENCES sense(id),fingerprint TEXT NOT NULL,source_key TEXT REFERENCES enrichment_reference(source_key),locator TEXT NOT NULL,latin TEXT NOT NULL,italian TEXT NOT NULL,surface TEXT NOT NULL,note TEXT NOT NULL,status TEXT NOT NULL CHECK(status='pending_independent_review'),PRIMARY KEY(sense_id,source_key,locator,surface));
    CREATE TABLE semantic_assessment_proposal(sense_id INTEGER REFERENCES sense(id),fingerprint TEXT NOT NULL,source_key TEXT REFERENCES enrichment_reference(source_key),decision TEXT NOT NULL,note TEXT NOT NULL,relation TEXT NOT NULL CHECK(relation='lexical_reference_candidate'),status TEXT NOT NULL CHECK(status='pending_independent_review'),PRIMARY KEY(sense_id,source_key));
    """)
    db.executemany("INSERT INTO enrichment_reference VALUES(?,?,?,?)",[(k,v["author"],v["work"],v["url"]) for k,v in sources.items()])
    counts=Counter();authors=set();passages=set();unique_phrases=set();seen=set()
    for group in ("locutions","examples","assessments"):
        for p in data[group]:
            tid=f'{p["id"]}:{p["order"]}';t=before[tid]
            need(p["status"]==STATE and t["gloss"]==p["expected_gloss"],f"stale sense {tid}")
            need(p["note"].strip(),"empty note")
            sid=db.execute("SELECT s.id FROM sense s JOIN draft_identity d ON d.entry_id=s.entry_id WHERE d.draft_id=? AND s.sort_order=?",(p["id"],p["order"])).fetchone()[0]
            common=(sid,t["fingerprint"])
            if group=="locutions":
                need(p["latin"].strip() and p["italian"].strip() and p["origin"]=="original_illustrative","invalid illustrative phrase")
                k=(group,sid,key(p["latin"]));need(k not in seen,"duplicate proposal");seen.add(k)
                db.execute("INSERT INTO locution_proposal VALUES(?,?,?,?,?,?,?)",(*common,p["latin"],p["italian"],p["note"],p["origin"],STATE))
                unique_phrases.add(key(p["latin"]))
            elif group=="examples":
                need(p["source"] in sources and p["locator"].strip() and p["latin"].strip() and p["italian"].strip() and p["surface"].strip(),"invalid citation")
                need(key(p["surface"]) in [key(w.strip(".,;:!?")) for w in p["latin"].split()],"surface absent from excerpt")
                k=(group,sid,p["source"],p["locator"],p["surface"]);need(k not in seen,"duplicate proposal");seen.add(k)
                db.execute("INSERT INTO classical_example_proposal VALUES(?,?,?,?,?,?,?,?,?)",(*common,p["source"],p["locator"],p["latin"],p["italian"],p["surface"],p["note"],STATE))
                authors.add(sources[p["source"]]["author"]);passages.add((p["source"],p["locator"],p["latin"]))
            else:
                need(p["source"] in sources and p["decision"] in {"retain_candidate","split_candidate","omit_candidate","insufficient"} and p["relation"]=="lexical_reference_candidate","invalid assessment")
                k=(group,sid,p["source"]);need(k not in seen,"duplicate proposal");seen.add(k)
                db.execute("INSERT INTO semantic_assessment_proposal VALUES(?,?,?,?,?,?,?)",(*common,p["source"],p["decision"],p["note"],p["relation"],STATE))
            counts[group]+=1
    need(tasks(db)==before,"original task changed")
    need(db.execute("PRAGMA integrity_check").fetchall()==[("ok",)],"integrity")
    need(not db.execute("PRAGMA foreign_key_check").fetchall(),"foreign keys")
    need(db.execute("SELECT count(*) FROM sense_source").fetchone()[0]==0,"unexpected evidence promotion")
    need(db.execute("SELECT count(*) FROM sense WHERE review_status<>'draft'").fetchone()[0]==0,"unexpected review promotion")
    return {"keys":len({t["search_key"] for t in before.values()}),"identities":len({t["draft_id"] for t in before.values()}),"senses":len(before),**counts,
        "distinct_locutions":len(unique_phrases),"distinct_passages":len(passages),"classical_authors":len(authors),
        "governance_frames":db.execute("SELECT count(*) FROM sense_governance_proposal").fetchone()[0],"original_fingerprints_unchanged":True,"reviewed_senses":0,"status":"EDITORIAL_STAGING_ONLY"}
def build_enrichment(output,data):
    if output.exists():raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        p=Path(temp)/"draft.sqlite"
        build_governance(p,json.loads(GOV_DATA.read_text(encoding="utf-8")))
        with closing(sqlite3.connect(p)) as db:
            db.execute("PRAGMA foreign_keys=ON")
            with db:report=apply(db,data)
        os.link(p,output)
    return report
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--db",required=True,type=Path);args=parser.parse_args()
    print(json.dumps(build_enrichment(args.db,json.loads(DATA.read_text(encoding="utf-8"))),ensure_ascii=False),flush=True)
if __name__=="__main__":main()
