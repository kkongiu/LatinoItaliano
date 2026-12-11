#!/usr/bin/env python3
"""Calonghi layout extraction and conservative alignment candidates (not validated entries)."""
import argparse
from collections import Counter
import csv
import gzip
import json
from pathlib import Path
import re
import tempfile
import xml.etree.ElementTree as ET
from audit_tei_ocr import tag, fetch, SOURCES, metadata
from audit_ocr_layout import select_file
from import_tei import key

WORD=re.compile(r"[^\W\d_]+",re.UNICODE)

def headwords(path):
    out=set()
    for _,e in ET.iterparse(path,events=("end",)):
        if tag(e) in ("entry","entryFree"):
            w=key(re.sub(r"\d+$","",e.get("key","")))
            if w: out.add(w)
            e.clear()
    if not out: raise ValueError("Empty TEI headword index")
    return out

def bbox(e):
    try: return [int(e.attrib[k]) for k in ("l","t","r","b")]
    except (KeyError,ValueError): return None

def line_data(line):
    chunks=[]
    for fmt in line.iter():
        if tag(fmt)!="formatting": continue
        chars=[x for x in fmt.iter() if tag(x)=="charParams"]
        txt="".join(x.text or "" for x in chars)
        if txt:
            chunks.append({"text":txt,"bold":fmt.get("bold","").lower() in ("1","true"),
                           "italic":fmt.get("italic","").lower() in ("1","true")})
    return "".join(x["text"] for x in chunks),chunks

def extract(path, heads, output, pilot):
    counts=Counter()
    matches=set()
    hit=Counter()
    with gzip.open(path,"rb") if path.suffix==".gz" else path.open("rb") as src, output.open("w",encoding="utf-8") as out:
        for _,page in ET.iterparse(src,events=("end",)):
            if tag(page)!="page": continue
            counts["pages"]+=1
            pno=counts["pages"]
            for bi,block in enumerate(x for x in page.iter() if tag(x)=="block" and x.get("blockType")=="Text"):
                for pi,para in enumerate(x for x in block.iter() if tag(x)=="par"):
                    for li,line in enumerate(x for x in para.iter() if tag(x)=="line"):
                        counts["lines"]+=1
                        txt,chunks=line_data(line)
                        if not txt.strip():
                            counts["blank_lines"]+=1
                            continue
                        m=WORD.search(txt)
                        candidate=None
                        if m:
                            word=m.group()
                            w=key(word)
                            # Bold must cover the start of the first token.
                            offset=0
                            bold=False
                            for ch in chunks:
                                if offset<=m.start()<offset+len(ch["text"]):
                                    bold=ch["bold"]; break
                                offset+=len(ch["text"])
                            if w in heads and (li==0 or bold):
                                confidence="bold_paragraph_start" if bold and li==0 else "bold_line_start" if bold else "paragraph_start"
                                candidate={"source_word":word,"normalized_key":w,"signal":confidence,"review_status":"pending"}
                                counts["candidate_"+confidence]+=1
                                matches.add(w)
                                if w in pilot: hit[w]+=1
                        row={"page":pno,"block":bi,"paragraph":pi,"line":li,"bbox":bbox(line),
                             "block_bbox":bbox(block),"source_text":txt,"formatting":chunks,
                             "headword_candidate":candidate}
                        out.write(json.dumps(row,ensure_ascii=False)+"\n")
                        counts["nonblank_lines"]+=1
                        if row["bbox"]: counts["lines_with_bbox"]+=1
            page.clear()
    if not counts["pages"] or not counts["nonblank_lines"]: raise ValueError("Empty OCR layout")
    return {"source":metadata(path),"counts":dict(counts),"distinct_headword_candidates":len(matches),
            "pilot_matched":len(hit),"pilot_total":len(pilot),"pilot_candidate_counts":dict(sorted(hit.items())),
            "pilot_missing":sorted(pilot-hit.keys()),
            "limitations":["Candidate start signals are not validated lemma boundaries.",
              "Retains source block order; column reading order not verified against scans.",
              "No automatic concatenation across paragraphs or pages; no silent OCR correction.",
              "Headword index normalization can conflate homographs; matches are not semantic alignments.",
              "Raw line file is local staging only, not a release artifact."]}

def self_test():
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/"f.xml"; o=Path(d)/"lines.jsonl"
        p.write_text('<document><page><block blockType="Text"><par><line l="1" t="2" r="3" b="4"><formatting bold="1"><charParams>res</charParams></formatting><formatting><charParams> cosa</charParams></formatting></line><line><formatting><charParams>res esempio</charParams></formatting></line></par></block></page></document>')
        r=extract(p,{"res"},o,{"res","ago"})
        rows=[json.loads(l) for l in o.read_text().splitlines()]
        assert r["counts"]["nonblank_lines"]==2
        assert r["counts"]["candidate_bold_paragraph_start"]==1
        assert rows[0]["source_text"]=="res cosa" and rows[1]["headword_candidate"] is None
        assert r["pilot_missing"]==["ago"]
    print("Calonghi candidate fixture PASS")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--output",type=Path)
    p.add_argument("--lines",type=Path,default=Path("build/calonghi-lines.jsonl"))
    args=p.parse_args()
    if args.self_test: self_test(); return
    if not args.output: p.error("--output required")
    with Path(__file__).with_name("pilot100.csv").open() as f:
        pilot={key(r["lemma"]) for r in csv.DictReader(f)}
    args.lines.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        ls=Path(d)/"ls.xml"; ab=Path(d)/"abbyy.gz"
        fetch(SOURCES["ls1"],ls); fetch(select_file(),ab)
        r=extract(ab,headwords(ls),args.lines,pilot)
        r["tei_source"]=metadata(ls)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
