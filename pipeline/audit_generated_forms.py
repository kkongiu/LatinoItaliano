#!/usr/bin/env python3
"""Measure Zenodo paradigm-generated morphology; preserve all candidate lemmas."""
import argparse
from collections import Counter,defaultdict
import gzip
import json
from pathlib import Path
import tempfile
from audit_tei_ocr import metadata,fetch,SOURCES
from import_tei import key
from extract_calonghi import headwords

URL="https://zenodo.org/records/21884913/files/latin-lemma-table.jsonl.gz?download=1"
def norm(s):
    return key(s).replace("æ","ae").replace("œ","oe").replace("ſ","s")
def audit(path,heads):
    counts=Counter()
    forms=defaultdict(set)
    fields=Counter()
    for i,line in enumerate(gzip.open(path,"rt",encoding="utf-8"),1):
        if not line.strip():continue
        row=json.loads(line)
        counts["rows"]+=1
        if not isinstance(row.get("form"),str) or not isinstance(row.get("lemmas"),list):
            raise ValueError(f"Unexpected schema at row {i}")
        f=norm(row["form"])
        if not f:counts["empty_forms"]+=1;continue
        for item in row["lemmas"]:
            counts["candidate_records"]+=1
            if not isinstance(item,dict):counts["invalid_candidate"]+=1;continue
            fields.update(item.keys())
            h=item.get("headword")
            if not isinstance(h,str) or not h.strip():
                counts["missing_headword"]+=1;continue
            k=norm(h)
            if item.get("ls"):counts["candidate_with_ls_reference"]+=1
            if k in heads:
                counts["candidate_matching_ls_normalized_headword"]+=1
                forms[f].add(k)
            else:counts["candidate_without_ls_headword_match"]+=1
    counts["distinct_matched_form_keys"]=len(forms)
    counts["distinct_matched_form_lemma_pairs"]=sum(map(len,forms.values()))
    counts["ambiguous_matched_form_keys"]=sum(len(v)>1 for v in forms.values())
    if not forms:raise ValueError("No matching forms")
    examples={s:sorted(forms.get(norm(s),set())) for s in ("rosae","puellarum","amaverunt","tulit","profectus","vis","sunt","petunt")}
    return {**metadata(path),"counts":dict(counts),"candidate_fields":dict(fields),
        "test_form_candidate_keys":examples,
        "limitations":["Generated forms may be unattested or implausible.",
         "Normalized headword matches are not verified entry links.",
         "No grammatical tags or contextual correctness inferred.",
         "The upstream CC BY 4.0 declaration must be reconciled with any upstream LS BY-SA obligations before redistribution.",
         "No raw dataset or generated morphology index distributed."]}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as d:
        d=Path(d);ls=d/"ls.xml";raw=d/"forms.gz"
        fetch(SOURCES["ls1"],ls);fetch(URL,raw)
        r=audit(raw,{norm(h) for h in headwords(ls)})
        r["url"]=URL;r["ls_source"]=metadata(ls)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
