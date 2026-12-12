#!/usr/bin/env python3
"""C27-C32 original-only offline demo; separate source-package readiness audit."""
import argparse,json,os,sqlite3,tempfile
from pathlib import Path
from collections import Counter,defaultdict
from contextlib import closing
from build_c21_c26 import build as build_c26,ROOT,SPEC
from build_sense_review_packets import tasks
from morph_c27_c28 import expand
from import_tei import key
from release_audit import audit
FIXTURE=ROOT/"data/audit/c29-heldout-diagnostic.json"
def rank(db,lemma,context):
    import re
    words={key(x) for x in re.findall(r"[^\W\d_]+",context)}
    scores=Counter()
    for ident,cue in db.execute("""SELECT d.draft_id,c.cue FROM demo_context_cue c JOIN sense s ON s.id=c.sense_id
        JOIN entry e ON e.id=s.entry_id JOIN draft_identity d ON d.entry_id=e.id WHERE e.search_key=?""",(key(lemma),)):
        if cue in words:scores[ident]+=1
    # Ties or no evidence: explicit abstention, never choose alphabetically.
    if not scores:return None
    best=max(scores.values());top=[i for i,n in scores.items() if n==best]
    return top[0] if len(top)==1 else None
def source_plan(registry):
    sources={x["key"]:x for x in registry["sources"]}
    plan=[]
    for k in ("original-editorial","kaikki-it","latinwordnet","multiwordnet-it","zenodo-forms"):
        x=sources[k]
        plan.append({"key":k,"lane":x["lane"],"license":x["license"],"status":x["status"],"approved_snapshot_count":len(x["approved_snapshots"]),
            "eligible_for_release":x["status"]=="approved" and bool(x["approved_snapshots"])})
    # This is a readiness plan, not an actual packaging authorization.
    return {"components":plan,"approved_components":sum(x["eligible_for_release"] for x in plan),
        "third_party_packaging_enabled":False,"persistent_mixed_index":False}
def build(output):
    if output.exists():raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    spec=json.loads(FIXTURE.read_text())
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        path=Path(tmp)/"demo.sqlite";previous=build_c26(path)
        with closing(sqlite3.connect(path)) as db:
            db.execute("PRAGMA foreign_keys=ON")
            before=tasks(db);ids=dict(db.execute("SELECT draft_id,entry_id FROM draft_identity"))
            with db:
                morph=expand(db)
                db.execute("UPDATE build_metadata SET value='c32-original-1000' WHERE key='demo_version'")
                # Store display-only metadata, no pending external source payload.
                db.execute("INSERT INTO build_metadata VALUES('external_components','not_bundled_pending_review')")
            morph_results=[]
            for p in spec["morphology"]:
                exists=bool(db.execute("""SELECT 1 FROM form f JOIN entry e ON e.id=f.entry_id
                    JOIN draft_identity d ON d.entry_id=e.id
                    WHERE f.search_key=? AND e.search_key=? AND (? IS NULL OR d.draft_id=?) LIMIT 1""",(key(p["surface"]),key(p["lemma"]),p.get("draft_id"),p.get("draft_id"))).fetchone())
                morph_results.append({**p,"retrieved":exists,"pass":exists==p["expected"]})
            context_results=[]
            for p in spec["context"]:
                got=rank(db,p["lemma"],p["context"])
                context_results.append({"id":p["id"],"expected":p["expected"],"prediction":got,"pass":got==p["expected"]})
            assert tasks(db)==before and ids==dict(db.execute("SELECT draft_id,entry_id FROM draft_identity"))
            assert not db.execute("SELECT count(*) FROM source_document").fetchone()[0]
            assert db.execute("PRAGMA integrity_check").fetchone()[0]=="ok" and not db.execute("PRAGMA foreign_key_check").fetchall()
            forms=db.execute("SELECT count(*) FROM form").fetchone()[0]
            distinct=db.execute("SELECT count(DISTINCT search_key) FROM form").fetchone()[0]
            nkeys=db.execute("SELECT count(DISTINCT entry_id) FROM form").fetchone()[0]
        assert not audit(path)["release_ready"]
        os.link(path,output)
    return {"keys":previous["keys"],"identities":previous["identities"],"senses":previous["senses"],"forms":forms,"distinct_form_keys":distinct,
      "identities_with_forms":nkeys,"morphology":morph,"morphology_probes":morph_results,
      "context":{"cases":len(context_results),"correct":sum(x["pass"] for x in context_results),
        "answered":sum(x["prediction"] is not None for x in context_results),"correct_answered":sum(x["pass"] and x["prediction"] is not None for x in context_results),
        "expected_abstention":sum(x["expected"] is None for x in context_results),"details":context_results,"status":spec["status"]},
      "source_readiness":source_plan(json.loads((ROOT/"data/licenses/source-registry.json").read_text())),
      "verified_senses":0,"database_bytes":output.stat().st_size,"status":"DEMONSTRATION_ONLY"}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--db",type=Path,required=True);a=p.parse_args()
    print(json.dumps(build(a.db),ensure_ascii=False),flush=True)
if __name__=="__main__":main()
