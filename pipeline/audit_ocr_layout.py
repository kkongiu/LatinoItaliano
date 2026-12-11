#!/usr/bin/env python3
"""Measure page and typographic structure in IA ABBYY OCR; no raw text exported."""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
import tempfile
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from audit_tei_ocr import tag, fetch, metadata

ITEM="dizionariolatino02geor"

def select_file():
    url=f"https://archive.org/metadata/{ITEM}"
    with urllib.request.urlopen(url,timeout=60) as response:
        meta=json.load(response)
    files=[f for f in meta.get("files",[]) if f.get("name","").endswith("_abbyy.gz")]
    if len(files)!=1:
        raise ValueError(f"Expected one ABBYY file, found {len(files)}")
    name=files[0]["name"]
    return f"https://archive.org/download/{ITEM}/{urllib.parse.quote(name)}"

def audit(path):
    counts=Counter()
    page_counts=Counter()
    opener=gzip.open if path.suffix==".gz" else open
    with opener(path,"rb") as f:
        for event,e in ET.iterparse(f,events=("end",)):
            t=tag(e)
            if t=="page":
                counts["pages"]+=1
                local=Counter(tag(x) for x in e.iter())
                for k in ("block","par","line","formatting","charParams"):
                    counts[k]+=local[k]
                blocks=sum(tag(x)=="block" and x.get("blockType")=="Text" for x in e.iter())
                page_counts[str(blocks)]+=1
                for x in e.iter():
                    if tag(x)=="formatting":
                        if x.get("bold","").lower() in ("1","true"):
                            counts["bold_formatting"]+=1
                        if x.get("italic","").lower() in ("1","true"):
                            counts["italic_formatting"]+=1
                    elif tag(x)=="charParams":
                        if x.get("wordStart","").lower() in ("1","true"):
                            counts["word_starts"]+=1
                        if all(x.get(k) is not None for k in ("l","t","r","b")):
                            counts["chars_with_coordinates"]+=1
                e.clear()
    if not counts["pages"]:
        raise ValueError("No ABBYY page elements")
    return {**metadata(path),"counts":dict(counts),"page_histogram_text_blocks":dict(page_counts),
            "limitations":["Typography and bounding boxes are OCR-derived, not manually verified.",
                           "Bold segments are not necessarily dictionary headwords.",
                           "No page-to-lemma alignment or text accuracy estimated."]}

def self_test():
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/"test.xml"
        p.write_text('<document><page><block blockType="Text"><par><line><formatting bold="1"><charParams wordStart="1" l="1" t="2" r="3" b="4">a</charParams></formatting></line></par></block></page></document>')
        r=audit(p)
        assert r["counts"]["pages"]==1 and r["counts"]["bold_formatting"]==1
        assert r["counts"]["chars_with_coordinates"]==1 and r["counts"]["word_starts"]==1
    print("ABBYY layout fixture PASS")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--output",type=Path)
    p.add_argument("--raw",type=Path,default=Path("raw/calonghi-abbyy.gz"))
    args=p.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.output: p.error("--output required")
    url=select_file()
    fetch(url,args.raw)
    r=audit(args.raw)
    r["url"]=url
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(r,indent=2)+"\n")
    print(json.dumps(r,indent=2))
if __name__=="__main__":
    main()
