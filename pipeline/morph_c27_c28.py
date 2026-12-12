#!/usr/bin/env python3
"""C27/C28: conservative draft inflection from declared paradigms; never promote evidence."""
import re
from collections import Counter
from import_tei import key
from build_c21_c26 import CASES
WORD=re.compile(r"^[A-Za-z]+$")
# Exclude exceptional, defective and plural-only nouns rather than generating misleading slots.
EXCLUDE={"deus","dea","filius","domus","humus","ius","fides","uulgus","virus","pelagus","pontus","locus","iocus","balneum","caelum","arma","castra","liberi","superi","inferi","manus","uulgus","uulgus","pecus"}
def noun_class(lemma,pos,paradigm):
    if not pos.startswith("sostantivo") or any(x in pos for x in ("plurale","invariabile","indeclinabile"," e " ," o ")) or key(lemma) in EXCLUDE:return None
    parts=paradigm.split(",")
    if len(parts)!=2 or parts[0].strip()!=lemma:return None
    gen=re.sub(r"\s*\([mfn]\.\)$","",parts[1].strip())
    if not WORD.fullmatch(lemma) or not WORD.fullmatch(gen):return None
    if lemma.endswith("a") and gen==lemma+"e" and ("femminile" in pos or "maschile" in pos):return ("first",lemma[:-1])
    if lemma.endswith("um") and gen==lemma[:-2]+"i" and "neutro" in pos:return ("second_n",lemma[:-2])
    if lemma.endswith("us") and gen==lemma[:-2]+"i" and ("maschile" in pos or "femminile" in pos):return ("second_us",lemma[:-2])
    if (lemma.endswith("er") or lemma=="vir") and gen.endswith("i") and "maschile" in pos:return ("second_er",gen[:-1])
    # Fifth declension: only the two ordinary school paradigms here.
    if lemma in ("res","spes") and gen.endswith("ei") and "femminile" in pos:return ("fifth",gen[:-2])
    return None
def noun_rows(lemma,kind,stem):
    sg,pl={
      "first":("a ae ae am a a","ae arum is as is ae"),
      "second_n":("um i o um o um","a orum is a is a"),
      "second_us":("us i o um o e","i orum is os is i"),
      "second_er":(None,"i orum is os is i"),
      "fifth":("es ei ei em e es","es erum ebus es ebus es")
    }[kind]
    cases=("NOM","GEN","DAT","ACC","ABL","VOC")
    for number,end in (("SG",sg),("PL",pl)):
        surfaces=[stem+x for x in end.split()] if end else [lemma,stem+"i",stem+"o",stem+"um",stem+"o",lemma]
        for c,s in zip(cases,surfaces):
            yield s,f"N;{c};{number}",CASES[c]+(" singolare" if number=="SG" else " plurale"),"case."+c.lower()
def verb_class(lemma,pos,paradigm):
    if pos!="verbo":return None
    p=[x.strip() for x in paradigm.split(",")]
    if len(p)!=5 or p[0]!=lemma or not all(WORD.fullmatch(x) for x in p):return None
    a,b,pf,sup,inf=p
    if a.endswith("o") and b==a[:-1]+"as" and inf==a[:-1]+"are":return ("1",a[:-1],pf)
    if a.endswith("eo") and b==a[:-1]+"s" and inf==a[:-1]+"re":return ("2",a[:-2],pf)
    if a.endswith("io") and b==a[:-1]+"s" and inf==a[:-2]+"ire":return ("4",a[:-2],pf)
    # Third conjugation only transparent present stems. Avoid -io and special forms.
    if a.endswith("o") and not a.endswith(("io","eo")) and b==a[:-1]+"is" and inf==a[:-1]+"ere":return ("3",a[:-1],pf)
    return None
def finite_rows(forms,tense):
    for i,s in enumerate(forms):
        person=i%3+1;number="SG" if i<3 else "PL"
        yield s,f"V;IND;{tense};ACT;{person};{number}",f"Indicativo {'presente' if tense=='PRES' else 'perfetto'} attivo, {person}ª persona {'singolare' if number=='SG' else 'plurale'}","verb.pres" if tense=="PRES" else "verb.perf"
def verb_rows(kind,stem,pf):
    endings={"1":"o as at amus atis ant","2":"eo es et emus etis ent","3":"o is it imus itis unt","4":"io is it imus itis iunt"}[kind]
    yield from finite_rows([stem+x for x in endings.split()],"PRES")
    if pf.endswith("i"):
        yield from finite_rows([pf[:-1]+x for x in "i isti it imus istis erunt".split()],"PERF")
# Explicit irregular present paradigms: do not infer forms from similar endings.
IRREGULAR={
"draft-003":("fero","fero fers fert ferimus fertis ferunt","tuli tulisti tulit tulimus tulistis tulerunt"),
"draft-013":("sum","sum es est sumus estis sunt","fui fuisti fuit fuimus fuistis fuerunt"),
"draft-014":("possum","possum potes potest possumus potestis possunt","potui potuisti potuit potuimus potuistis potuerunt"),
"draft-015":("do","do das dat damus datis dant","dedi dedisti dedit dedimus dedistis dederunt"),
"draft-016":("eo","eo is it imus itis eunt","ii isti iit iimus istis ierunt"),
"draft-018":("volo","volo vis vult volumus vultis volunt","volui voluisti voluit voluimus voluistis voluerunt"),
"draft-020":("nolo","nolo - non_vult nolumus non_vultis nolunt","nolui noluisti noluit noluimus noluistis noluerunt"),
"draft-021":("malo","malo mavis mavult malumus mavultis malunt","malui maluisti maluit maluimus maluistis maluerunt"),
"draft-022":("fio","fio fis fit fimus fitis fiunt",""),
"draft-023":("facio","facio facis facit facimus facitis faciunt","feci fecisti fecit fecimus fecistis fecerunt"),
"draft-027":("capio","capio capis capit capimus capitis capiunt","cepi cepisti cepit cepimus cepistis ceperunt"),
"l07-a-032":("redeo","redeo redis redit redimus reditis redeunt",""),
"l07-d-025":("prosum","prosum prodes prodest prosumus prodestis prosunt","profui profuisti profuit profuimus profuistis profuerunt"),
"l07-d-026":("absum","absum abes abest absumus abestis absunt","afui afuisti afuit afuimus afuistis afuerunt"),
"l07-d-027":("adsum","adsum ades adest adsumus adestis adsunt","adfui adfuisti adfuit adfuimus adfuistis adfuerunt")}
def expand(db):
    existing={(i,s,c) for i,s,c in db.execute("SELECT entry_id,surface,analysis_code FROM form")}
    counts=Counter();classes=Counter();touched=set()
    rows=db.execute("SELECT d.draft_id,e.id,e.lemma,e.pos,e.paradigm FROM draft_identity d JOIN entry e ON e.id=d.entry_id ORDER BY d.draft_id").fetchall()
    for ident,eid,lemma,pos,paradigm in rows:
        noun=noun_class(lemma,pos,paradigm);verb=verb_class(lemma,pos,paradigm)
        if ident in IRREGULAR:
            name,pres,perf=IRREGULAR[ident]
            if name!=lemma:raise ValueError("stale irregular identity")
            # Multiword and compound forms omitted. Fio has passive meaning, so omit
            # active label for this identity rather than claiming an active paradigm.
            if ident=="draft-022":continue
            fs=[*finite_rows(pres.split(),"PRES"),*finite_rows(perf.split(),"PERF")]
            cls="irregular_explicit"
        elif noun:fs=noun_rows(lemma,*noun);cls=noun[0]
        elif verb:fs=verb_rows(*verb);cls="verb_"+verb[0]
        else:continue
        for surface,code,analysis,topic in fs:
            if not WORD.fullmatch(surface) or (eid,surface,code) in existing:continue
            fid=db.execute("INSERT INTO form(entry_id,surface,search_key,analysis_code,analysis_it) VALUES(?,?,?,?,?)",(eid,surface,key(surface),code,analysis)).lastrowid
            db.execute("INSERT INTO form_review VALUES(?,'draft')",(fid,))
            db.execute("INSERT INTO form_topic VALUES(?,?)",(fid,topic))
            existing.add((eid,surface,code));counts["new_analyses"]+=1;classes[cls]+=1;touched.add(eid)
    return {"new_analyses":counts["new_analyses"],"identities_with_additions":len(touched),"by_class":dict(classes)}
