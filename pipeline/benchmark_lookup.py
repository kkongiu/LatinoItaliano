#!/usr/bin/env python3
"""Measure lookup coverage, not linguistic accuracy, on classical TEI corpora."""
import argparse
from collections import Counter,defaultdict
import json
from pathlib import Path
import re
import tempfile
import urllib.request
import xml.etree.ElementTree as ET
from audit_kaikki import acquire
from audit_tei_ocr import tag, fetch, SOURCES, metadata
from extract_calonghi import headwords
from import_tei import key

# CTS identifiers; read __cts__.xml and report edition/work selected.
WORKS={"cesare":("phi0448","phi001"),"virgilio":("phi0690","phi003"),
       "livio":("phi0914","phi001"),"cicerone":("phi0474","phi013")}
API="https://api.github.com/repos/PerseusDL/canonical-latinLit/contents/data/"
WORD=re.compile(r"[^\W\d_]+",re.UNICODE)

def download_work(author,work,target):
    url=API+author+"/"+work
    req=urllib.request.Request(url,headers={"User-Agent":"LatinoItaliano-coverage-audit/0.1"})
    with urllib.request.urlopen(req,timeout=60) as r:
        listing=json.load(r)
    files=sorted([f for f in listing if f.get("name","").endswith(".xml")
          and ".perseus-lat" in f["name"] and f.get("download_url")],key=lambda f:f["name"])
    if not files:raise ValueError("No Latin TEI edition in directory")
    choice=files[0]
    fetch(choice["download_url"],target)
    return choice["name"],choice["download_url"]

def tokens(path,limit):
    root=ET.parse(path).getroot()
    body=next((x for x in root.iter() if tag(x)=="body"),None)
    if body is None:raise ValueError("No TEI body")
    def pieces(node):
        if node.text:yield node.text
        for c in node:
            if tag(c) not in {"note","bibl","head","fw","speaker","stage","label"}:
                yield from pieces(c)
            if c.tail:yield c.tail
    # TEI inline tags sometimes split a word. Concatenation preserves adjacency.
    txt="".join(pieces(body))
    count=0
    for m in WORD.finditer(txt):
        k=key(m.group())
        if k:
            yield k;count+=1
        if count>=limit:return

def form_index(path):
    forms=defaultdict(set)
    with path.open(encoding="utf-8") as f:
        for l in f:
            if not l.strip():continue
            r=json.loads(l)
            if r.get("lang_code")!="la" or not r.get("word"):continue
            k=key(r["word"])
            for s in r.get("senses",[]):
                for v in s.get("form_of",[]):
                    if isinstance(v,dict) and v.get("word"):forms[k].add(key(v["word"]))
    return forms

def evaluate(words,heads,forms):
    counts=Counter()
    distinct=set()
    missing=Counter()
    for w in words:
        distinct.add(w);counts["tokens"]+=1
        direct=w in heads
        targets=forms.get(w,set())
        linked=targets&heads
        if direct:counts["direct_headword"]+=1
        if targets:counts["with_source_form_assertion"]+=1
        if linked:counts["with_linked_form_target"]+=1
        if len(linked)>1:counts["multiple_linked_target_keys"]+=1
        if direct or linked:counts["covered_union"]+=1
        else:missing[w]+=1
    n=counts["tokens"]
    if not n:raise ValueError("No tokens")
    return {"counts":dict(counts),"distinct_token_keys":len(distinct),
      "union_token_coverage_pct":round(100*counts["covered_union"]/n,3),
      "uncovered_distinct":len(missing),"uncovered_token_frequencies_top20":missing.most_common(20)}

def self_test():
    r=evaluate(["rosa","rosae","vis","no"],{"rosa","uis","uolo"},{"rosae":{"rosa"},"vis":{"uolo","uis"}})
    assert r["counts"]["covered_union"]==3 and r["counts"]["multiple_linked_target_keys"]==1
    print("Coverage fixture PASS")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--self-test",action="store_true");p.add_argument("--output",type=Path)
    p.add_argument("--limit",type=int,default=10000)
    args=p.parse_args()
    if args.self_test:self_test();return
    if not args.output or args.limit<1:p.error("output and positive limit required")
    with tempfile.TemporaryDirectory() as d:
        d=Path(d);ls=d/"ls.xml";ka=d/"kaikki.jsonl"
        fetch(SOURCES["ls1"],ls);acquire(ka)
        heads=headwords(ls);forms=form_index(ka)
        result={"lexical_source":metadata(ls),"form_source":metadata(ka),"work_samples":{},
          "sample_limit_per_work":args.limit,
          "limitations":["Headword or form-target match does not prove correct contextual analysis.",
                         "Kaikki form assertions are not independently validated.",
                         "First tokens are a convenience sample, not a held-out gold corpus.",
                         "TEI edition identification and tokenization need manual review."]}
        for name,(author,work) in WORKS.items():
            try:
                path=d/(name+".xml");edition,url=download_work(author,work,path)
                result["work_samples"][name]={"cts_work":author+"."+work,"edition":edition,"url":url,
                  **metadata(path),**evaluate(tokens(path,args.limit),heads,forms)}
            except Exception as e:
                result["work_samples"][name]={"status":"unavailable","error":str(e)}
        if not any("counts" in x for x in result["work_samples"].values()):raise ValueError("No work available")
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
