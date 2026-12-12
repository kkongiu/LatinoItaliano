#!/usr/bin/env python3
"""Check exact Latin phrase probes against pinned TEI entries, metrics only."""
import argparse,json,re,tempfile
from pathlib import Path
import xml.etree.ElementTree as ET
from collections import defaultdict,Counter
from audit_tei_ocr import fetch,metadata,SOURCES,tag
from import_tei import key
from build_editorial_v1 import ROOT
def tokens(s):
    return [key(x) for x in re.findall(r"[^\W\d_]+",s,re.UNICODE)]
def contains(hay,needle):
    return bool(needle) and any(hay[i:i+len(needle)]==needle for i in range(len(hay)-len(needle)+1))
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--delta",type=Path,default=ROOT/"data/pilot/editorial-delta-v2.json")
    p.add_argument("--previous",type=Path,default=ROOT/"data/pilot/editorial-delta-v1.json")
    args=p.parse_args()
    delta=json.loads(args.delta.read_text())
    base=json.loads(args.previous.read_text())
    old={e["draft_id"] for e in base["edits"]}
    probes=defaultdict(list)
    skipped=0
    for e in delta["edits"]:
        if e["draft_id"] in old:continue
        for c in e["constructions"]:
            s=c["latin"]
            if "+" in s or "..." in s or "/" in s:skipped+=1;continue
            probes[key(e["lemma"])].append((e["draft_id"],s,tokens(s)))
    targets={key(json.loads(l)["lemma"]) for l in (ROOT/"data/pilot/draft-v0.jsonl").read_text().splitlines() if l.strip()}
    hits=set();entries=Counter();citations=Counter();seen=set()
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"ls.xml";fetch(SOURCES["ls1"],path)
        assert metadata(path)["sha256"]=="421782f2b444f2705077745e7b0455314bb0ebaee3d66acf0110f88e4b5a121c"
        for _,e in ET.iterparse(path,events=("end",)):
            if tag(e) not in ("entry","entryFree"):continue
            k=key(re.sub(r"\d+$","",e.get("key","")))
            if k in targets:
                seen.add(k);entries[k]+=1
            if k in probes:
                # Match within a quote, never across boundaries, not across unrelated headwords.
                for q in e.iter():
                    if tag(q)!="quote":continue
                    t=tokens("".join(q.itertext()));citations[k]+=1
                    for ident,s,probe in probes[k]:
                        if contains(t,probe):hits.add((ident,s))
            e.clear()
    total=sum(map(len,probes.values()))
    print(json.dumps({"pilot_lemma_keys":len(targets),"pilot_with_tei_entry":len(seen),"tei_entries":sum(entries.values()),
        "exact_phrase_probes":total,"exact_quote_matches":len(hits),"abstract_constructions_excluded":skipped,
        "probes_by_entry":len(probes),"quote_nodes_examined":sum(citations.values()),
        "matched_original_probes":[{"draft_id":i,"probe":s} for i,s in sorted(hits)],
        "status":"diagnostic only; no source text or semantic validation; misses may be inflection or source encoding"},ensure_ascii=False))
if __name__=="__main__":main()
