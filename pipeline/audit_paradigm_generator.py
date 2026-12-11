#!/usr/bin/env python3
"""Evaluate Whitaker-derived paradigm generator on the frozen pilot."""
import argparse
from collections import Counter,defaultdict
import csv
import importlib.metadata
import json
from pathlib import Path
from audit_tei_ocr import metadata
from import_tei import key

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--analyzer",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    from latincy_lexicon.generator import Generator
    gen=Generator.from_json(str(args.analyzer))
    with Path(__file__).with_name("pilot100.csv").open() as f:
        words=[r["lemma"] for r in csv.DictReader(f)]
    counts=Counter()
    misses=[]
    examples=defaultdict(set)
    target_forms={"rosae","puellarum","amaverunt","tulit","profectus","vis","sunt","petunt","militibus"}
    target_keys={key(x) for x in target_forms}
    feature_sets=defaultdict(set)
    for w in words+["amo","proficiscor"]:
        fs=gen.generate(w,include_variants=True)
        if not fs:
            misses.append(w);continue
        counts["lemmas_with_paradigm"]+=int(w in words)
        for f in fs:
            counts["candidate_analyses"]+=1
            if f.alternate:counts["alternate_flagged"]+=1
            surface=key(f.form)
            feat=json.dumps(f.feats,sort_keys=True,ensure_ascii=False) if isinstance(f.feats,dict) else str(f.feats)
            if feat:counts["analyses_with_features"]+=1
            feature_sets[surface].add((key(w),str(f.upos),feat))
            if surface in target_keys:
                examples[surface].add((w,str(f.upos),feat))
    counts["distinct_surface_keys"]=len(feature_sets)
    counts["distinct_analysis_tuples"]=sum(len(x) for x in feature_sets.values())
    counts["ambiguous_surface_keys"]=sum(len(x)>1 for x in feature_sets.values())
    report={"package_version":importlib.metadata.version("latincy-lexicon"),
      "analyzer":metadata(args.analyzer),"counts":dict(counts),"pilot_total":len(words),
      "missing_lemmas":misses,
      "test_forms":{k:[{"lemma":a,"upos":b,"features":c} for a,b,c in sorted(examples[key(k)])] for k in sorted(target_forms)},
      "limitations":["Generator output is candidate morphology, not independently validated.",
       "Counts include two control lemmas outside pilot for forms, but pilot coverage counts only pilot.",
       "Alternate flags on irregular verbs are advisory; do not silently discard.",
       "No morphology source data redistributed."]}
    if not counts["candidate_analyses"]:raise ValueError("Generator returned no data")
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
