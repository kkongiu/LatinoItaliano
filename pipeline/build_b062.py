#!/usr/bin/env python3
"""B06.2: focused original editorial gaps; new-work proxy separate from development."""
import argparse,json,os,sqlite3,tempfile
from pathlib import Path
from collections import Counter
from contextlib import closing
from build_b052 import build as previous
from build_editorial_v1 import ROOT
from build_sense_review_packets import tasks
from morph_b03 import adjective,finite,inf,regular
from morph_c27_c28 import noun_rows,verb_rows,WORD
from build_b041_b042 import mixed,deponent,passive
from build_b043 import adj3
from build_c21_c26 import noun_forms,CASES
from import_tei import key
from release_audit import audit
from benchmark_b01 import samples,measure,index
LOT=ROOT/"data/expansion/b062-original.json"
FRESH=ROOT/"data/audit/b061-new-proxy.json"
DEV=ROOT/"data/audit/b043-new-proxy.json"
def apply(db):
    old=tasks(db);ids=dict(db.execute("SELECT draft_id,entry_id FROM draft_identity"))
    occupied={r[0] for r in db.execute("SELECT search_key FROM entry")}
    existing={(i,key(s),c) for i,s,c in db.execute("SELECT entry_id,surface,analysis_code FROM form")}
    counts=Counter()
    def add(eid,rows):
        for s,c,a,t in rows:
            k=(eid,key(s),c)
            if k in existing or not WORD.fullmatch(s):continue
            fid=db.execute("INSERT INTO form(entry_id,surface,search_key,analysis_code,analysis_it) VALUES(?,?,?,?,?)",(eid,s,key(s),c,a)).lastrowid
            db.execute("INSERT INTO form_review VALUES(?,'draft')",(fid,))
            db.execute("INSERT INTO form_topic VALUES(?,?)",(fid,t))
            existing.add(k);counts["b062_new_forms"]+=1
    for p in json.loads(LOT.read_text()):
        assert p["status"]=="pending_independent_review" and p["origin"]=="original_editorial_draft"
        assert p["id"] not in ids and key(p["lemma"]) not in occupied and p["glosses"],p
        eid=db.execute("INSERT INTO entry(lemma,search_key,pos,paradigm,review_status) VALUES(?,?,?,?,'draft')",(p["lemma"],key(p["lemma"]),p["pos"],p["paradigm"])).lastrowid
        db.execute("INSERT INTO draft_identity VALUES(?,?)",(eid,p["id"]))
        db.execute("INSERT INTO editorial_proposal_v1 VALUES(?,?,?,'pending_independent_review')",(eid,"B06 gap; original draft","{}"))
        for order,g in enumerate(p["glosses"],1):
            sid=db.execute("INSERT INTO sense(entry_id,sort_order,review_status) VALUES(?,?,'draft')",(eid,order)).lastrowid
            db.execute("INSERT INTO sense_text(sense_id,lang,text,text_role,review_status) VALUES(?,'it',?,'editorial','draft')",(sid,g))
            db.execute("INSERT INTO editorial_sense_queue VALUES(?,'new_proposal')",(sid,))
            counts["b062_new_senses"]+=1
        k,s,pf=p["kind"],p["stem"],p["pf"]
        if k in ("first","second_us"):add(eid,noun_rows(p["lemma"],k,s))
        elif k in ("v1","v3"):
            ini=p["paradigm"].split(",")[-1].strip()
            add(eid,verb_rows(k[1],s,pf));add(eid,regular(k[1],s,pf,ini,False))
        elif k=="mixed":
            add(eid,finite("deficio deficis deficit deficimus deficitis deficiunt","IND","PRES"))
            add(eid,finite("defeci defecisti defecit defecimus defecistis defecerunt","IND","PERF"))
            add(eid,mixed(s,pf,"deficere",False))
        elif k in ("dep1","dep3"):add(eid,deponent(k[-1],s,s+("ari" if k=="dep1" else "i"),pf))
        elif k=="adj3er":
            add(eid,[(p["lemma"] if c in ("ADJ;POS;M;NOM;SG","ADJ;POS;M;VOC;SG") else w,c,a,t) for w,c,a,t in adj3(s)])
        elif k=="name":
            add(eid,[(w,"PROPN;"+c+";SG",CASES[c]+" singolare","case."+c.lower()) for w,c in zip(s.split(),("GEN","DAT","ACC","ABL"))])
        if p["lemma"] in ("queo","nequeo"):
            add(eid,[(("queunt" if p["lemma"]=="queo" else "nequeunt"),"V;IND;PRES;ACT;3;PL","Indicativo presente attivo, 3ª persona plurale","verb.pres")])
        occupied.add(key(p["lemma"]));counts["b062_new_keys"]+=1
    for ident,lemma,stem,kind in [("l07-b-044","dux","duc","third_m"),("l07-h-080","societas","societat","third_f"),("l07-i-066","magnitudo","magnitudin","third_f"),("l07-d-045","servitus","servitut","third_f"),("l07-d-038","honor","honor","third_m")]:
        eid=ids[ident];assert db.execute("SELECT lemma FROM entry WHERE id=?",(eid,)).fetchone()[0]==lemma
        add(eid,noun_forms(lemma,stem,kind))
    add(ids["l07-d-038"],[("honos","N;NOM;SG","Nominativo singolare, variante","case.nom")])
    add(ids["l07-h-094"],adj3("militar"))
    add(ids["l07-e-044"],[("neminem","PRO;ACC;SG","Accusativo singolare","case.acc"),("nemini","PRO;DAT;SG","Dativo singolare","case.dat")])
    add(ids["draft-042"],[(s,"N;"+c+";"+n,CASES[c]+(" singolare" if n=="SG" else " plurale"),"case."+c.lower()) for s,c,n in [("domum","ACC","SG"),("domo","ABL","SG"),("domus","GEN","SG"),("domui","DAT","SG"),("domos","ACC","PL"),("domuum","GEN","PL"),("domibus","DAT","PL"),("domibus","ABL","PL")]])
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
                db.execute("UPDATE build_metadata SET value='biennio-b062-original-draft' WHERE key='demo_version'")
            r={"keys":db.execute("SELECT count(DISTINCT search_key) FROM entry").fetchone()[0],"identities":db.execute("SELECT count(*) FROM entry").fetchone()[0],"senses":len(tasks(db)),"forms":db.execute("SELECT count(*) FROM form").fetchone()[0],**counts,"verified_senses":0,"status":"DEMONSTRATION_ONLY"}
        assert not audit(path)["release_ready"]
        os.link(path,output)
    return r
def compare():
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp);a=f/"old.sqlite";b=f/"new.sqlite";previous(a);r=build(b)
        with closing(sqlite3.connect(a)) as db:old=index(db)
        with closing(sqlite3.connect(b)) as db:new=index(db)
        dev,dm=samples(f,DEV);fresh,fm=samples(f,FRESH)
        return {"build":r,"development":{"before":measure(dev,*old),"after":measure(dev,*new)},"new_work_proxy":{"before":measure(fresh,*old),"after":measure(fresh,*new)},"snapshots":fm,"status":"CLASSICAL_PROXY_ONLY"}
def main():
    p=argparse.ArgumentParser();p.add_argument("--db",type=Path);p.add_argument("--compare",action="store_true");a=p.parse_args()
    print(json.dumps(compare() if a.compare else build(a.db),ensure_ascii=False),flush=True)
if __name__=="__main__":main()
