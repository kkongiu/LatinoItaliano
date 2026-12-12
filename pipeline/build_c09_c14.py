#!/usr/bin/env python3
"""C09-C14: source diagnostics and corpus-prioritized inventories, not a released dictionary."""
import argparse, json, sqlite3, tempfile, re, unicodedata
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path
from build_editorial_v1 import ROOT
from build_c05_c07 import build_enrichment, DATA
from build_sense_review_packets import tasks, LS_SHA
from build_c08_review import source_index, digest
from audit_tei_ocr import metadata, fetch, SOURCES, tag
from audit_kaikki import acquire, classify
from audit_generated_forms import URL, norm
from import_tei import key
from benchmark_lookup import WORKS, download_work, tokens, form_index
from benchmark_extended import load_subset
from plan_expansion_1000 import select, proxy, GEN_SHA

def plain(s):
    return " ".join(unicodedata.normalize("NFC",s.casefold()).split()).strip(" .;,:")
def alternatives(s):
    # Whole comma/semicolon-separated editorial alternatives only, no fuzzy matching.
    return {plain(x) for x in re.split("[,;]",s) if plain(x)}
def entries(path):
    out=defaultdict(set)
    n=0
    for _,e in ET.iterparse(path,events=("end",)):
        if tag(e) not in ("entry","entryFree"):continue
        n+=1;raw=e.get("key","");k=key(re.sub(r"\d+$","",raw))
        if k:out[k].add((raw,f"entry/{n}"))
        e.clear()
    return out
def italian_index(path,keys):
    out=defaultdict(list)
    for n,line in enumerate(path.open(encoding="utf-8"),1):
        if not line.strip():continue
        row=json.loads(line)
        if row.get("lang_code")!="la":continue
        k=key(row.get("word",""))
        if k not in keys:continue
        for i,s in enumerate(row.get("senses",[])):
            if classify(s)=="gloss_candidate":
                out[k].append((f"line/{n}/senses/{i}",{plain(g) for g in s.get("glosses",[]) if isinstance(g,str) and plain(g)}))
    return out
def diagnose(ts,idx,heads,italian):
    groups=defaultdict(set)
    for t in ts.values():groups[t["search_key"]].add(t["draft_id"])
    missing=set(groups)-set(idx);categories=Counter();details=[]
    for k in sorted(missing):
        ls=bool(heads.get(k));ka=bool(italian.get(k))
        label=("ls_entry_only" if ls else "no_ls_entry")+("_with_italian_candidate" if ka else "_without_italian_candidate")
        categories[label]+=1;details.append((k,label))
    matches=[];counts=Counter()
    for tid,t in sorted(ts.items()):
        k=t["search_key"];g=alternatives(t["gloss"])
        locs=[loc for loc,glosses in italian.get(k,[]) if g & glosses]
        counts["tasks_with_italian_candidates"]+=bool(italian.get(k))
        counts["tasks_with_exact_gloss_overlap"]+=bool(locs)
        if locs:
            ambiguous=len(groups[k])>1
            counts["overlap_ambiguous_identity"]+=ambiguous
            counts["overlap_single_draft_identity"]+=not ambiguous
            matches.append({"task":tid,"fingerprint":t["fingerprint"],"locators":locs,
              "identity_ambiguous":ambiguous,"status":"candidate_only"})
    report={"missing_ls_sense_keys":len(missing),"missing_ls_sense_tasks":sum(t["search_key"] in missing for t in ts.values()),
       "missing_key_categories":dict(categories),"missing_keys_with_alternative_entry_or_gloss":sum(bool(heads.get(k) or italian.get(k)) for k in missing),
       **dict(counts),"verified_senses":0}
    return report,{"missing":details,"matches":matches}
def coverage(ws,selected,heads,links):
    c=Counter()
    for w,n in Counter(ws).items():
        candidates=(links.get(w,set())|({w} if w in heads else set()))&heads
        c["tokens"]+=n
        c["any_candidate"]+=n*bool(candidates&selected)
        c["all_candidates"]+=n*bool(candidates and candidates<=selected)
        c["multiple_selected_candidates"]+=n*(len(candidates&selected)>1)
        c["no_candidate_in_inventory"]+=n*not_bool(candidates&selected)
    return dict(c)
def not_bool(x):return int(not x)
def inventories(base,train,holdout,heads,links,targets=(5000,10000)):
    # Only training data enters the ranking. Preserve original keys, including those absent in LS.
    _,scores,authors=select(base,train,heads,links,target=len(base))
    ranking=sorted((k for k in scores if k not in base),key=lambda k:(-scores[k],-len(authors[k]),k))
    sets={len(base):set(base)}
    for t in targets:sets[t]=set(base)|set(ranking[:max(0,t-len(base))])
    result={}
    for target,selected in sets.items():
        result[str(target)]={"actual_keys":len(selected),"target_met":len(selected)==target,
            "new_candidates":len(selected-base),"new_italian_senses":0,
            "inventory_sha256":digest(sorted(selected)),
            "train":{a:coverage(ws,selected,heads,links) for a,ws in train.items()},
            "holdout":{a:coverage(ws,selected,heads,links) for a,ws in holdout.items()}}
    return sets,result
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--report",type=Path,required=True)
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        folder=Path(d);dbpath=folder/"draft.sqlite"
        build_enrichment(dbpath,json.loads(DATA.read_text()))
        with closing(sqlite3.connect(dbpath.resolve().as_uri()+"?mode=ro",uri=True)) as db:
            ts=tasks(db)
            assert not db.execute("SELECT count(*) FROM sense_source").fetchone()[0]
        keys={t["search_key"] for t in ts.values()}
        ls=folder/"ls.xml";ka=folder/"kaikki.jsonl";gen=folder/"forms.gz"
        fetch(SOURCES["ls1"],ls);acquire(ka);fetch(URL,gen)
        if metadata(ls)["sha256"]!=LS_SHA or metadata(gen)["sha256"]!=GEN_SHA:raise ValueError("pinned snapshot changed")
        idx=source_index(ls,keys,LS_SHA);heads=entries(ls);it=italian_index(ka,keys)
        diagnosis,detail=diagnose(ts,idx,heads,it)
        (folder/"candidate-review.json").write_text(json.dumps(detail,ensure_ascii=False))
        print("C09/C11 "+json.dumps(diagnosis,ensure_ascii=False),flush=True)
        base={norm(k) for k in keys};allheads={norm(k) for k in heads}
        train={};holdout={};editions={}
        for name,(author,work) in WORKS.items():
            path=folder/(name+".xml");edition,url=download_work(author,work,path)
            ws=[norm(w) for w in tokens(path,400000 if name=="livio" else 200000)]
            # Keep the original held-out block unchanged; add only later, disjoint Livy tokens.
            extra=ws[200000:];ws=ws[:200000]
            if len(ws)<1000:raise ValueError("short corpus")
            cut=int(len(ws)*0.8)
            train[name]=ws[:cut]+extra;holdout[name]=ws[cut:]
            editions[name]={"work":author+"."+work,"edition":edition,"url":url,**metadata(path),"train_tokens":cut+len(extra),"holdout_tokens":len(ws)-cut,"additional_training_tokens":len(extra),"holdout_token_offsets":[cut,len(ws)]}
        wanted={w for ws in list(train.values())+list(holdout.values()) for w in ws}
        links=load_subset(gen,wanted,allheads)
        for form,ks in form_index(ka).items():
            f=norm(form)
            if f in wanted:links[f].update(norm(k) for k in ks if norm(k) in allheads)
        sets,results=inventories(base,train,holdout,allheads,links)
        # Store only in temporary directory; inventories are candidates, not editorial entries.
        for target,selected in sets.items():(folder/f"inventory-{target}.json").write_text(json.dumps(sorted(selected)))
        report={"C09_C11":diagnosis,"C12_C14":results,"editions":editions,
          "snapshots":{"ls":metadata(ls),"kaikki":metadata(ka),"generated":metadata(gen)},
          "original_keys":len(keys),"original_senses":len(ts),"validated_senses":0,
          "limitations":["Exact Italian gloss overlap is not a semantic review; homonyms and source senses not automatically aligned.",
            "Fixed held-out blocks of same works, not independent works or contextual gold; tokenization and form analyses may err.",
            "Coverage is candidate retrieval, not translation accuracy. New inventories have no new Italian glosses. No release."]}
        args.report.parent.mkdir(parents=True,exist_ok=True)
        args.report.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
        print("C12-C14 "+json.dumps(report,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
