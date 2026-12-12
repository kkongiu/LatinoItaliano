#!/usr/bin/env python3
"""B02-B09 technical pilot: original-only, no human or legal gate promotion."""
import argparse,json,os,sqlite3,tempfile
from pathlib import Path
from contextlib import closing
from build_c27_c32 import build as build_c32
from build_editorial_v1 import ROOT
from build_sense_review_packets import tasks
from morph_b03 import expand
from release_audit import audit
from import_tei import key
from benchmark_b01 import samples,measure,index
PROBES=ROOT/"data/audit/b03-feature-probes.json"
HOLDOUT=ROOT/"data/audit/b02-new-proxy.json"
def build(output):
    if output.exists():raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as d:
        path=Path(d)/"demo.sqlite";old=build_c32(path)
        with closing(sqlite3.connect(path)) as db:
            db.execute("PRAGMA foreign_keys=ON")
            before=tasks(db);ids=dict(db.execute("SELECT draft_id,entry_id FROM draft_identity"))
            with db:
                morph=expand(db)
                db.execute("UPDATE build_metadata SET value='biennio-b03-original-1000' WHERE key='demo_version'")
            cases=[]
            for p in json.loads(PROBES.read_text()):
                found=bool(db.execute("""SELECT 1 FROM form f JOIN draft_identity d ON d.entry_id=f.entry_id
                   WHERE f.search_key=? AND d.draft_id=? AND f.analysis_code=?""",(key(p["surface"]),p["id"],p["code"])).fetchone())
                cases.append({**p,"pass":found})
            assert tasks(db)==before and ids==dict(db.execute("SELECT draft_id,entry_id FROM draft_identity"))
            assert not db.execute("SELECT count(*) FROM source_document").fetchone()[0]
            assert db.execute("PRAGMA integrity_check").fetchone()[0]=="ok" and not db.execute("PRAGMA foreign_key_check").fetchall()
            forms=db.execute("SELECT count(*) FROM form").fetchone()[0]
            surfaces=db.execute("SELECT count(DISTINCT search_key) FROM form").fetchone()[0]
            nids=db.execute("SELECT count(DISTINCT entry_id) FROM form").fetchone()[0]
        assert not audit(path)["release_ready"]
        os.link(path,output)
    return {"keys":old["keys"],"identities":old["identities"],"senses":old["senses"],"forms":forms,"distinct_form_keys":surfaces,
       "identities_with_forms":nids,"morphology":morph,"feature_probes":cases,"verified_senses":0,"database_bytes":output.stat().st_size,"status":"DEMONSTRATION_ONLY"}
def compare():
    with tempfile.TemporaryDirectory() as d:
        folder=Path(d);old=folder/"old.sqlite";new=folder/"new.sqlite"
        build_c32(old);b=build(new)
        groups,meta=samples(folder)
        hold,holdmeta=samples(folder,HOLDOUT)
        with closing(sqlite3.connect(old)) as db:oldidx=index(db)
        with closing(sqlite3.connect(new)) as db:newidx=index(db)
        result={"development_proxy":{"C32":measure(groups,*oldidx),"B03":measure(groups,*newidx),"snapshots":meta},
                "new_work_proxy":{"C32":measure(hold,*oldidx),"B03":measure(hold,*newidx),"snapshots":holdmeta},
                "build":b,"status":"NOT_SCHOOL_GOLD","limitations":["New works from same author Nepos, not authenticated school assignments or independent semantic labels.","B01 guided development; new-work proxy fixed before measuring, not reusable as independent test after tuning.","Lookup not morphology correctness; feature probes authored with rules."]}
        return result
def main():
    p=argparse.ArgumentParser();p.add_argument("--db",type=Path);p.add_argument("--compare",action="store_true");a=p.parse_args()
    if a.compare:r=compare()
    elif a.db:r=build(a.db)
    else:p.error("choose --db or --compare")
    print(json.dumps(r,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
