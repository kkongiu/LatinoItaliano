#!/usr/bin/env python3
"""B04.3: small original draft lot; no external glosses or fabricated review."""
import argparse,json,os,sqlite3,tempfile
from pathlib import Path
from contextlib import closing
from collections import Counter
from build_b041_b042 import build as previous
from build_editorial_v1 import ROOT
from build_sense_review_packets import tasks
from morph_b03 import adjective,finite,inf
from morph_c27_c28 import noun_rows
from build_c21_c26 import noun_forms,CASES
from import_tei import key
from release_audit import audit
LOT=ROOT/"data/expansion/biennio-b043-original.json"
def adj3(stem):
    for g in ("M","F","N"):
        sg="e is i e i e" if g=="N" else "is is i em i is"
        pl="ia ium ibus ia ibus ia" if g=="N" else "es ium ibus es ibus es"
        for n,ss in (("SG",sg),("PL",pl)):
            for c,e in zip(("NOM","GEN","DAT","ACC","ABL","VOC"),ss.split()):
                yield stem+e,f"ADJ;POS;{g};{c};{n}",CASES[c]+(" singolare" if n=="SG" else " plurale")+f" ({g})","case."+c.lower()
def apply(db):
    old=tasks(db);ids=dict(db.execute("SELECT draft_id,entry_id FROM draft_identity"))
    occupied={r[0] for r in db.execute("SELECT search_key FROM entry")}
    existing={(i,key(s),c) for i,s,c in db.execute("SELECT entry_id,surface,analysis_code FROM form")}
    counts=Counter()
    def add(eid,rows):
        for s,c,a,t in rows:
            k=(eid,key(s),c)
            if k in existing:continue
            fid=db.execute("INSERT INTO form(entry_id,surface,search_key,analysis_code,analysis_it) VALUES(?,?,?,?,?)",(eid,s,key(s),c,a)).lastrowid
            db.execute("INSERT INTO form_review VALUES(?,'draft')",(fid,))
            db.execute("INSERT INTO form_topic VALUES(?,?)",(fid,t))
            existing.add(k);counts["new_forms"]+=1
    for p in json.loads(LOT.read_text()):
        assert p["status"]=="pending_independent_review" and p["origin"]=="original_editorial_draft"
        assert p["id"] not in ids and key(p["lemma"]) not in occupied and p["glosses"],p
        eid=db.execute("INSERT INTO entry(lemma,search_key,pos,paradigm,review_status) VALUES(?,?,?,?,'draft')",(p["lemma"],key(p["lemma"]),p["pos"],p["paradigm"])).lastrowid
        db.execute("INSERT INTO draft_identity VALUES(?,?)",(eid,p["id"]))
        db.execute("INSERT INTO editorial_proposal_v1 VALUES(?,?,?,'pending_independent_review')",(eid,"Biennio functional-word or diagnostic-gap draft","{}"))
        for order,g in enumerate(p["glosses"],1):
            sid=db.execute("INSERT INTO sense(entry_id,sort_order,review_status) VALUES(?,?,'draft')",(eid,order)).lastrowid
            db.execute("INSERT INTO sense_text(sense_id,lang,text,text_role,review_status) VALUES(?,'it',?,'editorial','draft')",(sid,g))
            db.execute("INSERT INTO editorial_sense_queue VALUES(?,'new_proposal')",(sid,))
            counts["new_senses"]+=1
        k=p["kind"];s=p["stem"]
        if k=="adj":add(eid,adjective(s))
        elif k=="adjpl":add(eid,(x for x in adjective(s) if x[1].endswith(";PL")))
        elif k=="adj3":add(eid,adj3(s))
        elif k and k.startswith("third"):add(eid,noun_forms(p["lemma"],s,k))
        elif k=="second_n":add(eid,noun_rows(p["lemma"],k,s))
        occupied.add(key(p["lemma"]));counts["new_keys"]+=1
    for ident,lemma,stem,kind in [("l07-h-045","eques","equit","third_m"),("l07-h-073","multitudo","multitudin","third_f"),("l07-i-067","difficultas","difficultat","third_f")]:
        eid=ids[ident];assert db.execute("SELECT lemma FROM entry WHERE id=?",(eid,)).fetchone()[0]==lemma
        add(eid,noun_forms(lemma,stem,kind))
    for ident,stem in [("l07-a-090","difficil"),("l07-b-086","facil")]:
        add(ids[ident],adj3(stem))
        add(ids[ident],[(s,c.replace("ADJ;POS","ADJ;SUP"),"Superlativo: "+a,t) for s,c,a,t in adjective(stem+"lim")])
    add(ids["draft-022"],[(s,c.replace(";ACT;",";SEMIPASS;"),a.replace("attivo","di fio (valore di divenire o passivo di facio)"),t) for s,c,a,t in finite("fiam fias fiat fiamus fiatis fiant","SUB","PRES")])
    add(ids["l07-d-018"],finite("soleo soles solet solemus soletis solent","IND","PRES"))
    after=tasks(db);newids=dict(db.execute("SELECT draft_id,entry_id FROM draft_identity"))
    assert all(after[k]==v for k,v in old.items())
    assert all(newids[k]==v for k,v in ids.items())
    assert not db.execute("SELECT count(*) FROM source_document").fetchone()[0]
    assert db.execute("PRAGMA integrity_check").fetchone()[0]=="ok" and not db.execute("PRAGMA foreign_key_check").fetchall()
    return dict(counts)
def build(output):
    if output.exists():raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        path=Path(tmp)/"demo.sqlite";previous(path)
        with closing(sqlite3.connect(path)) as db:
            db.execute("PRAGMA foreign_keys=ON")
            with db:
                counts=apply(db)
                db.execute("UPDATE build_metadata SET value='biennio-b043-original-draft' WHERE key='demo_version'")
            r={"keys":db.execute("SELECT count(DISTINCT search_key) FROM entry").fetchone()[0],"identities":db.execute("SELECT count(*) FROM entry").fetchone()[0],"senses":len(tasks(db)),"forms":db.execute("SELECT count(*) FROM form").fetchone()[0],**counts,"verified_senses":0,"status":"DEMONSTRATION_ONLY"}
        assert not audit(path)["release_ready"]
        os.link(path,output)
    return r
def main():
    p=argparse.ArgumentParser();p.add_argument("--db",type=Path,required=True);a=p.parse_args()
    print(json.dumps(build(a.db),ensure_ascii=False),flush=True)
if __name__=="__main__":main()
