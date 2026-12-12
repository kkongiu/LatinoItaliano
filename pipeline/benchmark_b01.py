#!/usr/bin/env python3
"""B01: school-oriented classical proxy, exact offline lookup, never semantic accuracy."""
import argparse,hashlib,json,sqlite3,tempfile
from collections import Counter,defaultdict
from pathlib import Path
from contextlib import closing
from build_c27_c32 import build as build_c32
from build_editorial_v1 import ROOT
from benchmark_lookup import tokens
from audit_tei_ocr import fetch,metadata
from import_tei import key
SPEC=ROOT/"data/audit/b01-biennio-proxy.json"
PREFIX="https://raw.githubusercontent.com/PerseusDL/canonical-latinLit/master/data/"
def git_blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\x00"+data).hexdigest()
def samples(folder,spec_path=SPEC):
    spec=json.loads(spec_path.read_text());out={};meta={}
    for s in spec["sources"]:
        p=folder/(s["id"]+".xml");url=PREFIX+s["path"]
        fetch(url,p)
        if git_blob(p.read_bytes())!=s["git_blob_sha1"]:raise ValueError("source changed: "+s["id"])
        words=list(tokens(p,max(s["offsets"])+spec["window"]))
        for offset in s["offsets"]:
            w=words[offset:offset+spec["window"]]
            if len(w)!=spec["window"]:raise ValueError("short sample: "+s["id"])
            out[f'{s["id"]}:{offset}']=w
        meta[s["id"]]={"url":url,"git_blob_sha1":s["git_blob_sha1"],**metadata(p)}
    return out,meta
def evaluate(ws,direct,forms):
    counts=Counter();missing=Counter()
    for w in ws:
        a=direct.get(w,set());b=forms.get(w,set());union=a|b
        counts["tokens"]+=1
        counts["direct"]+=bool(a);counts["form"]+=bool(b)
        counts["form_only"]+=bool(b and not a)
        counts["covered"]+=bool(union)
        counts["ambiguous"]+=len(union)>1
        if not union:missing[w]+=1
    return dict(counts),missing
def index(db):
    direct=defaultdict(set);forms=defaultdict(set)
    for k,i in db.execute("SELECT search_key,id FROM entry"):direct[k].add(i)
    for k,i in db.execute("SELECT search_key,entry_id FROM form"):forms[k].add(i)
    return direct,forms
def measure(groups,direct,forms):
    total=Counter();miss=Counter();results={}
    for name,ws in groups.items():
        c,m=evaluate(ws,direct,forms);total.update(c);miss.update(m)
        results[name]={**c,"coverage_pct":round(c["covered"]/c["tokens"]*100,2)}
    return {"total":dict(total),"coverage_pct":round(total["covered"]/total["tokens"]*100,2),"windows":results,
      "missing_distinct":len(miss),"missing_top30":miss.most_common(30)}
def baseline(folder,groups):
    p=folder/"original.sqlite";build_c32(p)
    with closing(sqlite3.connect(p)) as db:
        direct,forms=index(db)
    return measure(groups,direct,forms)
def staged(groups,selected,heads,links):
    # External forms are candidate links, not identity-specific or validated morphology.
    direct={k:{k} for k in selected&heads}
    forms={f:ks&selected for f,ks in links.items()}
    return measure(groups,direct,forms)
def main():
    p=argparse.ArgumentParser();p.add_argument("--report",type=Path,required=True);a=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        folder=Path(d);groups,meta=samples(folder)
        result={"status":"classical_proxy_not_school_gold","original_c32":baseline(folder,groups),"source_snapshots":meta,
        "limitations":["Exact lemma or indexed form retrieval only, not meaning or correct contextual analysis.","No fuzzy matches count as coverage.","Not actual assigned school versions; authors selected from curriculum examples; sample fixed before measurement."]}
    a.report.parent.mkdir(parents=True,exist_ok=True)
    a.report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(result,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
