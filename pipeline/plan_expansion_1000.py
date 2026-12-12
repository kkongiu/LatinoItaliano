#!/usr/bin/env python3
"""Prioritize an internal 1,000-key candidate inventory; no lexical payload exported."""
import argparse,json,tempfile
from collections import Counter,defaultdict
from pathlib import Path
from fractions import Fraction
from audit_tei_ocr import metadata,fetch,SOURCES
from audit_kaikki import acquire
from benchmark_lookup import WORKS,download_work,tokens,form_index
from benchmark_extended import load_subset
from audit_generated_forms import URL,norm
from extract_calonghi import headwords
from build_editorial_v1 import ROOT

LS_SHA="421782f2b444f2705077745e7b0455314bb0ebaee3d66acf0110f88e4b5a121c"
GEN_SHA="98d9bfde5b19e4aa0e0d5fa76a305a94f637577184123f3d291c0c86f04f0bbc"
def select(pilot,samples,heads,links,target=1000):
    # Candidate support split equally among all plausible keys, not true lemma frequency.
    scores=defaultdict(Fraction);authors=defaultdict(set)
    for author,ws in samples.items():
        for w,n in Counter(ws).items():
            candidates=(links.get(w,set())|({w} if w in heads else set()))&heads
            if not candidates:continue
            for k in candidates:
                scores[k]+=Fraction(n,len(candidates));authors[k].add(author)
    ranking=sorted((k for k in scores if k not in pilot),key=lambda k:(-scores[k],-len(authors[k]),k))
    if len(ranking)<target-len(pilot):raise ValueError("insufficient corpus-supported candidates")
    return set(pilot)|set(ranking[:target-len(pilot)]),scores,authors
def proxy(ws,selected,heads,links):
    c=Counter()
    for w,n in Counter(ws).items():
        candidates=(links.get(w,set())|({w} if w in heads else set()))&heads
        c["tokens"]+=n
        if candidates&selected:c["any_candidate_in_inventory"]+=n
        if len(candidates)>1:c["ambiguous_tokens"]+=n
        if candidates and candidates<=selected:c["all_candidates_in_inventory"]+=n
    return dict(c)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--report",type=Path,required=True);p.add_argument("--check-lot-a",action="store_true");p.add_argument("--check-manifest",action="store_true");args=p.parse_args()
    pilot={norm(json.loads(l)["lemma"]) for l in (ROOT/"data/pilot/draft-v0.jsonl").read_text().splitlines() if l.strip()}
    assert len(pilot)==100
    with tempfile.TemporaryDirectory() as d:
        folder=Path(d);ls=folder/"ls.xml";ka=folder/"kaikki.jsonl";gen=folder/"generated.gz"
        fetch(SOURCES["ls1"],ls);acquire(ka);fetch(URL,gen)
        assert metadata(ls)["sha256"]==LS_SHA and metadata(gen)["sha256"]==GEN_SHA
        heads={norm(k) for k in headwords(ls)}
        samples={};holdouts={};editions={}
        # 10k prefix for prioritization, immediately following up to 5k for diagnostic only.
        # Adjacent passages in same works are not independent gold test data.
        for author,(a,w) in WORKS.items():
            path=folder/(author+".xml");edition,url=download_work(a,w,path)
            ws=[norm(x) for x in tokens(path,15000)]
            if len(ws)<10000:raise ValueError("short corpus")
            samples[author]=ws[:10000];holdouts[author]=ws[10000:]
            editions[author]={"edition":edition,"url":url,**metadata(path)}
        wanted={w for ws in list(samples.values())+list(holdouts.values()) for w in ws}
        links=load_subset(gen,wanted,heads)
        for form,ks in form_index(ka).items():
            f=norm(form)
            if f in wanted:links[f].update(norm(k) for k in ks if norm(k) in heads)
        inventory,scores,authors=select(pilot,samples,heads,links)
        assert len(inventory)==1000 and pilot<=inventory
        # The inventory is temporary: combined candidate metadata not redistributed.
        (folder/"candidate-inventory.json").write_text(json.dumps(sorted(inventory)))
        report={"inventory_keys":len(inventory),"pilot_keys":len(pilot),"new_candidate_keys":len(inventory-pilot),
          "new_keys_supported_by_multiple_authors":sum(len(authors[k])>1 for k in inventory-pilot),
          "selection_proxy":{a:{"pilot":proxy(ws,pilot,heads,links),"expanded":proxy(ws,inventory,heads,links)} for a,ws in samples.items()},
          "adjacent_sample_proxy":{a:{"pilot":proxy(ws,pilot,heads,links),"expanded":proxy(ws,inventory,heads,links)} for a,ws in holdouts.items()},
          "source_snapshots":{"ls":metadata(ls),"kaikki":metadata(ka),"generated":metadata(gen)},"editions":editions,
          "validated_new_lemmas":0,"status":"candidate inventory only; no source payload exported; L06 and rights gates remain"}
        if args.check_lot_a:
            from build_expansion_lot_a import load_lot
            from audit_kaikki import classify
            lot={norm(r["lemma"]) for r in load_lot()}
            ka_keys=set()
            for line in ka.open(encoding="utf-8"):
                if not line.strip():continue
                row=json.loads(line)
                if row.get("lang_code")=="la" and norm(row.get("word","")) in lot and any(classify(s)=="gloss_candidate" for s in row.get("senses",[])):
                    ka_keys.add(norm(row["word"]))
            report["lot_a"]={"keys":len(lot),"in_inventory":len(lot&inventory),"in_ls":len(lot&heads),
                "with_kaikki_gloss_candidates":len(ka_keys),"selection_proxy":{a:proxy(ws,pilot|lot,heads,links) for a,ws in samples.items()},
                "adjacent_sample_proxy":{a:proxy(ws,pilot|lot,heads,links) for a,ws in holdouts.items()},
                "status":"lemma-level candidates only, no source gloss imported or validated"}
        if args.check_manifest:
            from build_expansion_manifest import load_manifest
            from audit_kaikki import classify
            groups={spec["id"]:{norm(r["lemma"]) for r in rows} for spec,rows in load_manifest()}
            cumulative=set(pilot)
            missing_gloss=set().union(*groups.values())
            ka_keys=set()
            for line in ka.open(encoding="utf-8"):
                if not line.strip():continue
                row=json.loads(line)
                k=norm(row.get("word",""))
                if row.get("lang_code")=="la" and k in missing_gloss and any(classify(s)=="gloss_candidate" for s in row.get("senses",[])):
                    ka_keys.add(k)
            results={}
            for lot,group in groups.items():
                if cumulative&group:raise ValueError("duplicate key across lots")
                cumulative.update(group)
                results[lot]={"lot_keys":len(group),"cumulative_keys":len(cumulative),"in_inventory":len(group&inventory),
                    "cumulative_in_inventory":len(cumulative&inventory),"in_ls":len(group&heads),"with_kaikki_gloss_candidates":len(group&ka_keys),
                    "selection_proxy":{a:proxy(ws,cumulative,heads,links) for a,ws in samples.items()},
                    "adjacent_sample_proxy":{a:proxy(ws,cumulative,heads,links) for a,ws in holdouts.items()}}
            report["manifest_coverage"]={"lots":results,"remaining_priority_keys":len(inventory-cumulative),
                "status":"lemma-level candidate overlap only, no source gloss imported or validated"}
    args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,ensure_ascii=False))
if __name__=="__main__":main()
