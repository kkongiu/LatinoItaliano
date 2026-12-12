#!/usr/bin/env python3
"""B04 pilot: add original draft lemmas, preserve all previous stable identities."""
import argparse,json,os,sqlite3,tempfile
from pathlib import Path
from collections import Counter
from contextlib import closing
from build_biennio import build as build_b03
from build_editorial_v1 import ROOT
from build_sense_review_packets import tasks
from build_c21_c26 import noun_forms,CASES
from morph_b03 import adjective,finite
from import_tei import key
from release_audit import audit
from benchmark_b01 import samples,measure,index
LOT=ROOT/"data/expansion/biennio-b04-original.json"
def apply(db):
    old=tasks(db);ids=dict(db.execute("SELECT draft_id,entry_id FROM draft_identity"))
    occupied={r[0] for r in db.execute("SELECT search_key FROM entry")}
    existing={(i,key(s),c) for i,s,c in db.execute("SELECT entry_id,surface,analysis_code FROM form")}
    counters=Counter()
    def add_forms(eid,rows):
        for s,c,a,t in rows:
            k=(eid,key(s),c)
            if k in existing:continue
            fid=db.execute("INSERT INTO form(entry_id,surface,search_key,analysis_code,analysis_it) VALUES(?,?,?,?,?)",(eid,s,key(s),c,a)).lastrowid
            db.execute("INSERT INTO form_review VALUES(?,'draft')",(fid,))
            db.execute("INSERT INTO form_topic VALUES(?,?)",(fid,t))
            existing.add(k);counters["new_form_analyses"]+=1
    for p in json.loads(LOT.read_text()):
        assert p["status"]=="pending_independent_review" and p["origin"]=="original_editorial_draft"
        assert p["id"] not in ids and key(p["lemma"]) not in occupied and p["glosses"]
        eid=db.execute("INSERT INTO entry(lemma,search_key,pos,paradigm,review_status) VALUES(?,?,?,?,'draft')",(p["lemma"],key(p["lemma"]),p["pos"],p["paradigm"])).lastrowid
        db.execute("INSERT INTO draft_identity VALUES(?,?)",(eid,p["id"]))
        db.execute("INSERT INTO editorial_proposal_v1 VALUES(?,?,?,'pending_independent_review')",(eid,"B01 missing frequent lemma; original draft, no verified source claim","{}"))
        for order,g in enumerate(p["glosses"],1):
            assert g.strip()
            sid=db.execute("INSERT INTO sense(entry_id,sort_order,review_status) VALUES(?,?,'draft')",(eid,order)).lastrowid
            db.execute("INSERT INTO sense_text(sense_id,lang,text,text_role,review_status) VALUES(?,'it',?,'editorial','draft')",(sid,g))
            db.execute("INSERT INTO editorial_sense_queue VALUES(?,'new_proposal')",(sid,))
            counters["new_senses"]+=1
        if p["kind"]:add_forms(eid,noun_forms(p["lemma"],p["stem"],p["kind"]))
        occupied.add(key(p["lemma"]));counters["new_keys"]+=1
    for ident,lemma,stem,kind in [("draft-101","hostis","host","third_i_f"),("l07-g-070","pontifex","pontific","third_m")]:
        eid=ids[ident];assert db.execute("SELECT lemma FROM entry WHERE id=?",(eid,)).fetchone()[0]==lemma
        add_forms(eid,noun_forms(lemma,stem,kind))
    # Alius has neuter aliud and a special genitive; avoid producing generic *aliius.
    add_forms(ids["draft-068"],[(s,c,a,t) for s,c,a,t in adjective("ali",neut="aliud") if not c.endswith("GEN;SG")])
    add_forms(ids["draft-068"],[("alius",f"ADJ;POS;{g};GEN;SG","Genitivo singolare (forma meno comune)", "case.gen") for g in ("M","F","N")])
    add_forms(ids["l07-c-023"],finite("inquam inquis inquit - - inquiunt","IND","PRES"))
    add_forms(ids["l07-i-100"],[(s,"NUM;N;"+c+";PL",CASES[c]+" plurale","case."+c.lower()) for s,c in [("milia","NOM"),("milia","ACC"),("milium","GEN"),("milibus","DAT"),("milibus","ABL")]])
    for ident,stem,kind in [("l07-a-015","script","PERF_PASS"),("draft-024","dict","PERF_PASS"),("draft-027","capt","PERF_PASS"),("draft-023","fact","PERF_PASS"),("l07-a-031","profect","PERF_DEP"),("draft-024","dictur","FUT_ACT")]:
        label={"PERF_PASS":"Participio perfetto passivo","PERF_DEP":"Participio perfetto deponente (valore attivo)","FUT_ACT":"Participio futuro attivo"}[kind]
        add_forms(ids[ident],[(s,c.replace("ADJ;POS","V;PART;"+kind),label+": "+a,t) for s,c,a,t in adjective(stem)])
    after=tasks(db)
    assert all(after[k]==v for k,v in old.items())
    assert all(dict(db.execute("SELECT draft_id,entry_id FROM draft_identity"))[k]==v for k,v in ids.items())
    assert not db.execute("SELECT count(*) FROM source_document").fetchone()[0]
    assert db.execute("PRAGMA integrity_check").fetchone()[0]=="ok" and not db.execute("PRAGMA foreign_key_check").fetchall()
    return dict(counters)
def build(output):
    if output.exists():raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as d:
        path=Path(d)/"demo.sqlite";build_b03(path)
        with closing(sqlite3.connect(path)) as db:
            db.execute("PRAGMA foreign_keys=ON")
            with db:
                counts=apply(db)
                db.execute("UPDATE build_metadata SET value='biennio-b04-original-draft' WHERE key='demo_version'")
            report={"keys":db.execute("SELECT count(DISTINCT search_key) FROM entry").fetchone()[0],
                "identities":db.execute("SELECT count(*) FROM entry").fetchone()[0],"senses":len(tasks(db)),
                "forms":db.execute("SELECT count(*) FROM form").fetchone()[0],**counts,"verified_senses":0,
                "status":"DEMONSTRATION_ONLY"}
        assert not audit(path)["release_ready"]
        os.link(path,output)
    return report
def compare():
    with tempfile.TemporaryDirectory() as d:
        folder=Path(d);p=folder/"demo.sqlite";r=build(p)
        groups,_=samples(folder)
        with closing(sqlite3.connect(p)) as db:r["B01_development_proxy"]=measure(groups,*index(db))
    return r
def main():
    p=argparse.ArgumentParser();p.add_argument("--db",type=Path);p.add_argument("--compare",action="store_true");a=p.parse_args()
    if a.compare:r=compare()
    elif a.db:r=build(a.db)
    else:p.error("choose --db or --compare")
    print(json.dumps(r,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
