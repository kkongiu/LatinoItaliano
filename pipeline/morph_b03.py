#!/usr/bin/env python3
"""B03: high-frequency original draft morphology, identity-specific and conservative."""
import re
from collections import Counter
from import_tei import key
from morph_c27_c28 import WORD,verb_class,IRREGULAR
from build_c21_c26 import CASES,noun_forms
CASES_ORDER=("NOM","GEN","DAT","ACC","ABL","VOC")
GENDERS=("M","F","N")
# Gender order M F N, each row nominative/genitive/dative/accusative/ablative.
PRONOUNS={
"draft-075":("qui",["qui cuius cui quem quo","quae cuius cui quam qua","quod cuius cui quod quo"],["qui quorum quibus quos quibus","quae quarum quibus quas quibus","quae quorum quibus quae quibus"]),
"draft-076":("qui",["qui cuius cui quem quo","quae cuius cui quam qua","quod cuius cui quod quo"],["qui quorum quibus quos quibus","quae quarum quibus quas quibus","quae quorum quibus quae quibus"]),
"draft-077":("quis",["quis cuius cui quem quo","quis cuius cui quem quo","quid cuius cui quid quo"],["qui quorum quibus quos quibus","quae quarum quibus quas quibus","quae quorum quibus quae quibus"]),
"draft-081":("is",["is eius ei eum eo","ea eius ei eam ea","id eius ei id eo"],["ii eorum iis eos iis","eae earum iis eas iis","ea eorum iis ea iis"]),
"draft-078":("hic",["hic huius huic hunc hoc","haec huius huic hanc hac","hoc huius huic hoc hoc"],["hi horum his hos his","hae harum his has his","haec horum his haec his"]),
"draft-080":("ille",["ille illius illi illum illo","illa illius illi illam illa","illud illius illi illud illo"],["illi illorum illis illos illis","illae illarum illis illas illis","illa illorum illis illa illis"]),
"draft-082":("ipse",["ipse ipsius ipsi ipsum ipso","ipsa ipsius ipsi ipsam ipsa","ipsum ipsius ipsi ipsum ipso"],["ipsi ipsorum ipsis ipsos ipsis","ipsae ipsarum ipsis ipsas ipsis","ipsa ipsorum ipsis ipsa ipsis"]),
"draft-069":("idem",["idem eiusdem eidem eundem eodem","eadem eiusdem eidem eandem eadem","idem eiusdem eidem idem eodem"],["iidem eorundem iisdem eosdem iisdem","eaedem earundem iisdem easdem iisdem","eadem eorundem iisdem eadem iisdem"]),
}
PERSONAL={
"draft-084":("ego","ego mei mihi me me","nos nostri nobis nos nobis"),
"draft-085":("tu","tu tui tibi te te","vos vestri vobis vos vobis"),
"draft-086":("se","- sui sibi se se","- sui sibi se se")}
# Explicitly assigned third-declension classes; avoid guessing i-stems from spelling.
THIRD={
"ratio":("ration","third_f"),"mos":("mor","third_m"),"miles":("milit","third_m"),
"consul":("consul","third_m"),"civitas":("ciuitat","third_f"),"pax":("pac","third_f"),
"iter":("itiner","third_n"),"nomen":("nomin","third_n"),"pater":("patr","third_m"),"mater":("matr","third_f"),
"legio":("legion","third_f"),"oratio":("oration","third_f"),"pietas":("pietat","third_f"),
"labor":("labor","third_m"),"lux":("luc","third_f"),"sol":("sol","third_m"),
"flumen":("flumin","third_n"),"mons":("mont","third_i_f"),"gens":("gent","third_i_f"),
"homo":("homin","third_m"),"mors":("mort","third_i_f"),"finis":("fin","third_i_f"),
"latus":("later","third_n"),"classis":("class","third_i_f"),"occasio":("occasion","third_f"),
"dolor":("dolor","third_m"),"timor":("timor","third_m"),"amor":("amor","third_m"),
"voluntas":("uoluntat","third_f"),"mens":("ment","third_i_f"),"vox":("uoc","third_f"),
"caput":("capit","third_n"),"pes":("ped","third_m"),"pectus":("pector","third_n"),
"vulnus":("uulner","third_n"),"salus":("salut","third_f"),"aetas":("aetat","third_f"),
"opus":("oper","third_n"),"munus":("muner","third_n"),"crimen":("crimin","third_n"),
"lex":("leg","third_f"),"potestas":("potestat","third_f"),"auctor":("auctor","third_m"),
"auctoritas":("auctoritat","third_f"),"dignitas":("dignitat","third_f"),"honor":("honor","third_m"),
"libertas":("libertat","third_f"),"ordo":("ordin","third_m"),"contio":("contion","third_f"),
"foedus":("foeder","third_n"),"condicio":("condicion","third_f"),"sermo":("sermon","third_m"),
"carmen":("carmin","third_n"),"ars":("art","third_i_f"),"regio":("region","third_f"),
"vallis":("uall","third_i_f"),"collis":("coll","third_i_f"),"litus":("litor","third_n"),
"pons":("pont","third_i_f"),"limen":("limin","third_n"),"lapis":("lapid","third_m"),
"arbor":("arbor","third_f"),"semen":("semin","third_n"),"animal":("animal","third_i_n")}
# No plurals for doubtful/defective entries; principal part validation below.
SINGULAR_ONLY={"ius","sanguis","cor","aes","salus","libertas","pietas"}
SUM={
("IND","IMPF"):"eram eras erat eramus eratis erant",
("IND","FUT"):"ero eris erit erimus eritis erunt",
("SUB","PRES"):"sim sis sit simus sitis sint",
("SUB","IMPF"):"essem esses esset essemus essetis essent",
("IND","PLUP"):"fueram fueras fuerat fueramus fueratis fuerant",
("SUB","PERF"):"fuerim fueris fuerit fuerimus fueritis fuerint",
("SUB","PLUP"):"fuissem fuisses fuisset fuissemus fuissetis fuissent",
("IND","FUTPERF"):"fuero fueris fuerit fuerimus fueritis fuerint"}
POSSUM={
("IND","IMPF"):"poteram poteras poterat poteramus poteratis poterant",
("IND","FUT"):"potero poteris poterit poterimus poteritis poterunt",
("SUB","PRES"):"possim possis possit possimus possitis possint",
("SUB","IMPF"):"possem posses posset possemus possetis possent"}
TENSE={"PRES":"presente","IMPF":"imperfetto","FUT":"futuro semplice","PERF":"perfetto","PLUP":"piuccheperfetto","FUTPERF":"futuro anteriore"}
# Only explicitly transitive verbs receive passive candidates here.
TRANSITIVE={"amo","moneo","lego","dico","porto","laudo","video","audio","mitto","duco","capio","facio","scribo","do","fero","peto","accipio","relinquo","vinco","supero","habeo","quaero"}
def finite(forms,mood,tense,voice="ACT"):
    for n,s in enumerate(forms.split()):
        if s=="-":continue
        person=n%3+1;number="SG" if n<3 else "PL"
        yield s,f"V;{mood};{tense};{voice};{person};{number}",f"{'Indicativo' if mood=='IND' else 'Congiuntivo'} {TENSE[tense]} {'attivo' if voice=='ACT' else 'passivo'}, {person}ª persona {'singolare' if number=='SG' else 'plurale'}","verb."+tense.lower()
def inf(surface,tense,voice="ACT"):
    return surface,f"V;INF;{tense};{voice}",f"Infinito {TENSE[tense]} {'attivo' if voice=='ACT' else 'passivo'}","verb."+tense.lower()
def pronoun(rows,number):
    for g,group in zip(GENDERS,rows):
        for c,s in zip(CASES_ORDER,group.split()):
            yield s,f"PRO;{g};{c};{number}",f"{CASES[c]} {'singolare' if number=='SG' else 'plurale'}, { {'M':'maschile','F':'femminile','N':'neutro'}[g] }","case."+c.lower()
def adjective(stem,nomm=None,vocm=None,pronominal=False,neut=None):
    for g in GENDERS:
        sg={"M":"us i o um o e","F":"a ae ae am a a","N":"um i o um o um"}[g].split()
        pl={"M":"i orum is os is i","F":"ae arum is as is ae","N":"a orum is a is a"}[g].split()
        for number,ends in (("SG",sg),("PL",pl)):
            for c,e in zip(CASES_ORDER,ends):
                s=stem+e
                if number=="SG":
                    if g=="M" and c=="NOM" and nomm:s=nomm
                    if g=="M" and c=="VOC" and vocm:s=vocm
                    if g=="N" and c in ("NOM","ACC","VOC") and neut:s=neut
                    if pronominal and c in ("GEN","DAT"):s=stem+("ius" if c=="GEN" else "i")
                yield s,f"ADJ;POS;{g};{c};{number}",f"{CASES[c]} {'singolare' if number=='SG' else 'plurale'}, { {'M':'maschile','F':'femminile','N':'neutro'}[g] }","case."+c.lower()
def regular(kind,stem,pf,infinitive,passive):
    ends={
      "1":("abam abas abat abamus abatis abant","abo abis abit abimus abitis abunt","em es et emus etis ent"),
      "2":("ebam ebas ebat ebamus ebatis ebant","ebo ebis ebit ebimus ebitis ebunt","eam eas eat eamus eatis eant"),
      "3":("ebam ebas ebat ebamus ebatis ebant","am es et emus etis ent","am as at amus atis ant"),
      "4":("iebam iebas iebat iebamus iebatis iebant","iam ies iet iemus ietis ient","iam ias iat iamus iatis iant")
    }[kind]
    for mood,t,e in (("IND","IMPF",ends[0]),("IND","FUT",ends[1]),("SUB","PRES",ends[2])):
        yield from finite(" ".join(stem+x for x in e.split()),mood,t)
    yield from finite(" ".join(infinitive+x for x in "m s t mus tis nt".split()),"SUB","IMPF")
    yield inf(infinitive,"PRES")
    if pf.endswith("i"):
        p=pf[:-1]
        yield inf(p+"isse","PERF")
        for mood,t,e in (("IND","PLUP","eram eras erat eramus eratis erant"),("IND","FUTPERF","ero eris erit erimus eritis erint"),("SUB","PERF","erim eris erit erimus eritis erint"),("SUB","PLUP","issem isses isset issemus issetis issent")):
            yield from finite(" ".join(p+x for x in e.split()),mood,t)
    if passive:
        ends={"1":"or aris atur amur amini antur","2":"eor eris etur emur emini entur","3":"or eris itur imur imini untur","4":"ior iris itur imur imini iuntur"}[kind]
        yield from finite(" ".join(stem+x for x in ends.split()),"IND","PRES","PASS")
        yield inf(stem+"i" if kind=="3" else infinitive[:-1]+"i","PRES","PASS")
def expand(db):
    existing={(i,key(s),c) for i,s,c in db.execute("SELECT entry_id,surface,analysis_code FROM form")}
    counts=Counter();touched=set()
    topics={r[0] for r in db.execute("SELECT id FROM grammar_topic")}
    for t,label in TENSE.items():
        name="verb."+t.lower()
        if name not in topics:db.execute("INSERT INTO grammar_topic VALUES(?,?,?,'draft')",(name,label.capitalize(),"Controlla tempo, modo, persona e diatesi; la funzione dipende dal contesto."))
    for ident,eid,lemma,pos,par in db.execute("SELECT d.draft_id,e.id,e.lemma,e.pos,e.paradigm FROM draft_identity d JOIN entry e ON e.id=d.entry_id ORDER BY d.draft_id").fetchall():
        batches=[]
        if ident in PRONOUNS:
            name,sg,pl=PRONOUNS[ident];assert lemma==name
            batches.append(("pronouns",[*pronoun(sg,"SG"),*pronoun(pl,"PL")]))
            if ident=="draft-081":
                batches.append(("pronouns_variants",[("ei","PRO;M;NOM;PL","Nominativo plurale, maschile (variante)","case.nom"),("eis","PRO;M;DAT;PL","Dativo plurale, maschile (variante)","case.dat"),("eis","PRO;M;ABL;PL","Ablativo plurale, maschile (variante)","case.abl"),("eis","PRO;F;DAT;PL","Dativo plurale, femminile (variante)","case.dat"),("eis","PRO;F;ABL;PL","Ablativo plurale, femminile (variante)","case.abl"),("eis","PRO;N;DAT;PL","Dativo plurale, neutro (variante)","case.dat"),("eis","PRO;N;ABL;PL","Ablativo plurale, neutro (variante)","case.abl")]))
        if ident in PERSONAL:
            name,sg,pl=PERSONAL[ident];assert lemma==name
            batches.append(("personal",[(s,f"PRO;PERSONAL;{c};{number}",CASES[c]+(" singolare" if number=="SG" else " plurale"),"case."+c.lower()) for number,forms in (("SG",sg),("PL",pl)) for c,s in zip(CASES_ORDER,forms.split()) if s!="-"]))
        if lemma in THIRD and pos.startswith("sostantivo") and "," in par:
            stem,kind=THIRD[lemma]
            gen=par.split(",")[1].strip().split()[0]
            if key(gen)==key(stem+"is"):
                batches.append(("third",[(s,c,a,t) for s,c,a,t in noun_forms(lemma,stem,kind) if lemma not in SINGULAR_ONLY or c.endswith("SG")]))
        if ident in ("draft-013","draft-014"):
            tbl=SUM if ident=="draft-013" else POSSUM
            batches.append(("sum_possum",[x for (m,t),s in tbl.items() for x in finite(s,m,t)]+[inf("esse" if ident=="draft-013" else "posse","PRES"),inf("fuisse" if ident=="draft-013" else "potuisse","PERF")]))
            if ident=="draft-013":batches.append(("sum_participle",[(s,c.replace("ADJ;POS","V;PART;FUT;ACT"),"Participio futuro di sum: "+a,t) for s,c,a,t in adjective("futur")]))
        vc=verb_class(lemma,pos,par)
        # Exclude explicitly irregular verbs from mechanically generated conjugations.
        if vc and ident not in IRREGULAR:
            batches.append(("regular_verbs",regular(*vc,par.split(",")[-1].strip(),lemma in TRANSITIVE)))
        # Restrict first/second-declension adjectives to exact three-part patterns.
        parts=[p.strip() for p in par.split(",")]
        if pos.startswith("aggettivo") and len(parts)==3 and all(WORD.fullmatch(x) for x in parts) and parts[0]==lemma:
            if lemma.endswith("us") and parts[1]==lemma[:-2]+"a" and parts[2]==lemma[:-2]+"um":
                batches.append(("adjectives",adjective(lemma[:-2],pronominal=lemma in {"totus","solus"},vocm="mi" if lemma=="meus" else None)))
            elif lemma.endswith("er") and parts[1].endswith("a") and parts[2]==parts[1][:-1]+"um":
                batches.append(("adjectives",adjective(parts[1][:-1],nomm=lemma,vocm=lemma,pronominal=lemma in {"alter","neuter"})))
        if ident=="draft-064":
            for g in GENDERS:
                sg="omne omnis omni omne omni omne" if g=="N" else "omnis omnis omni omnem omni omnis"
                pl="omnia omnium omnibus omnia omnibus omnia" if g=="N" else "omnes omnium omnibus omnes omnibus omnes"
                batches.append(("omnis",[(s,f"ADJ;POS;{g};{c};{n}",CASES[c]+(" singolare" if n=="SG" else " plurale")+" ("+g+")","case."+c.lower()) for n,ss in (("SG",sg),("PL",pl)) for c,s in zip(CASES_ORDER,ss.split())]))
        for cat,items in batches:
            for surface,code,analysis,topic in items:
                k=(eid,key(surface),code)
                if not WORD.fullmatch(surface) or k in existing:continue
                fid=db.execute("INSERT INTO form(entry_id,surface,search_key,analysis_code,analysis_it) VALUES(?,?,?,?,?)",(eid,surface,key(surface),code,analysis)).lastrowid
                db.execute("INSERT INTO form_review VALUES(?,'draft')",(fid,))
                db.execute("INSERT INTO form_topic VALUES(?,?)",(fid,topic))
                existing.add(k);counts[cat]+=1;touched.add(eid)
    return {"new_analyses":sum(counts.values()),"by_family":dict(counts),"identities_with_additions":len(touched)}
