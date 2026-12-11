#!/usr/bin/env python3
"""Audit original TEI and OCR without redistributing source text."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import tempfile
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET

BASE = "https://raw.githubusercontent.com/PerseusDL/lexica/master/CTS_XML_TEI/perseus/pdllex/lat/ls/"
SOURCES = {"ls1": BASE+"lat.ls.perseus-eng1.xml",
           "calonghi": "https://archive.org/download/dizionariolatino02geor/dizionariolatino02geor_djvu.txt"}
PILOT = "res ago fero ratio cum ut peto virtus mos ius".split()

def normalize(text):
    return "".join(c for c in unicodedata.normalize("NFD", text.casefold())
                   if unicodedata.category(c) != "Mn").strip()

def tag(e):
    return e.tag.rsplit("}", 1)[-1]

def fetch(url, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        return
    temp = target.with_suffix(".part")
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "LatinoItaliano-source-audit/0.2"})
        with urllib.request.urlopen(req, timeout=90) as r, temp.open("wb") as w:
            if "text/html" in r.headers.get("Content-Type",""):
                raise ValueError("Unexpected HTML")
            for chunk in iter(lambda:r.read(1024*1024), b""):
                w.write(chunk)
        temp.replace(target)
    finally:
        temp.unlink(missing_ok=True)

def metadata(path):
    with path.open("rb") as f:
        h = hashlib.file_digest(f, "sha256").hexdigest()
    return {"bytes":path.stat().st_size,"sha256":h}

def audit_tei(path):
    counts, lemmas = Counter(), set()
    pilot = {p:Counter() for p in PILOT}
    for _, e in ET.iterparse(path, events=("end",)):
        if tag(e) not in ("entry","entryFree"):
            continue
        counts["entries"] += 1
        key = e.get("key","")
        orth = next(("".join(x.itertext()).strip() for x in e.iter() if tag(x)=="orth"), "")
        # Keep digit suffixes in source identifiers; strip only for exploratory matching.
        candidate = normalize(re.sub(r"\d+$", "", key or orth))
        if candidate:
            lemmas.add(candidate)
        else:
            counts["entries_without_headword"] += 1
        c = Counter(tag(x) for x in e.iter())
        counts.update({k:c[k] for k in ("sense","cit","quote","bibl","gramGrp","orth","usg")})
        if candidate in pilot:
            pilot[candidate].update({"entries":1,"sense":c["sense"],"cit":c["cit"],"bibl":c["bibl"]})
        e.clear()
    if not counts["entries"]:
        raise ValueError("No TEI entries")
    return {**metadata(path),"counts":dict(counts),"normalized_headword_candidates":len(lemmas),
            "pilot":{p:dict(v) for p,v in pilot.items()},
            "limitations":["TEI sense elements are not necessarily independent translations.",
                           "Headword normalization is exploratory and may merge homographs.",
                           "No validation of citations or Italian translations."]}

def audit_ocr(path):
    text = path.read_text(encoding="utf-8-sig")
    lines = text.splitlines()
    words = re.findall(r"[^\W\d_]+", text, re.UNICODE)
    counts = Counter(normalize(w) for w in words)
    return {**metadata(path),"lines":len(lines),"alphabetic_tokens":len(words),
            "replacement_characters":text.count("\ufffd"),
            "form_feeds":text.count("\f"),
            "lines_ending_hyphen":sum(l.rstrip().endswith("-") for l in lines),
            "pilot_token_occurrences":{p:counts[p] for p in PILOT},
            "limitations":["OCR token occurrences are not lemma counts.",
                           "No accuracy estimate without manually transcribed page samples.",
                           "Column ordering and word boundaries must be validated against scans."]}

def self_test():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d)/"a.xml"
        p.write_text('<TEI xmlns="http://www.tei-c.org/ns/1.0"><text><entryFree key="rēs1"><sense><cit><quote>x</quote><bibl>y</bibl></cit></sense></entryFree><entry key="res2"><sense/></entry></text></TEI>')
        r = audit_tei(p)
        assert r["counts"]["entries"] == 2 and r["counts"]["sense"] == 2
        assert r["pilot"]["res"]["entries"] == 2
        p = Path(d)/"a.txt"
        p.write_text("Rēs res\npar-\nola\n",encoding="utf8")
        r = audit_ocr(p)
        assert r["pilot_token_occurrences"]["res"] == 2 and r["lines_ending_hyphen"] == 1
    print("Synthetic TEI/OCR tests PASS")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test",action="store_true")
    parser.add_argument("--source",choices=SOURCES)
    parser.add_argument("--raw",type=Path,default=Path("raw"))
    parser.add_argument("--output",type=Path)
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.source or not args.output:
        parser.error("--source and --output required")
    path = args.raw/(args.source+(".xml" if args.source=="ls1" else ".txt"))
    fetch(SOURCES[args.source],path)
    result = (audit_tei if args.source=="ls1" else audit_ocr)(path)
    result["url"] = SOURCES[args.source]
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
