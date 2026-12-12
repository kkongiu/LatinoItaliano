#!/usr/bin/env python3
"""B05.1: original-draft locator census; historical OCR lines are not verified entries."""
import argparse,json,re,tempfile,sqlite3
from pathlib import Path
from contextlib import closing
from collections import Counter,defaultdict
import xml.etree.ElementTree as ET
from build_b043 import build
from build_editorial_v1 import ROOT
from build_sense_review_packets import tasks,LS_SHA
from build_c08_review import source_index,digest
from build_c09_c14 import entries,italian_index,diagnose
from audit_tei_ocr import metadata,fetch,SOURCES
from audit_kaikki import acquire
from build_c15_c20 import KA_SHA
from import_tei import key
DEFS=ROOT/"data/audit/calonghi-anchor-sample.json"
MARKER=re.compile(r"(?<!\w)(?:m|f|n|agg|avv|prep|cong|pron|part|inter|indecl|num|sost|trans|intr|dep)\s*\.",re.I)
def candidate(words,keys):
    if not words:return None
    i=0
    if re.fullmatch(r"\d{1,2}[.)]?",words[0]):i=1
    if i>=len(words):return None
    word=words[i];m=re.fullmatch(r"([^\W\d_]+)([,;:.]?)",word)
    if not m:return None
    k=key(m.group(1))
    if k not in keys:return None
    tail=" ".join(words[i+1:i+9])
    # Line starts are only a weak signal. No reconstruction of entry boundaries.
    comma=m.group(2)=="," or tail.startswith(",")
    grammar=bool(MARKER.search(tail))
    if not(comma or grammar):return None
    return k,2*comma+3*grammar
def scan(path,definition,keys):
    if metadata(path)["sha256"]!=definition["sha256"]:raise ValueError("OCR snapshot changed")
    out=defaultdict(list);pages=0
    for _,obj in ET.iterparse(path,events=("end",)):
        if obj.tag!="OBJECT":continue
        leaf=next((x.get("value","") for x in obj.findall("PARAM") if x.get("name")=="PAGE"),"")
        for i,line in enumerate(obj.iter("LINE")):
            words=[(w.text or "").strip() for w in line.findall("WORD") if (w.text or "").strip()]
            hit=candidate(words,keys)
            if hit:
                k,score=hit
                out[k].append({"scan":pages,"line":i,"leaf":leaf,"score":score})
        pages+=1;obj.clear()
    if pages!=definition["objects"]:raise ValueError("unexpected page count")
    return dict(out)
def main():
    p=argparse.ArgumentParser();p.add_argument("--report",type=Path,required=True);a=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp);db=folder/"demo.sqlite";build(db)
        with closing(sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True)) as conn:
            ts=tasks(conn);keys={t["search_key"] for t in ts.values()}
            assert not conn.execute("SELECT count(*) FROM sense_source").fetchone()[0]
        ls=folder/"ls.xml";ka=folder/"kaikki.jsonl";fetch(SOURCES["ls1"],ls);acquire(ka)
        if metadata(ka)["sha256"]!=KA_SHA:raise ValueError("Kaikki snapshot changed")
        idx=source_index(ls,keys,LS_SHA);heads=entries(ls);it=italian_index(ka,keys)
        lexical,details=diagnose(ts,idx,heads,it)
        editions={};locators={}
        for name,definition in json.loads(DEFS.read_text()).items():
            if definition["direction"]!="la-it":continue
            xml=folder/(name+".xml");fetch(f"https://archive.org/download/{name}/{name}_djvu.xml",xml)
            found=scan(xml,definition,keys);locators[name]=found
            editions[name]={"sha256":definition["sha256"],"keys_with_candidate":len(found),
                "candidate_lines":sum(map(len,found.values())),"keys_with_comma_and_marker":sum(any(x["score"]==5 for x in rows) for rows in found.values())}
        common=set.intersection(*(set(x) for x in locators.values()))
        union=set.union(*(set(x) for x in locators.values()))
        # Keep locator inventory temporary. Group by draft identity; no automatic sense alignment.
        groups=defaultdict(set)
        for t in ts.values():groups[t["search_key"]].add(t["draft_id"])
        packets=[]
        for t in ts.values():
            k=t["search_key"];packets.append({"task_id":t["task_id"],"fingerprint":t["fingerprint"],"historical_candidates":{e:locators[e].get(k,[]) for e in locators},"ls_candidates":idx.get(k,[]),"requires_identity_disambiguation":len(groups[k])>1,"status":"pending_independent_review"})
        report={"keys":len(keys),"senses":len(ts),"historical_editions":editions,"historical_any_edition":len(union),"historical_both_editions":len(common),
           "historical_tasks_with_candidates":sum(t["search_key"] in union for t in ts.values()),
           "ambiguous_identity_keys":sum(len(v)>1 for v in groups.values()),"ls_keys_with_sense_locator":len(idx),
           "lexical_diagnostics":lexical,"packet_sha256":digest(packets),"verified_senses":0,
           "limitations":["OCR line-start heuristic, not verified headword or entry boundaries. Both editions may repeat OCR errors.","Exact Italian gloss overlap is not sense equivalence.","No page image review, no independent assessment, no source text redistributed."]}
    a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
