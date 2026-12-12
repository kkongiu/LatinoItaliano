#!/usr/bin/env python3
"""B070: append original lexical drafts to the exact B068 baseline."""
import argparse,json,os,sqlite3,tempfile,shutil,time
from pathlib import Path
from contextlib import closing
from build_b067 import build as previous
from build_b065 import apply
from build_sense_review_packets import tasks
from release_audit import audit
from build_editorial_v1 import ROOT
LOTS=sorted((ROOT/"data/b070").glob("lot-*.json"))
def build(output,baseline=None,reference=False):
    started=time.perf_counter()
    if output.exists(): raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        path=Path(tmp)/"demo.sqlite"
        if baseline is None:
            before=previous(path)
            assert before['keys']==3807,before
        else:
            shutil.copyfile(baseline,path)
        baseline_seconds=time.perf_counter()-started
        with closing(sqlite3.connect(path)) as db:
            db.execute("PRAGMA foreign_keys=ON")
            assert db.execute("SELECT count(DISTINCT search_key) FROM entry").fetchone()==(3807,)
            assert db.execute("SELECT count(*) FROM source_document").fetchone()==(0,)
            assert db.execute("SELECT value FROM build_metadata WHERE key='release_status'").fetchone()==("DEMONSTRATION_ONLY",)
            old=tasks(db)
            ids=dict(db.execute("SELECT draft_id,entry_id FROM draft_identity"))
            examples=db.execute("SELECT count(*) FROM classical_example").fetchone()[0]
            with db:
                t=time.perf_counter()
                c=apply(db,LOTS,append_only=not reference)
                append_seconds=time.perf_counter()-t
                db.execute("UPDATE build_metadata SET value='biennio-b070-original-draft' WHERE key='demo_version'")
            after=tasks(db)
            assert all(after[k]==v for k,v in old.items())
            newids=dict(db.execute("SELECT draft_id,entry_id FROM draft_identity"))
            assert all(newids[k]==v for k,v in ids.items())
            assert db.execute("SELECT count(*) FROM classical_example").fetchone()[0]==examples
            assert not db.execute("PRAGMA foreign_key_check").fetchall()
            assert db.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
            assert db.execute("SELECT count(*) FROM source_document").fetchone()[0]==0
            result={"keys":db.execute("SELECT count(DISTINCT search_key) FROM entry").fetchone()[0],"identities":db.execute("SELECT count(*) FROM entry").fetchone()[0],"senses":len(after),"forms":db.execute("SELECT count(*) FROM form").fetchone()[0],"classical_associations":examples,**c,"verified_senses":0,"status":"DEMONSTRATION_ONLY"}
            assert result["keys"]==3807+sum(len(json.loads(x.read_text())) for x in LOTS)
            assert examples==15 and len(old)==4952
        assert not audit(path)["release_ready"]
        os.link(path,output)
    result['timing_s']={'baseline':round(baseline_seconds,4),'append':round(append_seconds,4),'total':round(time.perf_counter()-started,4)}
    return result
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--db",type=Path,required=True)
    p.add_argument("--baseline",type=Path,help="Reuse a B068 snapshot from the same source revision")
    p.add_argument("--reference",action="store_true",help="Run the historical full-scan append for equivalence checks")
    a=p.parse_args()
    print(json.dumps(build(a.db,a.baseline,a.reference),ensure_ascii=False),flush=True)
