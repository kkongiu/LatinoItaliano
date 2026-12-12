#!/usr/bin/env python3
"""Verify ancient excerpts against a pinned witness and exact structural locus."""
import json,re,tempfile,xml.etree.ElementTree as ET
from pathlib import Path
from build_editorial_v1 import ROOT
from benchmark_b01 import PREFIX,git_blob
from audit_tei_ocr import fetch,tag
from import_tei import key
FILE=ROOT/"data/expansion/b067-classical-examples.json"
def words(s):return [key(x) for x in re.findall(r"[^\W\d_]+",s)]
def plain(node):
    yield node.text or ""
    for c in node:
        if tag(c) not in {"note","head","bibl","fw","label","milestone","pb"}:yield from plain(c)
        yield c.tail or ""
def divs(node,level,n):
    matches=[x for x in node.iter() if tag(x)=="div" and x.get("subtype")==level and x.get("n")==n]
    if len(matches)!=1:raise ValueError((level,n,len(matches)))
    return matches[0]
def passage(root,src,locus):
    nums=locus.split(".");body=next(x for x in root.iter() if tag(x)=="body")
    for level,n in zip(src["levels"],nums):body=divs(body,level,n)
    if src["kind"]=="div":return "".join(plain(body))
    if src["kind"]=="line":
        lines=[x for x in body.iter() if tag(x)=="l" and x.get("n")==nums[-1]]
        if len(lines)!=1:raise ValueError(locus)
        return "".join(plain(lines[0]))
    parts={};active=None
    for p in body.iter():
        if tag(p)!="p":continue
        for c in p:
            if tag(c)=="milestone" and c.get("unit")=="section":
                active=c.get("n");parts[active]=[]
            if active is not None:
                if tag(c) not in {"milestone","pb","note","head"}:parts[active].extend(plain(c))
                parts[active].append(c.tail or "")
    return "".join(parts[nums[-1]])
def verify():
    data=json.loads(FILE.read_text());n=0
    with tempfile.TemporaryDirectory() as d:
        roots={}
        for k,src in data["sources"].items():
            p=Path(d)/(k+".xml");fetch(PREFIX+src["path"],p)
            if git_blob(p.read_bytes())!=src["sha"]:raise ValueError("witness changed: "+k)
            roots[k]=ET.parse(p).getroot()
        for e in data["examples"]:
            w=words(passage(roots[e["source"]],data["sources"][e["source"]],e["locus"]));q=words(e["latin"])
            assert key(e["surface"]) in q and any(w[i:i+len(q)]==q for i in range(len(w)-len(q)+1)),e
            n+=1
    return {"verified_text_locus_associations":n,"independently_reviewed_meanings":0}
if __name__=="__main__":print(json.dumps(verify()))
