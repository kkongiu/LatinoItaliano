#!/usr/bin/env python3
"""Compare the pinned Whitaker Python port on the same frequent UD forms.
No package install, no external data exports, no model training."""
import argparse,json,re,subprocess,sys,tempfile,time
from collections import Counter,defaultdict
from pathlib import Path
from audit_tei_ocr import fetch,metadata,SOURCES
from audit_generated_forms import URL,norm
from audit_kaikki import acquire
from benchmark_lookup import form_index
from benchmark_extended import load_subset
from extract_calonghi import headwords
from compare_lemlat_morphology import read_gold,evaluate

REV="7e92275f28998c68926a90c928e48ef69016ca39"
REPO="https://github.com/blagae/whitakers_words.git"

def head_candidate(lexeme,find_ending):
    """Conservative reconstruction; never equate an arbitrary stem with a lemma."""
    pos=lexeme.wordType.name
    roots=lexeme.roots
    if not roots or not roots[0] or roots[0]=="-":return None
    root=roots[0]
    if pos in {"CONJ","PREP","INTERJ"}:return norm(root)
    if pos=="N":
        if not lexeme.form:return None
        form=["NOM","S",lexeme.form[0]]
    elif pos=="ADJ":form=["NOM","S","M","POS"]
    elif pos=="V":
        voice="PASSIVE" if "DEP" in lexeme.form else "ACTIVE"
        form=["PRES",voice,"IND","1","S"]
    else:return None
    try:ending=find_ending(lexeme.wordType,lexeme.category,form)
    except Exception:return None # upstream finder raises generic Exception on missing paradigm
    if not isinstance(ending,str):return None
    candidate=norm(root+ending)
    return candidate if re.fullmatch("[a-z]+",candidate) else None

def install(folder):
    src=folder/"whitaker"
    subprocess.run(["git","init","-q",str(src)],check=True)
    subprocess.run(["git","-C",str(src),"fetch","--depth=1",REPO,REV],check=True)
    subprocess.run(["git","-C",str(src),"checkout","--detach","FETCH_HEAD"],check=True)
    if subprocess.check_output(["git","-C",str(src),"rev-parse","HEAD"],text=True).strip()!=REV:
        raise ValueError("unexpected upstream revision")
    sys.path.insert(0,str(src))
    from whitakers_words.datagenerator import generate_all_dicts
    db=src/"whitakers_words/generated/words.db"
    t=time.perf_counter();generate_all_dicts(str(db))
    from whitakers_words.parser import Parser
    from whitakers_words.finder import find_infl
    return Parser(),find_infl,{"revision":REV,"generation_seconds":round(time.perf_counter()-t,3),"generated_db_bytes":db.stat().st_size,"data_files":{p.name:metadata(p) for p in (src/"whitakers_words/data").iterdir() if p.name in {"DICTLINE.GEN","INFLECTS.LAT","UNIQUES.LAT","ADDONS.LAT"}}}

def analyze(parser,find_ending,wanted):
    links=defaultdict(set);c=Counter();pos_counts=Counter();errors=Counter();feature_names=Counter()
    start=time.perf_counter()
    for word in sorted(wanted):
        try:result=parser.parse(word)
        except (KeyError,IndexError,ValueError,TypeError) as e:
            errors[type(e).__name__]+=1;continue
        analyses=result.get_analyses()
        if analyses:c["recognized_types"]+=1
        for a in analyses:
            c["analysis_nodes"]+=1
            lex=a.lexeme;pos_counts[lex.wordType.name]+=1
            if a.enclitic:c["enclitic_analyses"]+=1
            for infl in a.inflections:
                c["inflection_nodes"]+=1
                feature_names.update(infl.features.keys())
            head=head_candidate(lex,find_ending)
            if head:
                links[word].add(head);c["analysis_with_reconstructed_head"]+=1
            else:c["analysis_without_reconstructed_head"]+=1
    return links,{"seconds":round(time.perf_counter()-start,3),"requested_types":len(wanted),
       "types_with_reconstructed_head":len(links),"counts":dict(c),"analysis_pos":dict(pos_counts),
       "feature_names":dict(feature_names),"parse_errors":dict(errors),"parse_error_types":sum(errors.values())}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--max-types",type=int,default=3000);args=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        folder=Path(d);parser,finder,source=install(folder)
        gold={};sources={}
        for tb,short in [("CIRCSE","circse"),("PROIEL","proiel"),("Perseus","perseus")]:
            url=f"https://raw.githubusercontent.com/UniversalDependencies/UD_Latin-{tb}/r2.17/la_{short}-ud-test.conllu"
            path=folder/(short+".conllu");fetch(url,path)
            gold[tb]=read_gold(path);sources[tb]=metadata(path)
        freq=Counter(f for rows in gold.values() for f,_,_ in rows if re.fullmatch("[a-z]+",f) and len(f)<=100)
        wanted=set(sorted(freq,key=lambda f:(-freq[f],f))[:args.max_types])
        wi,stats=analyze(parser,finder,wanted)
        if not wi:raise ValueError("no reconstructed candidates")
        control={"amamus":"amo","amaverunt":"amo","puellarum":"puella","tulit":"fero","sunt":"sum","consulibus":"consul","virtutis":"uirtus"}
        sm,_=analyze(parser,finder,set(map(norm,control)))
        stats["expected_lemma_checks"]={f:norm(l) in sm.get(norm(f),set()) for f,l in control.items()}
        ls=folder/"ls.xml";ka=folder/"kaikki.jsonl";gen=folder/"generated.gz"
        fetch(SOURCES["ls1"],ls);acquire(ka);fetch(URL,gen)
        assert metadata(ls)["sha256"]=="421782f2b444f2705077745e7b0455314bb0ebaee3d66acf0110f88e4b5a121c"
        assert metadata(gen)["sha256"]=="98d9bfde5b19e4aa0e0d5fa76a305a94f637577184123f3d291c0c86f04f0bbc"
        heads={norm(h) for h in headwords(ls)}
        genindex=load_subset(gen,wanted,heads);kaindex=defaultdict(set)
        for f,ks in form_index(ka).items():
            f=norm(f)
            if f in wanted:kaindex[f].update(norm(k) for k in ks)
        evaluation={}
        for tb,rows in gold.items():
            counts=evaluate([r for r in rows if r[0] in wanted],{"kaikki":kaindex,"generated":genindex,"lemlat":wi},heads)["counts"]
            evaluation[tb]={k.replace("lemlat","whitaker"):v for k,v in counts.items()}
        print(json.dumps({"whitaker":stats,"upstream":source,"snapshots":{"ls":metadata(ls),"kaikki":metadata(ka),"generated":metadata(gen),"ud":sources},"evaluation":evaluation,
          "limitations":"Python port with default filtering, head reconstruction restricted to nouns, verbs, adjectives and invariant parts of speech. Unsupported lexemes (including unique forms) yield no reconstructed candidate; errors remain in denominator. Frequent development sample; not an accuracy measure for grammar labels. Timing excludes data generation, not comparable to tablet. No source payload exported."},ensure_ascii=False),flush=True)
if __name__=="__main__":main()
