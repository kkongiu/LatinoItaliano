#!/usr/bin/env python3
"""B064-B065: original lexical batches, explicit stems, no third-party lexical payloads."""
import argparse,json,os,sqlite3,tempfile
from pathlib import Path
from collections import Counter,defaultdict
from contextlib import closing
from build_b062 import build as previous
from build_editorial_v1 import ROOT
from build_sense_review_packets import tasks
from morph_b03 import adjective,finite,inf,regular,pronoun
from morph_c27_c28 import noun_rows,verb_rows,WORD
from build_b041_b042 import mixed,deponent,passive,segmented_index
from build_b043 import adj3
from build_c21_c26 import noun_forms,CASES
from import_tei import key
from release_audit import audit
from benchmark_b01 import samples,measure,index
DIR=ROOT/"data/expansion"
LOTS=[DIR/"b064-original.json",DIR/"b064b-original.json",DIR/"b068-original.json"]
def noun_explicit(forms,number="SG"):
    for c,s in zip(("NOM","GEN","DAT","ACC","ABL","VOC"),forms.split()):
        if s!="-":yield s,f"N;{c};{number}",CASES[c]+(" singolare" if number=="SG" else " plurale"),"case."+c.lower()
def participle(stem,code="PERF_PASS"):
    for s,c,a,t in adjective(stem):
        yield s,c.replace("ADJ;POS","V;PART;"+code),"Participio: "+a,t
def perfect(p):
    for m,t,e in (("IND","PERF","i isti it imus istis erunt"),("IND","PLUP","eram eras erat eramus eratis erant"),("IND","FUTPERF","ero eris erit erimus eritis erint"),("SUB","PERF","erim eris erit erimus eritis erint"),("SUB","PLUP","issem isses isset issemus issetis issent")):
        yield from finite(" ".join(p+x for x in e.split()),m,t)
    yield inf(p+"isse","PERF")
def one_adj(lemma,stem,degree="POS",comparative=False):
    for g in ("M","F","N"):
        neut=g=="N"
        sg=[lemma if not comparative or not neut else stem[:-2]+"us",stem+"is",stem+"i",lemma if neut and not comparative else stem[:-2]+"us" if neut else stem+"em",stem+("e" if comparative else "i"),lemma if not comparative or not neut else stem[:-2]+"us"]
        p=("a" if comparative else "ia") if neut else "es"
        pl=[stem+p,stem+("um" if comparative else "ium"),stem+"ibus",stem+p,stem+"ibus",stem+p]
        for n,ss in (("SG",sg),("PL",pl)):
            for c,w in zip(("NOM","GEN","DAT","ACC","ABL","VOC"),ss):
                yield w,f"ADJ;{degree};{g};{c};{n}",CASES[c]+(" singolare" if n=="SG" else " plurale")+f" ({g})","case."+c.lower()
def draft_forms(p):
    k=p["kind"];s=p["stem"];lemma=p["lemma"];pf=p.get("pf")
    if k in ("first_f","first_m"):yield from noun_rows(lemma,"first",s)
    elif k in ("second_n","second_us","second_er"):yield from noun_rows(lemma,k,s)
    elif k.startswith(("third_","fourth_")):yield from noun_forms(lemma,s,k)
    elif k=="plural_f":yield from (x for x in noun_rows(lemma,"first",s) if x[1].endswith("PL"))
    elif k=="adj":yield from adjective(s)
    elif k=="adj_er":yield from adjective(s,nomm=lemma,vocm=lemma)
    elif k=="adj3":yield from adj3(s)
    elif k=="adj3one":yield from one_adj(lemma,s)
    elif k=="name":
        for w,c in zip(s.split(),("GEN","DAT","ACC","ABL")):
            yield w,"PROPN;"+c+";SG",CASES[c]+" singolare","case."+c.lower()
    elif k in ("v1","v2","v3","v4"):
        ini=p["paradigm"].split(",")[-1].strip()
        assert pf.endswith("i")
        yield from verb_rows(k[1],s,pf)
        yield from regular(k[1],s,pf,ini,False)
    elif k=="mix":
        yield from finite(" ".join(s+x for x in "io is it imus itis iunt".split()),"IND","PRES")
        yield from perfect(pf[:-1])
        yield from mixed(s,pf,s+"ere",False)
    elif k in ("dep1","dep3"):
        yield from deponent(k[-1],s,s+("ari" if k=="dep1" else "i"),pf)
    elif k not in ("special","adv","inv"):
        raise ValueError("unrecognized class "+k)
def apply(db,lotfiles,morph=True,*,append_only=False):
    # Append-only calls start from a validated snapshot and verify it in the outer builder.
    old=None if append_only else tasks(db);ids=dict(db.execute("SELECT draft_id,entry_id FROM draft_identity"))
    occupied={r[0] for r in db.execute("SELECT search_key FROM entry")}
    seen_ids=set(ids)
    existing=set() if append_only else {(i,key(s),c) for i,s,c in db.execute("SELECT entry_id,surface,analysis_code FROM form")}
    counts=Counter()
    def add(eid,rows):
        for s,c,a,t in rows:
            if not WORD.fullmatch(s):continue
            sk=key(s);k=(eid,sk,c)
            if k in existing:continue
            fid=db.execute("INSERT INTO form(entry_id,surface,search_key,analysis_code,analysis_it) VALUES(?,?,?,?,?)",(eid,s,sk,c,a)).lastrowid
            db.execute("INSERT INTO form_review VALUES(?,'draft')",(fid,))
            db.execute("INSERT INTO form_topic VALUES(?,?)",(fid,t))
            existing.add(k);counts["new_forms"]+=1
    for lot in lotfiles:
        for p in json.loads(lot.read_text()):
            assert p["status"]=="pending_independent_review" and p["origin"]=="original_editorial_draft"
            assert p["id"] not in seen_ids and key(p["lemma"]) not in occupied and all(g.strip() and g.strip()!="-" for g in p["glosses"]),p
            eid=db.execute("INSERT INTO entry(lemma,search_key,pos,paradigm,review_status) VALUES(?,?,?,?,'draft')",(p["lemma"],key(p["lemma"]),p["pos"],p["paradigm"])).lastrowid
            db.execute("INSERT INTO draft_identity VALUES(?,?)",(eid,p["id"]))
            db.execute("INSERT INTO editorial_proposal_v1 VALUES(?,?,?,'pending_independent_review')",(eid,"B064 original lexical draft","{}"))
            for order,g in enumerate(p["glosses"],1):
                sid=db.execute("INSERT INTO sense(entry_id,sort_order,review_status) VALUES(?,?,'draft')",(eid,order)).lastrowid
                db.execute("INSERT INTO sense_text(sense_id,lang,text,text_role,review_status) VALUES(?,'it',?,'editorial','draft')",(sid,g))
                db.execute("INSERT INTO editorial_sense_queue VALUES(?,'new_proposal')",(sid,))
                counts["new_senses"]+=1
            if morph:add(eid,draft_forms(p))
            occupied.add(key(p["lemma"]));seen_ids.add(p["id"]);counts["new_keys"]+=1
    if morph and not append_only:
        add(ids["l07-g-003"],perfect("coep"))
        for stem in ("petiv","peti"):add(ids["draft-008"],perfect(stem))
        add(ids["draft-008"],regular("3","pet","petivi","petere",True))
        add(ids["draft-008"],verb_rows("3","pet","petivi"))
        add(ids["l07-e-067"],one_adj("maior","maior","COMP",True))
        add(ids["l07-c-072"],one_adj("par","par"))
        add(ids["l07-e-062"],(x for x in adjective("ceter") if x[1].endswith("PL") or ";N;" in x[1]))
        add(ids["l07-a-047"],noun_explicit("locus loci loco locum loco -"))
        add(ids["l07-a-047"],noun_explicit("loci locorum locis locos locis loci","PL"))
        add(ids["l07-a-047"],noun_explicit("loca locorum locis loca locis loca","PL"))
        add(ids["l07-a-059"],noun_explicit("filius filii filio filium filio fili"))
        add(ids["l07-a-059"],noun_explicit("filii filiorum filiis filios filiis filii","PL"))
        add(ids["l07-e-055"],(x for x in adjective("un",pronominal=True) if x[1].endswith("SG")))
        add(ids["draft-105"],noun_explicit("fides fidei fidei fidem fide fides"))
        for ident,lemma,stem,kind in [("l07-d-043","nobilitas","nobilitat","third_f"),("l07-i-065","celeritas","celeritat","third_f"),("l07-h-055","princeps","princip","third_m")]:
            assert db.execute("SELECT lemma FROM entry WHERE id=?",(ids[ident],)).fetchone()[0]==lemma
            add(ids[ident],noun_forms(lemma,stem,kind))
        for ident,stem in [("l07-g-020","repert"),("l07-a-024","iuss"),("l07-h-002","oppress"),("draft-015","dat"),("biennio-b062-005","adiut")]:
            add(ids[ident],participle(stem))
        add(ids["l07-a-019"],[inf("intellegi","PRES","PASS")])
        add(ids["l07-a-029"],[("moriens","V;PART;PRES;ACT","Participio presente","verb.pres")])
        add(ids["l07-g-064"],noun_rows("exsilium","second_n","exili"))
        add(ids["l07-b-027"],mixed("fug","fugi","fugere",False))
        add(ids["l07-f-034"],deponent("3io","aggred","aggredi","aggress"))
    if not append_only:
        after=tasks(db);newids=dict(db.execute("SELECT draft_id,entry_id FROM draft_identity"))
        assert all(after[k]==v for k,v in old.items())
        assert all(newids[k]==v for k,v in ids.items())
        assert not db.execute("SELECT count(*) FROM source_document").fetchone()[0]
        assert db.execute("PRAGMA integrity_check").fetchone()[0]=="ok" and not db.execute("PRAGMA foreign_key_check").fetchall()
    return dict(counts)
def build(output,stage="all",morph=True):
    if output.exists():raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        path=Path(tmp)/"demo.sqlite";previous(path)
        with closing(sqlite3.connect(path)) as db:
            db.execute("PRAGMA foreign_keys=ON")
            with db:
                c=apply(db,LOTS[:1] if stage=="a" else [p for p in LOTS if p.exists()],morph)
                db.execute("UPDATE build_metadata SET value='biennio-b065-original-draft' WHERE key='demo_version'")
            r={"keys":db.execute("SELECT count(DISTINCT search_key) FROM entry").fetchone()[0],"identities":db.execute("SELECT count(*) FROM entry").fetchone()[0],"senses":len(tasks(db)),"forms":db.execute("SELECT count(*) FROM form").fetchone()[0],**c,"verified_senses":0,"status":"DEMONSTRATION_ONLY"}
        assert not audit(path)["release_ready"]
        os.link(path,output)
    return r
def compare():
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp);old=folder/"old.sqlite";new=folder/"new.sqlite";previous(old);r=build(new)
        with closing(sqlite3.connect(old)) as db:a=index(db)
        with closing(sqlite3.connect(new)) as db:b=index(db)
        groups={}
        for name,path in [("B01",ROOT/"data/audit/b01-biennio-proxy.json"),("B061_development",ROOT/"data/audit/b061-new-proxy.json"),("B069_fresh",ROOT/"data/audit/b069-new-proxy.json")]:
            if not path.exists():continue
            ws,meta=samples(folder,path)
            ext=defaultdict(set,{k:set(v) for k,v in b[1].items()})
            ext.update(segmented_index(ws,*b))
            groups[name]={"before":measure(ws,*a),"after":measure(ws,*b),"with_segmentation":measure(ws,b[0],ext),"snapshots":meta}
        return {"build":r,"groups":groups,"status":"CLASSICAL_PROXY_ONLY"}
def main():
    p=argparse.ArgumentParser();p.add_argument("--db",type=Path);p.add_argument("--compare",action="store_true");a=p.parse_args()
    print(json.dumps(compare() if a.compare else build(a.db),ensure_ascii=False),flush=True)
if __name__=="__main__":main()
