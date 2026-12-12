#!/usr/bin/env python3
"""Compact, deterministic authoring format for original lexical drafts."""
import argparse,csv,io,json,re,sqlite3
from pathlib import Path
from import_tei import key

HEAD=("lemma","kind","stem","pf","sup","pos","paradigm","glosses")
WORD=re.compile(r"^[A-Za-z]+$")
NOUNS={
 "first_f":("femminile","a","ae"),
 "first_m":("maschile","a","ae"),
 "second_us":("maschile","us","i"),
 "second_n":("neutro","um","i"),
 "second_er":("maschile",None,"i"),
 "third_m":("maschile",None,"is"),
 "third_f":("femminile",None,"is"),
 "third_n":("neutro",None,"is"),
 "third_i_f":("femminile",None,"is"),
 "third_i_n":("neutro",None,"is"),
 "fourth_m":("maschile","us","us"),
 "fourth_f":("femminile","us","us"),
 "plural_f":("femminile plurale","ae","arum"),
}
VERBS={
 "v1":("o","as","are"),
 "v2":("eo","es","ere"),
 "v3":("o","is","ere"),
 "v4":("io","is","ire"),
 "mix":("io","is","ere"),
}
KINDS=set(NOUNS)|set(VERBS)|{"adj","adj_er","adj3","adj3one","dep1","dep3","name","special","adv","inv","v1_regular"}
def require(ok,msg):
    if not ok:raise ValueError(msg)
def defaults(lemma,kind,stem,pf,sup,pos,paradigm):
    require(kind in KINDS,"unknown class "+kind)
    if kind=="v1_regular":
        require(not pf and not sup,"explicit regular class cannot also declare principal parts")
        require(lemma.endswith("o"),"first-conjugation nominative")
        stem=stem or lemma[:-1]
        pf=stem+"avi";sup=stem+"atum";kind="v1"
    if kind in NOUNS:
        gender,end,gen=NOUNS[kind]
        if end:
            require(lemma.endswith(end),"incompatible nominal ending")
            stem=stem or lemma[:-len(end)]
            require(lemma==stem+end,"incompatible nominal stem")
        require(WORD.fullmatch(stem),"explicit nominal stem required")
        dpos="sostantivo "+gender
        dpar=lemma+", "+stem+gen
    elif kind in {"adj","adj_er","adj3","adj3one"}:
        dpos="aggettivo"
        end={"adj":"us","adj3":"is"}.get(kind)
        if end:
            require(lemma.endswith(end),"incompatible adjectival ending")
            stem=stem or lemma[:-len(end)]
            require(lemma==stem+end,"incompatible adjectival stem")
        require(WORD.fullmatch(stem),"explicit adjectival stem required")
        dpar=lemma+", "+stem+("e" if kind=="adj3" else "is" if kind=="adj3one" else "a, "+stem+"um")
    elif kind in VERBS:
        first,second,inf=VERBS[kind]
        require(lemma.endswith(first),"incompatible verbal ending")
        stem=stem or lemma[:-len(first)]
        require(WORD.fullmatch(stem) and lemma==stem+first,"incompatible verbal stem")
        require(WORD.fullmatch(pf) and pf.endswith("i"),"explicit perfect required")
        require(WORD.fullmatch(sup) and sup.endswith("um"),"explicit supine required; use special for incomplete paradigms")
        dpos="verbo";dpar=", ".join((lemma,stem+second,pf,sup,stem+inf))
    elif kind in {"dep1","dep3"}:
        require(lemma.endswith("or"),"incompatible deponent ending")
        stem=stem or lemma[:-2]
        require(WORD.fullmatch(stem) and lemma==stem+"or" and WORD.fullmatch(pf),"explicit participial stem required")
        dpos="verbo deponente"
        dpar=", ".join((lemma,stem+("aris" if kind=="dep1" else "eris"),pf+"us sum",stem+("ari" if kind=="dep1" else "i")))
    elif kind=="adv":
        dpos="avverbio";dpar=lemma
    elif kind=="inv":
        dpos="invariabile";dpar=lemma
    elif kind=="name":
        require(len(stem.split())==4 and all(WORD.fullmatch(x) for x in stem.split()),"explicit genitive/dative/accusative/ablative required")
        dpos="nome proprio";dpar=lemma+", "+stem.split()[0]
    else:
        require(pos and paradigm,"special entries require explicit category and paradigm")
        dpos=pos;dpar=paradigm
    return kind,stem,pf,sup,pos or dpos,paradigm or dpar
def decode(text,prefix,occupied=(),used_ids=()):
    require(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)+",prefix),"invalid lot prefix")
    reader=csv.reader(io.StringIO(text),delimiter="\t")
    require(tuple(next(reader,()))==HEAD,"invalid header")
    keys=set(occupied);ids=set(used_ids);rows=[]
    for line,cols in enumerate(reader,2):
        if not cols or (len(cols)==1 and not cols[0].strip()):continue
        try:
            require(len(cols)==len(HEAD),"expected eight tab-separated columns")
            lemma,kind,stem,pf,sup,pos,paradigm,glosses=(x.strip() for x in cols)
            require(WORD.fullmatch(lemma),"invalid lemma")
            k=key(lemma)
            require(k not in keys,"normalized duplicate: "+lemma)
            require(bool(glosses),"missing Italian gloss")
            gg=json.loads(glosses) if glosses.startswith("[") else [g.strip() for g in glosses.split(";")]
            require(isinstance(gg,list) and bool(gg) and all(isinstance(g,str) and g.strip() and g.strip()!="-" for g in gg),"invalid gloss list")
            require(len(set(gg))==len(gg),"duplicate gloss")
            kind,stem,pf,sup,pos,paradigm=defaults(lemma,kind,stem,pf,sup,pos,paradigm)
            ident=prefix+"-"+str(len(rows)+1).zfill(4)
            require(ident not in ids,"identity already occupied")
            row={"id":ident,"lemma":lemma,"pos":pos,"paradigm":paradigm,"glosses":gg,"kind":kind,"stem":stem,"status":"pending_independent_review","origin":"original_editorial_draft"}
            if pf:row["pf"]=pf
            if sup:row["sup"]=sup
            rows.append(row);keys.add(k);ids.add(ident)
        except (ValueError,TypeError) as e:
            raise ValueError(f"line {line}: {e}") from e
    require(bool(rows),"empty lot")
    return rows
def encode(rows):
    out=io.StringIO();w=csv.writer(out,delimiter="\t",lineterminator="\n")
    w.writerow(HEAD)
    for p in rows:
        kind=p["kind"];lemma=p["lemma"];stem=p["stem"];pf=p.get("pf","");sup=p.get("sup","")
        if kind=="special":
            po=p["pos"];pa=p["paradigm"]
        else:
            _,_,_,_,dpos,dpar=defaults(lemma,kind,stem,pf,sup,"","")
            po="" if dpos==p["pos"] else p["pos"]
            pa="" if dpar==p["paradigm"] else p["paradigm"]
        gg=json.dumps(p["glosses"],ensure_ascii=False,separators=(",",":")) if any(";" in g for g in p["glosses"]) else ";".join(p["glosses"])
        w.writerow((lemma,kind,stem,pf,sup,po,pa,gg))
    return out.getvalue()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--prefix",required=True)
    p.add_argument("--inventory-db",type=Path,help="Use current validated dictionary to reject all existing keys")
    p.add_argument("--encode",action="store_true",help="Round-trip an existing canonical JSON lot into compact TSV")
    a=p.parse_args()
    require(not a.out.exists(),"output already exists")
    if a.encode:
        source=json.loads(a.input.read_text())
        result=encode(source)
        require(decode(result,a.prefix)==source,"round-trip differs; no output written")
        a.out.parent.mkdir(parents=True,exist_ok=True)
        a.out.write_text(result)
        print(json.dumps({"rows":len(source),"canonical_bytes":a.input.stat().st_size,"compact_bytes":a.out.stat().st_size,"roundtrip_equal":True},ensure_ascii=False))
        return
    require(a.inventory_db is not None,"inventory database required for new lots")
    with sqlite3.connect(a.inventory_db.resolve().as_uri()+"?mode=ro",uri=True) as db:
        keys={x[0] for x in db.execute("SELECT search_key FROM entry")}
        ids={x[0] for x in db.execute("SELECT draft_id FROM draft_identity")}
        require(db.execute("SELECT value FROM build_metadata WHERE key='release_status'").fetchone()==("DEMONSTRATION_ONLY",),"unexpected inventory")
    rows=decode(a.input.read_text(),a.prefix,keys,ids)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(rows,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps({"rows":len(rows),"senses":sum(len(r["glosses"]) for r in rows),"status":"pending_independent_review"},ensure_ascii=False))
if __name__=="__main__":main()
