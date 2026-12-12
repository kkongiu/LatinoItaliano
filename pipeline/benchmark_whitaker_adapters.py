#!/usr/bin/env python3
"""Compare all three adapters and base+Whitaker across complete UD test sets.
Only aggregate results, no external data persisted or distributed."""
import json,tempfile
from pathlib import Path
from collections import defaultdict,Counter
from audit_tei_ocr import fetch,metadata,SOURCES
from audit_generated_forms import URL,norm
from audit_kaikki import acquire
from benchmark_lookup import form_index
from benchmark_extended import load_subset
from extract_calonghi import headwords
from run_whitaker_comparison import install
from benchmark_whitaker_features import gold_rows,evaluate
from morphology_eval_partitions import eligible
from whitaker_adapter import analyze_versions

def measure(rows,heads,ka,gen,wi):
    totals=Counter();pos=defaultdict(Counter)
    for f,truth,p,_ in rows:
        base=({f} if f in heads else set())|ka.get(f,set())|gen.get(f,set())
        w=wi.get(f,set());combined=base|w
        for c in (totals,pos[p]):
            c["tokens"]+=1
            c["base_correct"]+=truth in base
            c["whitaker_correct"]+=truth in w
            c["combined_correct"]+=truth in combined
            c["ambiguous"]+=len(combined)>1
            c["candidate_count"]+=len(combined)
            c["covered"]+=bool(combined)
    return {"total":dict(totals),"pos":{k:dict(v) for k,v in sorted(pos.items())}}

def main():
    with tempfile.TemporaryDirectory() as d:
        folder=Path(d);parser,finder,source=install(folder)
        gold={};snapshots={}
        for tb,short in [("CIRCSE","circse"),("PROIEL","proiel"),("Perseus","perseus"),("UDante","udante")]:
            url=f"https://raw.githubusercontent.com/UniversalDependencies/UD_Latin-{tb}/r2.17/la_{short}-ud-test.conllu"
            path=folder/(short+".conllu");fetch(url,path)
            gold[tb]=list(gold_rows(path));snapshots[tb]=metadata(path)
        evaluated={f for rows in gold.values() for f,_,_,_ in rows}
        words={f for f in evaluated if eligible(f)}
        links,features,stats=analyze_versions(parser,finder,words)
        for f in words:
            assert links["v1"].get(f,set())<=links["v2"].get(f,set())<=links["v3"].get(f,set())
        ls=folder/"ls.xml";ka=folder/"kaikki.jsonl";gen=folder/"generated.gz"
        fetch(SOURCES["ls1"],ls);acquire(ka);fetch(URL,gen)
        assert metadata(ls)["sha256"]=="421782f2b444f2705077745e7b0455314bb0ebaee3d66acf0110f88e4b5a121c"
        assert metadata(gen)["sha256"]=="98d9bfde5b19e4aa0e0d5fa76a305a94f637577184123f3d291c0c86f04f0bbc"
        heads={norm(h) for h in headwords(ls)}
        genindex=load_subset(gen,evaluated,heads);kaindex=defaultdict(set)
        for f,ks in form_index(ka).items():
            f=norm(f)
            if f in evaluated:kaindex[f].update(norm(k) for k in ks)
        report={}
        for v in links:
            report[v]={tb:{"lemma":measure(rows,heads,kaindex,genindex,links[v]),
                "grammar":evaluate(rows,features[v])["overall"]} for tb,rows in gold.items()}
        print(json.dumps({"adapter_comparison":report,"stats":stats,"source":source,
            "snapshots":{"ud":snapshots,"ls":metadata(ls),"kaikki":metadata(ka),"generated":metadata(gen)},
            "limitations":"Pronoun anchors hand-selected without corpus labels, matched by upstream lexical identity and explicit case. Multiple anchors preserved; known upstream errors remain. Normalized lemma recall only, not disambiguation; grammar joint recall of selected mapped traits. Full denominators include unsupported forms. LEMLAT excluded in this rapid adapter benchmark; separate combined benchmark required."},ensure_ascii=False),flush=True)
if __name__=="__main__":main()
