#!/usr/bin/env python3
"""Extract review candidates with exact TEI locators; never auto-promote them."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET
from audit_tei_ocr import tag, fetch, SOURCES, metadata
from import_tei import key

GRAMMAR={"pos","gen","itype","case","number","mood","usg"}
LANG="{http://www.w3.org/XML/1998/namespace}lang"
EXCLUDE_PROSE={"sense","cit","bibl","quote","author","pb","cb"}

def sense_prose(node):
    chunks=[node.text or ""]
    for child in node:
        if tag(child) not in EXCLUDE_PROSE:
            chunks.append(sense_prose(child))
        chunks.append(child.tail or "")
    return "".join(chunks)

def extract(path, pilot_keys, candidate_path):
    counts=Counter()
    hit=set()
    with candidate_path.open("w",encoding="utf-8") as out:
        for _,e in ET.iterparse(path,events=("end",)):
            if tag(e) not in ("entry","entryFree"):
                continue
            counts["entries_scanned"]+=1
            raw_key=e.get("key","")
            import re
            k=key(re.sub(r"\d+$","",raw_key))
            if k not in pilot_keys:
                e.clear()
                continue
            hit.add(k)
            counts["matched_entries"]+=1
            entry_loc=f"entry/{counts['entries_scanned']}"
            def walk(node,parts,sense_loc,ancestors,lang):
                for i,child in enumerate(node):
                    t=tag(child)
                    p=parts+(f"{t}[{i}]",)
                    locator=entry_loc+"/"+"/".join(p)
                    current_sense=locator if t=="sense" else sense_loc
                    current_lang=child.get(LANG) or child.get("lang") or lang
                    role=None
                    if t=="sense":
                        role="sense_prose_candidate"
                    elif t=="tr":
                        role="citation_translation_candidate" if "cit" in ancestors or "quote" in ancestors else "translation_candidate"
                    elif t in GRAMMAR and "cit" not in ancestors:
                        role="grammar_candidate"
                    elif t=="cit":
                        role="citation_candidate"
                    if role:
                        text=" ".join((sense_prose(child) if t=="sense" else "".join(child.itertext())).split())
                        if text:
                            record={"entry_key":raw_key,"normalized_key":k,
                                    "entry_locator":entry_loc,"sense_locator":current_sense,
                                    "locator":locator,"role":role,
                                    "source_language":current_lang or "und",
                                    "source_text":text,"review_status":"pending"}
                            out.write(json.dumps(record,ensure_ascii=False)+"\n")
                            counts[role]+=1
                            if role=="translation_candidate" and not current_sense:
                                counts["translation_outside_sense"]+=1
                    walk(child,p,current_sense,ancestors+(t,),current_lang)
            walk(e,(),None,(),e.get(LANG) or e.get("lang"))
            e.clear()
    return {**metadata(path),"counts":dict(counts),"pilot_match":len(hit),
            "missing":sorted(pilot_keys-hit),
            "limitations":["Source translation and sense prose candidates are not Italian definitions; prose may include labels, examples and mixed languages.",
                           "Language und means not explicitly declared in the traversed entry.",
                           "Citation text includes bibliographic material, not a clean quotation.",
                           "No automatic assignment to reviewed status. Candidate file is local only."]}

def self_test():
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/"f.xml"
        p.write_text('<TEI><entryFree key="rēs1"><pos>noun</pos><sense n="1"><trans><tr>thing</tr></trans><cit><quote><tr>not gloss</tr></quote><bibl>A</bibl></cit><sense n="a"><tr>matter</tr></sense></sense></entryFree></TEI>')
        out=Path(d)/"c.jsonl"
        r=extract(p,{"res"},out)
        rows=[json.loads(line) for line in out.read_text().splitlines()]
        assert r["counts"]["translation_candidate"]==2
        assert r["counts"]["citation_translation_candidate"]==1
        assert r["counts"]["sense_prose_candidate"]==2
        assert all("not gloss" not in x["source_text"] for x in rows if x["role"]=="sense_prose_candidate")
        assert r["counts"]["grammar_candidate"]==1
        assert r["counts"]["citation_candidate"]==1
        assert len({x["sense_locator"] for x in rows if x["role"]=="sense_prose_candidate"})==2
        assert all(x["review_status"]=="pending" for x in rows)
    print("Candidate extraction fixture PASS")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--output",type=Path)
    p.add_argument("--candidates",type=Path,default=Path("build/pilot-candidates.jsonl"))
    args=p.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.output: p.error("--output required")
    with Path(__file__).with_name("pilot100.csv").open() as f:
        keys={key(r["lemma"]) for r in csv.DictReader(f)}
    args.candidates.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        raw=Path(d)/"ls.xml"
        fetch(SOURCES["ls1"],raw)
        r=extract(raw,keys,args.candidates)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(r,indent=2)+"\n")
    print(json.dumps(r,indent=2))
if __name__=="__main__":
    main()
