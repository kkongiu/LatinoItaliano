#!/usr/bin/env python3
"""B05.2: stable sense-linked teaching notes and targeted original draft morphology."""
import argparse,json,os,sqlite3,tempfile
from pathlib import Path
from contextlib import closing
from collections import Counter
from build_b043 import build as previous
from build_editorial_v1 import ROOT
from build_sense_review_packets import tasks
from morph_b03 import finite,inf
from import_tei import key
from release_audit import audit
from benchmark_b01 import samples,measure,index
NOTE=ROOT/"data/expansion/b052-didactic-notes.json"
def forms_for_compound(pres_prefix,perfect_prefix,infinitive):
    # Explicit prefixes, not a general compound guessing algorithm.
    for mood,tense,forms in (
      ("IND","PRES","sum es est sumus estis sunt"),
      ("IND","IMPF","eram eras erat eramus eratis erant"),
      ("IND","FUT","ero eris erit erimus eritis erunt"),
      ("SUB","PRES","sim sis sit simus sitis sint"),
      ("SUB","IMPF","essem esses esset essemus essetis essent")):
        yield from finite(" ".join(pres_prefix+s for s in forms.split()),mood,tense)
    yield inf(infinitive,"PRES")
    for mood,tense,forms in (
      ("IND","PERF","fui fuisti fuit fuimus fuistis fuerunt"),
      ("IND","PLUP","fueram fueras fuerat fueramus fueratis fuerant"),
      ("IND","FUTPERF","fuero fueris fuerit fuerimus fueritis fuerint"),
      ("SUB","PERF","fuerim fueris fuerit fuerimus fueritis fuerint"),
      ("SUB","PLUP","fuissem fuisses fuisset fuissemus fuissetis fuissent")):
        yield from finite(" ".join(perfect_prefix+s for s in forms.split()),mood,tense)
    yield inf(perfect_prefix+"fuisse","PERF")
def apply(db):
    old=tasks(db);ids=dict(db.execute("SELECT draft_id,entry_id FROM draft_identity"))
    existing={(i,key(s),c) for i,s,c in db.execute("SELECT entry_id,surface,analysis_code FROM form")}
    counts=Counter()
    for ident,lemma,pre,pf,ini in [
       ("l07-d-029","praesum","prae","prae","praeesse"),
       ("l07-d-028","desum","de","de","deesse"),
       ("l07-d-031","intersum","inter","inter","interesse"),
       ("l07-d-026","absum","ab","a","abesse")]:
        eid=ids[ident];assert db.execute("SELECT lemma FROM entry WHERE id=?",(eid,)).fetchone()[0]==lemma
        for s,c,a,t in forms_for_compound(pre,pf,ini):
            k=(eid,key(s),c)
            if k in existing:continue
            fid=db.execute("INSERT INTO form(entry_id,surface,search_key,analysis_code,analysis_it) VALUES(?,?,?,?,?)",(eid,s,key(s),c,a)).lastrowid
            db.execute("INSERT INTO form_review VALUES(?,'draft')",(fid,))
            db.execute("INSERT INTO form_topic VALUES(?,?)",(fid,t))
            existing.add(k);counts["new_forms"]+=1
    # General pedagogical notes remain tied to an exact existing draft sense.
    db.execute("""CREATE TABLE biennio_didactic_note(sense_id INTEGER PRIMARY KEY REFERENCES sense(id),fingerprint TEXT NOT NULL,note TEXT NOT NULL,latin TEXT NOT NULL,italian TEXT NOT NULL,status TEXT NOT NULL)""")
    seen=set()
    for p in json.loads(NOTE.read_text()):
        tid=f'{p["id"]}:{p["order"]}';t=old[tid]
        assert t["gloss"]==p["expected_gloss"] and tid not in seen and p["status"]=="pending_independent_review"
        sid=db.execute("SELECT id FROM sense WHERE entry_id=? AND sort_order=?",(ids[p["id"]],p["order"])).fetchone()[0]
        db.execute("INSERT INTO biennio_didactic_note VALUES(?,?,?,?,?,?)",(sid,t["fingerprint"],p["note"],p["latin"],p["italian"],p["status"]))
        # Display in existing app locution section, clearly marked as constructed example.
        db.execute("INSERT OR IGNORE INTO demo_locution VALUES(?,?,?,?)",(sid,p["latin"],p["italian"],"Esempio didattico costruito, da validare. "+p["note"]))
        seen.add(tid);counts["didactic_notes"]+=1
    assert tasks(db)==old and dict(db.execute("SELECT draft_id,entry_id FROM draft_identity"))==ids
    assert not db.execute("SELECT count(*) FROM source_document").fetchone()[0]
    assert db.execute("PRAGMA integrity_check").fetchone()[0]=="ok" and not db.execute("PRAGMA foreign_key_check").fetchall()
    return dict(counts)
def build(output):
    if output.exists():raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        path=Path(tmp)/"demo.sqlite";r=previous(path)
        with closing(sqlite3.connect(path)) as db:
            db.execute("PRAGMA foreign_keys=ON")
            with db:
                c=apply(db)
                db.execute("UPDATE build_metadata SET value='biennio-b052-original-draft' WHERE key='demo_version'")
            r={**r,**c,"forms":db.execute("SELECT count(*) FROM form").fetchone()[0],"verified_senses":0}
        assert not audit(path)["release_ready"]
        os.link(path,output)
    return r
def compare():
    with tempfile.TemporaryDirectory() as d:
        folder=Path(d);old=folder/"old.sqlite";new=folder/"new.sqlite";previous(old);r=build(new)
        groups,_=samples(folder,ROOT/"data/audit/b043-new-proxy.json")
        with closing(sqlite3.connect(old)) as db:a=measure(groups,*index(db))
        with closing(sqlite3.connect(new)) as db:b=measure(groups,*index(db))
        return {"build":r,"before":a,"after":b,"status":"previously_observed_proxy_now_development_only"}
def main():
    p=argparse.ArgumentParser();p.add_argument("--db",type=Path);p.add_argument("--compare",action="store_true");a=p.parse_args()
    print(json.dumps(compare() if a.compare else build(a.db),ensure_ascii=False),flush=True)
if __name__=="__main__":main()
