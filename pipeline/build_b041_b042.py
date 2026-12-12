#!/usr/bin/env python3
"""B04.1/B04.2 original-only draft; segmentation is candidate-only."""
import argparse,json,os,sqlite3,tempfile
from pathlib import Path
from contextlib import closing
from collections import Counter,defaultdict
from build_b04 import build as build_b04
from build_editorial_v1 import ROOT
from build_sense_review_packets import tasks
from morph_b03 import adjective,finite,inf,regular,TRANSITIVE
from morph_c27_c28 import verb_class,IRREGULAR,verb_rows,WORD
from build_c21_c26 import CASES,noun_forms
from import_tei import key
from benchmark_b01 import samples,measure,index
from release_audit import audit
LOT=ROOT/"data/expansion/biennio-b041-names.json"
PROTECTED=set("atque neque namque itaque quoque quisque uterque ubique undique usque denique absque quicumque qualiscumque quacumque ubicumque utcumque quandocumque quaecumque quodcumque quique aliquisque quinque torque siue neue salue caue aue bene male paene sine pane mane".split())
SUFFIXES=(("que","-que: e"),("ue","-ve: o"),("ne","-ne: particella interrogativa"))
def splits(word,known):
    if word in known or word in PROTECTED:return []
    return [(word[:-len(s)],label) for s,label in SUFFIXES if word.endswith(s) and len(word)-len(s)>=2 and word[:-len(s)] in known]
def segmented_index(groups,direct,forms):
    known=set(direct)|set(forms);extra={}
    for w in set(x for ws in groups.values() for x in ws):
        candidates=set()
        for b,_ in splits(w,known):candidates.update(direct.get(b,set())|forms.get(b,set()))
        if candidates:extra[w]=candidates
    return extra
def passive(kind,stem,infinitive):
    ends={
      "1":("abar abaris abatur abamur abamini abantur","abor aberis abitur abimur abimini abuntur","er eris etur emur emini entur"),
      "2":("ebar ebaris ebatur ebamur ebamini ebantur","ebor eberis ebitur ebimur ebimini ebuntur","ear earis eatur eamur eamini eantur"),
      "3":("ebar ebaris ebatur ebamur ebamini ebantur","ar eris etur emur emini entur","ar aris atur amur amini antur"),
      "4":("iebar iebaris iebatur iebamur iebamini iebantur","iar ieris ietur iemur iemini ientur","iar iaris iatur iamur iamini iantur"),
      "3io":("iebar iebaris iebatur iebamur iebamini iebantur","iar ieris ietur iemur iemini ientur","iar iaris iatur iamur iamini iantur")}
    for m,t,e in (("IND","IMPF",ends[kind][0]),("IND","FUT",ends[kind][1]),("SUB","PRES",ends[kind][2])):
        yield from finite(" ".join(stem+x for x in e.split()),m,t,"PASS")
    yield from finite(" ".join(infinitive+x for x in "r ris tur mur mini ntur".split()),"SUB","IMPF","PASS")
def mixed(stem,perfect,infinitive,can_pass):
    for m,t,e in (("IND","IMPF","iebam iebas iebat iebamus iebatis iebant"),("IND","FUT","iam ies iet iemus ietis ient"),("SUB","PRES","iam ias iat iamus iatis iant")):
        yield from finite(" ".join(stem+x for x in e.split()),m,t)
    yield from finite(" ".join(infinitive+x for x in "m s t mus tis nt".split()),"SUB","IMPF")
    yield inf(infinitive,"PRES")
    p=perfect[:-1]
    yield inf(p+"isse","PERF")
    for m,t,e in (("IND","PLUP","eram eras erat eramus eratis erant"),("IND","FUTPERF","ero eris erit erimus eritis erint"),("SUB","PERF","erim eris erit erimus eritis erint"),("SUB","PLUP","issem isses isset issemus issetis issent")):
        yield from finite(" ".join(p+x for x in e.split()),m,t)
    if can_pass:
        yield from finite(" ".join(stem+x for x in "ior eris itur imur imini iuntur".split()),"IND","PRES","PASS")
        yield inf(stem+"i","PRES","PASS")
        yield from passive("3io",stem,infinitive)
DEP={
"l07-a-027":("sequor","sequ","3","sequi","secut"),"l07-a-028":("loquor","loqu","3","loqui","locut"),
"l07-a-029":("morior","mor","3io","mori","mortu"),"l07-a-030":("nascor","nasc","3","nasci","nat"),
"l07-a-031":("proficiscor","proficisc","3","proficisci","profect"),"l07-d-005":("hortor","hort","1","hortari","hortat"),
"l07-d-010":("arbitror","arbitr","1","arbitrari","arbitrat"),"l07-d-011":("conor","con","1","conari","conat"),
"l07-d-012":("utor","ut","3","uti","us"),"l07-d-013":("fruor","fru","3","frui","fruct"),
"l07-d-015":("patior","pat","3io","pati","pass")}
def deponent(kind,stem,infinitive,part):
    ends={"1":"or aris atur amur amini antur","3":"or eris itur imur imini untur","3io":"ior eris itur imur imini iuntur"}[kind]
    for s,c,a,t in finite(" ".join(stem+x for x in ends.split()),"IND","PRES","PASS"):
        yield s,c.replace(";PASS;",";DEP;"),a.replace("passivo","deponente (forma passiva)"),t
    yield infinitive,"V;INF;PRES;DEP","Infinito presente deponente","verb.pres"
    for s,c,a,t in passive(kind,stem,stem+("are" if kind=="1" else "ere")):
        yield s,c.replace(";PASS;",";DEP;"),a.replace("passivo","deponente (forma passiva)"),t
    for s,c,a,t in adjective(part):
        yield s,c.replace("ADJ;POS","V;PART;PERF_DEP"),"Participio perfetto deponente: "+a,t
def apply(db,stage):
    old=tasks(db);ids=dict(db.execute("SELECT draft_id,entry_id FROM draft_identity"))
    occupied={r[0] for r in db.execute("SELECT search_key FROM entry")}
    existing={(i,key(s),c) for i,s,c in db.execute("SELECT entry_id,surface,analysis_code FROM form")}
    counts=Counter()
    def add(eid,rows,cat):
        for s,c,a,t in rows:
            k=(eid,key(s),c)
            if k in existing or not WORD.fullmatch(s):continue
            fid=db.execute("INSERT INTO form(entry_id,surface,search_key,analysis_code,analysis_it) VALUES(?,?,?,?,?)",(eid,s,key(s),c,a)).lastrowid
            db.execute("INSERT INTO form_review VALUES(?,'draft')",(fid,))
            db.execute("INSERT INTO form_topic VALUES(?,?)",(fid,t))
            existing.add(k);counts[cat]+=1
    if stage==1:
        db.execute("INSERT OR IGNORE INTO grammar_topic VALUES(?,?,?,'draft')",("orth.variant","Varianti ortografiche","La grafia può variare secondo epoca ed edizione."))
        for p in json.loads(LOT.read_text()):
            assert p["status"]=="pending_independent_review" and key(p["lemma"]) not in occupied and p["id"] not in ids
            eid=db.execute("INSERT INTO entry(lemma,search_key,pos,paradigm,review_status) VALUES(?,?,?,?,'draft')",(p["lemma"],key(p["lemma"]),"nome proprio",p["paradigm"])).lastrowid
            db.execute("INSERT INTO draft_identity VALUES(?,?)",(eid,p["id"]))
            db.execute("INSERT INTO editorial_proposal_v1 VALUES(?,?,?,'pending_independent_review')",(eid,"B04.1 original proper-name draft; not independent verification","{}"))
            sid=db.execute("INSERT INTO sense(entry_id,sort_order,review_status) VALUES(?,1,'draft')",(eid,)).lastrowid
            db.execute("INSERT INTO sense_text(sense_id,lang,text,text_role,review_status) VALUES(?,'it',?,'editorial','draft')",(sid,p["gloss"]))
            db.execute("INSERT INTO editorial_sense_queue VALUES(?,'new_proposal')",(sid,))
            n=p["number"]
            add(eid,[(s,"PROPN;"+c+";"+n,CASES[c]+(" singolare" if n=="SG" else " plurale"),"case."+c.lower()) for s,c in zip(p["forms"],("GEN","DAT","ACC","ABL"))],"proper_name_forms")
            occupied.add(key(p["lemma"]));counts["new_names"]+=1
        for ident,s,lemma in [("l07-b-094","set","sed"),("l07-c-095","aput","apud")]:
            eid=ids[ident];assert db.execute("SELECT lemma FROM entry WHERE id=?",(eid,)).fetchone()[0]==lemma
            add(eid,[(s,"VAR;ORTH","Variante ortografica di "+lemma,"orth.variant")],"orthography")
    else:
        for ident,eid,lemma,pos,par in db.execute("SELECT d.draft_id,e.id,e.lemma,e.pos,e.paradigm FROM draft_identity d JOIN entry e ON e.id=d.entry_id ORDER BY d.draft_id").fetchall():
            if ident in DEP:
                name,stem,kind,infinitive,part=DEP[ident];assert name==lemma
                add(eid,deponent(kind,stem,infinitive,part),"deponents")
            if ident in ("draft-023","draft-027"):
                stem,pf,infinitive=("fac","feci","facere") if ident=="draft-023" else ("cap","cepi","capere")
                add(eid,mixed(stem,pf,infinitive,ident=="draft-027"),"mixed_third")
            if ident=="draft-031":
                add(eid,verb_rows("4","aud","audivi"),"audio")
                add(eid,regular("4","aud","audivi","audire",True),"audio")
                add(eid,passive("4","aud","audire"),"audio")
            vc=verb_class(lemma,pos,par)
            if vc and ident not in IRREGULAR and lemma in TRANSITIVE:
                kind,stem,pf=vc
                add(eid,passive(kind,stem,par.split(",")[-1].strip()),"passive_system")
                sup=par.split(",")[3].strip()
                if sup.endswith("um"):
                    add(eid,[(s,c.replace("ADJ;POS","V;PART;PERF_PASS"),"Participio perfetto passivo: "+a,t) for s,c,a,t in adjective(sup[:-2])],"participles")
            if ident=="l07-h-077":add(eid,noun_forms("tumultus","tumult","fourth_m"),"fourth")
        for ident,forms in {
           "draft-018":[inf("uelle","PRES"),*finite("uellem uelles uellet uellemus uelletis uellent","SUB","IMPF")],
           "draft-003":[inf("ferre","PRES"),*finite("ferrem ferres ferret ferremus ferretis ferrent","SUB","IMPF")],
           "draft-016":[inf("ire","PRES"),*finite("ibam ibas ibat ibamus ibatis ibant","IND","IMPF")],
           "draft-020":[inf("nolle","PRES")],"draft-021":[inf("malle","PRES")],
           "draft-015":[inf("dare","PRES"),("dari","V;INF;PRES;PASS","Infinito presente passivo","verb.pres")],
        }.items():add(ids[ident],forms,"irregular")
        for ident,stem in [("l07-e-047","ull"),("l07-e-046","null")]:
            add(ids[ident],adjective(stem,pronominal=True),"pronominal_adjectives")
        add(ids["l07-e-049"],[(s,c,"Pronome uterque: "+a,t) for s,c,a,t in [
           ("utriusque","PRO;GEN;SG","genitivo singolare","case.gen"),("utrique","PRO;DAT;SG","dativo singolare","case.dat"),
           ("utrumque","PRO;N;ACC;SG","accusativo neutro singolare","case.acc"),("utraque","PRO;F;NOM;SG","nominativo femminile singolare","case.nom")]],"pronominal_adjectives")
    after=tasks(db);newids=dict(db.execute("SELECT draft_id,entry_id FROM draft_identity"))
    assert all(after[k]==v for k,v in old.items())
    assert all(newids[k]==v for k,v in ids.items())
    return dict(counts)
def build(output,stage=2):
    if output.exists():raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        p=Path(tmp)/"demo.sqlite";build_b04(p)
        with closing(sqlite3.connect(p)) as db:
            db.execute("PRAGMA foreign_keys=ON")
            with db:
                a=apply(db,1);b=apply(db,2) if stage==2 else {}
                db.execute("UPDATE build_metadata SET value=? WHERE key='demo_version'",("biennio-b042" if stage==2 else "biennio-b041",))
            assert not db.execute("SELECT count(*) FROM source_document").fetchone()[0]
            assert db.execute("PRAGMA integrity_check").fetchone()[0]=="ok" and not db.execute("PRAGMA foreign_key_check").fetchall()
            r={"keys":db.execute("SELECT count(DISTINCT search_key) FROM entry").fetchone()[0],"identities":db.execute("SELECT count(*) FROM entry").fetchone()[0],
               "senses":len(tasks(db)),"forms":db.execute("SELECT count(*) FROM form").fetchone()[0],"B041":a,"B042":b,"verified_senses":0,"status":"DEMONSTRATION_ONLY"}
        assert not audit(p)["release_ready"]
        os.link(p,output)
    return r
def compare():
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp);groups,_=samples(folder);results={}
        for name,fn in [("B04",build_b04),("B041",lambda p:build(p,1)),("B042",build)]:
            p=folder/(name+".sqlite");r=fn(p)
            with closing(sqlite3.connect(p)) as db:d,f=index(db)
            extra=segmented_index(groups,d,f)
            merged=defaultdict(set,{k:set(v) for k,v in f.items()})
            for k,v in extra.items():merged[k].update(v)
            exact=measure(groups,d,f);candidate=measure(groups,d,merged)
            results[name]={"build":r,"exact":exact,"including_segmentation_candidates":candidate,"segmentation_additional_tokens":candidate["total"]["covered"]-exact["total"]["covered"]}
        return results
def main():
    p=argparse.ArgumentParser();p.add_argument("--db",type=Path);p.add_argument("--compare",action="store_true");a=p.parse_args()
    if a.compare:r=compare()
    elif a.db:r=build(a.db)
    else:p.error("choose --db or --compare")
    print(json.dumps(r,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
