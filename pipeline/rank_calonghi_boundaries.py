#!/usr/bin/env python3
"""Rank Calonghi headword boundary candidates; no automatic semantic merge."""
import argparse
from collections import Counter,defaultdict
import csv
import json
from pathlib import Path
import re
import tempfile
from audit_tei_ocr import metadata,fetch,SOURCES
from audit_ocr_layout import select_file
from extract_calonghi import extract,headwords
from import_tei import key

HEAD=re.compile(r"^\s*(?:(?:\d{1,2})[.)]\s*)?([^\W\d_]+)",re.UNICODE)
GRAMMAR=re.compile(r"(?<!\w)(?:m|f|n|agg|avv|prep|cong|pron|part|inter|indecl|num|sost|trans|intr|dep)\s*\.",re.I)
ADJ=re.compile(r"^,\s*(?:a\s*,\s*um|is\s*,\s*e|e)\s*[,.(]",re.I)
# Reference headwords observed in Wikisource page 769 (transcribed, not proofread),
# and page 1081 (incomplete OCR). These are targeted diagnostic checks, not gold.
REFERENCE={769:"latusculum laudabilis laudabiliter laudatio laudativus laudator laudatrix laudatus".split(),
           1081:"princeps principalis principaliter principatus principialis principium".split()}

def score(row,heads):
    text=row["source_text"]
    m=HEAD.match(text)
    if not m:return None
    word=m.group(1);k=key(word)
    if k not in heads:return None
    tail=text[m.end():].lstrip()
    if not tail:return None
    comma=tail.startswith(",")
    grammar=bool(GRAMMAR.search(tail[:55])) or bool(ADJ.match(tail))
    # Roman/Arabic conjugation indicators are weak; do not treat alone as verified.
    conj=bool(re.match(r"^,\s*[^,]{1,14},\s*[^,]{1,14},\s*[1-4]\b",tail))
    off=0;bold=False
    for ch in row["formatting"]:
        if off<=m.start(1)<off+len(ch["text"]):bold=ch["bold"];break
        off+=len(ch["text"])
    paragraph=row["line"]==0
    aligned=False
    if row["bbox"] and row["block_bbox"]:
        width=max(1,row["block_bbox"][2]-row["block_bbox"][0])
        aligned=abs(row["bbox"][0]-row["block_bbox"][0])<=0.07*width
    signals={"comma":comma,"grammar_marker":grammar,"conjugation_pattern":conj,
             "bold":bold,"paragraph_start":paragraph,"left_aligned":aligned}
    if not (comma or bold or paragraph):return None
    points=2*comma+3*grammar+2*conj+2*bold+paragraph+aligned
    if len(k)<=2 and not(grammar or conj):points-=3
    if not comma and not grammar and not bold:points-=2
    return {"word":word,"key":k,"score":points,"signals":signals,
            "page":row["page"],"block":row["block"],"paragraph":row["paragraph"],"line":row["line"],
            "bbox":row["bbox"],"source_text":text,"review_status":"pending"}

def run(lines,heads,pilot,candidates):
    counts=Counter()
    keys=defaultdict(set)
    best=defaultdict(int)
    reference=defaultdict(list)
    refs={key(w) for ws in REFERENCE.values() for w in ws}
    with lines.open(encoding="utf-8") as f,candidates.open("w",encoding="utf-8") as out:
        for l in f:
            row=json.loads(l)
            counts["lines"]+=1
            r=score(row,heads)
            if r is None:continue
            k=r["key"];s=r["score"]
            tier="high" if s>=7 else "medium" if s>=4 else "low"
            counts[tier]+=1;keys[tier].add(k);best[k]=max(best[k],s)
            if k in refs:
                reference[k].append({"page":r["page"],"score":s})
            out.write(json.dumps(r,ensure_ascii=False)+"\n")
    ref_results={}
    for page,ws in REFERENCE.items():
        ref_results[str(page)]={}
        for w in ws:
            rows=sorted(reference[key(w)],key=lambda x:(abs(x["page"]-page),-x["score"]))
            ref_results[str(page)][w]=rows[:3]
    return {"counts":dict(counts),"distinct_keys_by_tier":{t:len(v) for t,v in keys.items()},
        "distinct_candidate_keys":len(best),
        "pilot_with_any_candidate":sum(k in best for k in pilot),
        "pilot_with_score_at_least_4":sum(best[k]>=4 for k in pilot),
        "pilot_with_score_at_least_7":sum(best[k]>=7 for k in pilot),
        "reference_diagnostics":ref_results,
        "limitations":["Scores are heuristics, not measured confidence probabilities.",
         "Reference pages from Wikisource are not verified gold; page index offset from ABBYY is unknown.",
         "No lemma boundary, column reading order, OCR or semantic link declared reviewed.",
         "Raw candidate file stays local."]}
def self_test():
    row={"source_text":" 2. rosa, ae, f. fiore","formatting":[{"text":" 2. ","bold":False},{"text":"rosa","bold":True},{"text":", ae, f. fiore","bold":False}],
         "page":1,"block":0,"paragraph":0,"line":0,"bbox":[10,20,90,25],"block_bbox":[10,10,110,100]}
    r=score(row,{"rosa"})
    assert r and r["key"]=="rosa" and r["score"]>=7
    row["source_text"]="in hoc libro";row["formatting"]=[{"text":row["source_text"],"bold":False}];row["line"]=1
    assert score(row,{"in"}) is None
    print("Boundary ranking fixture PASS")
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--self-test",action="store_true");p.add_argument("--output",type=Path)
    args=p.parse_args()
    if args.self_test:self_test();return
    if not args.output:p.error("--output required")
    with Path(__file__).with_name("pilot100.csv").open() as f:
        pilot={key(r["lemma"]) for r in csv.DictReader(f)}
    with tempfile.TemporaryDirectory() as d:
        d=Path(d);ls=d/"ls.xml";raw=d/"ocr.gz";lines=d/"lines.jsonl";out=d/"candidates.jsonl"
        fetch(SOURCES["ls1"],ls);fetch(select_file(),raw)
        heads=headwords(ls)
        extract(raw,heads,lines,pilot)
        r=run(lines,heads,pilot,out);r["ocr"]=metadata(raw);r["tei"]=metadata(ls)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
