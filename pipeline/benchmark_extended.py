#!/usr/bin/env python3
"""Compare the baseline with generated-form candidates on identical corpus tokens."""
import argparse
from collections import defaultdict
import gzip
import json
from pathlib import Path
import tempfile
from audit_tei_ocr import metadata,fetch,SOURCES
from audit_kaikki import acquire
from benchmark_lookup import WORKS,download_work,tokens,form_index,evaluate
from extract_calonghi import headwords
from audit_generated_forms import URL,norm

def load_subset(path,wanted,heads):
    found=defaultdict(set)
    with gzip.open(path,"rt",encoding="utf-8") as f:
        for line in f:
            if not line.strip():continue
            row=json.loads(line)
            k=norm(row["form"])
            if k not in wanted:continue
            for lemma in row["lemmas"]:
                h=norm(lemma["headword"])
                if h in heads:found[k].add(h)
    return found

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        d=Path(d);ls=d/"ls.xml";ka=d/"kaikki.jsonl";gen=d/"generated.gz"
        fetch(SOURCES["ls1"],ls);acquire(ka);fetch(URL,gen)
        heads=headwords(ls);kaidx=form_index(ka)
        sample={};editions={}
        for name,(author,work) in WORKS.items():
            path=d/(name+".xml");edition,url=download_work(author,work,path)
            sample[name]=list(tokens(path,10000));editions[name]={"edition":edition,"url":url,**metadata(path)}
        generated=load_subset(gen,{norm(x) for ws in sample.values() for x in ws},{norm(h) for h in heads})
        report={"source":{"generated":metadata(gen),"kaikki":metadata(ka),"ls":metadata(ls)},"samples":{},
                "limitations":["Identical first-token convenience samples; no contextual gold analysis.",
                "Generated lookup candidates may include false positives and rare forms; coverage is an upper-bound proxy.",
                "No grammatical tags or reviewed Italian glosses added; no source content redistributed."]}
        for name,ws in sample.items():
            base=evaluate(ws,heads,kaidx)
            wnorm=[norm(w) for w in ws]
            gnheads={norm(h) for h in heads}
            ka_normal=defaultdict(set)
            for w in set(ws):ka_normal[norm(w)].update(norm(h) for h in kaidx.get(w,set()))
            combined={w:ka_normal[w]|generated.get(w,set()) for w in set(wnorm)}
            new=evaluate(wnorm,gnheads,combined)
            report["samples"][name]={**editions[name],"tokens":len(ws),
                "baseline_coverage_pct":base["union_token_coverage_pct"],
                "extended_coverage_pct":new["union_token_coverage_pct"],
                "gain_pp":round(new["union_token_coverage_pct"]-base["union_token_coverage_pct"],3),
                "extended_counts":new["counts"],
                "uncovered_top20":new["uncovered_token_frequencies_top20"]}
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
        print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
