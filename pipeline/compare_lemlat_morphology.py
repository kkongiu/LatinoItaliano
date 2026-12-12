#!/usr/bin/env python3
"""Evaluate isolated LEMLAT analysis rows, not a full morphological generator.
Only aggregate results exported; no training and no source payload distribution.
"""
import argparse,json,sqlite3,tempfile
from collections import Counter,defaultdict
from pathlib import Path
from stage_lexical_sources import lemlat,key
from audit_tei_ocr import metadata,fetch,SOURCES
from audit_generated_forms import URL,norm
from audit_kaikki import acquire
from benchmark_lookup import form_index
from benchmark_extended import load_subset
from extract_calonghi import headwords

def codebook(db):
    book=defaultdict(set)
    for pos,field,value,code in db.execute("SELECT field_pos,field_descr,value_descr,value FROM raw_cod_morf_it"):
        book[(int(pos),str(code).casefold())].add((field,value))
    return book

def decode(raw,book):
    if not raw:return None
    # Position semantics from upstream documentation: positions 1..3 lexical,
    # 4..10 inflectional. Refuse other lengths rather than guessing.
    offsets={3:1,7:4,10:1}
    if len(raw) not in offsets:return None
    out=[]
    for pos,ch in enumerate(raw,offsets[len(raw)]):
        if ch=="-":continue
        vals=book.get((pos,ch.casefold()),set())
        if len(vals)!=1:return None
        field,value=next(iter(vals))
        out.append((pos,field,value))
    return out

def load_lemlat(db):
    c=Counter();book=codebook(db);links=defaultdict(set)
    ids=defaultdict(set)
    for n,l,cod,gen in db.execute("SELECT n_id,lemma,codlem,gen FROM raw_lemmario"):
        if n and l:ids[n].add((key(l),cod,gen))
    c["codebook_slots"]=len(book)
    c["ambiguous_codebook_slots"]=sum(len(v)!=1 for v in book.values())
    lengths=Counter();decoded_lengths=Counter()
    for f,analyzed,l,raw,cod,gen,n in db.execute("SELECT wf_input,wf_analyzed,lemma,codmorf,codlem,gen,n_id FROM raw_analysis"):
        c["rows"]+=1
        lengths[str(len(raw or ""))]+=1
        feats=decode(raw,book)
        if feats is not None:
            c["codebook_decoded_rows"]+=1;decoded_lengths[str(len(raw))]+=1
            if len(raw) in (7,10):c["inflectional_width_decoded_rows"]+=1
        if n and n in ids:
            c["rows_with_id_match"]+=1
            if len(ids[n])>1:c["rows_with_id_ambiguity"]+=1
            if (key(l or ""),cod,gen) in ids[n]:c["rows_with_full_identity_match"]+=1
        if f and l:
            links[norm(f)].add(norm(l))
            c["rows_with_form_and_lemma"]+=1
    c["surface_keys"]=len(links)
    c["ambiguous_lemma_surface_keys"]=sum(len(v)>1 for v in links.values())
    return links,dict(c),dict(lengths),dict(decoded_lengths)

def read_gold(path):
    out=[]
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):continue
        r=line.split("\t")
        if len(r)!=10:raise ValueError("invalid CoNLL-U")
        if r[0].isdigit() and r[2]!="_" and r[3] not in {"_","PUNCT","SYM"}:
            out.append((norm(r[1]),norm(r[2]),r[3]))
    return out

def evaluate(gold,indices,heads):
    c=Counter();by_pos=defaultdict(Counter)
    for f,l,pos in gold:
        c["tokens"]+=1;by_pos[pos]["tokens"]+=1
        sets={k:v.get(f,set()) for k,v in indices.items()}
        sets["direct"]={f} if f in heads else set()
        sets["baseline"]=sets["direct"]|sets["kaikki"]|sets["generated"]
        sets["combined"]=sets["baseline"]|sets["lemlat"]
        for k,choices in sets.items():
            if choices:c[k+"_covered"]+=1
            if l in choices:c[k+"_gold_recalled"]+=1;by_pos[pos][k+"_gold_recalled"]+=1
            if len(choices)>1:c[k+"_ambiguous"]+=1
            c[k+"_candidate_count"]+=len(choices)
        if l in sets["combined"] and l not in sets["baseline"]:c["new_gold_recalled"]+=1
        if sets["lemlat"] and l not in sets["lemlat"]:c["lemlat_nonmatching_tokens"]+=1
    return {"counts":dict(c),"by_pos":{k:dict(v) for k,v in sorted(by_pos.items())}}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--report",type=Path,required=True);args=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        folder=Path(d);ls=folder/"ls.xml";ka=folder/"kaikki.jsonl";gen=folder/"generated.gz"
        fetch(SOURCES["ls1"],ls);acquire(ka);fetch(URL,gen)
        assert metadata(ls)["sha256"]=="421782f2b444f2705077745e7b0455314bb0ebaee3d66acf0110f88e4b5a121c"
        assert metadata(gen)["sha256"]=="98d9bfde5b19e4aa0e0d5fa76a305a94f637577184123f3d291c0c86f04f0bbc"
        lemlat(folder,set())
        with sqlite3.connect(folder/"lemlat.sqlite") as db:
            ll,counts,lengths,decoded=load_lemlat(db)
        gold={};sources={}
        for tb,short in [("CIRCSE","circse"),("PROIEL","proiel"),("Perseus","perseus")]:
            url=f"https://raw.githubusercontent.com/UniversalDependencies/UD_Latin-{tb}/r2.17/la_{short}-ud-test.conllu"
            path=folder/(short+".conllu");fetch(url,path)
            gold[tb]=read_gold(path);sources[tb]={"url":url,**metadata(path)}
        wanted={f for ws in gold.values() for f,_,_ in ws}
        heads={norm(h) for h in headwords(ls)}
        genindex=load_subset(gen,wanted,heads)
        kaindex=defaultdict(set)
        for f,ks in form_index(ka).items():
            f=norm(f)
            if f in wanted:kaindex[f].update(norm(k) for k in ks)
        report={"lemlat":{"counts":counts,"code_lengths":lengths,"decoded_lengths":decoded},
            "source_snapshots":{"ls":metadata(ls),"kaikki":metadata(ka),"generated":metadata(gen),"ud":sources},
            "evaluation":{tb:evaluate(rows,{"kaikki":kaindex,"generated":genindex,"lemlat":ll},heads) for tb,rows in gold.items()},
            "limitations":["Exact normalized lemma matching, not full morphological or contextual accuracy.",
             "UD test sets are previously inspected development benchmarks; no claim of independence from dictionary or form sources.",
             "Source codebook matches are structural, not proof of correct grammatical tags. Unknown codes remain undecoded.",
             "LEMLAT analysis table is a partial set, not the full lemmatizer. Data sources separate; aggregate comparison only. No weights or mixed database exported."]}
    args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({**report,"evaluation":{k:v["counts"] for k,v in report["evaluation"].items()}},ensure_ascii=False))
if __name__=="__main__":main()
