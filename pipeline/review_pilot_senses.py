#!/usr/bin/env python3
"""Compare original editorial probes against pinned Calonghi OCR spans and WordNet.
Metrics only; no source payload, no automatic sense assignment or release.
"""
import argparse
from collections import Counter,defaultdict
import hashlib,json,re,sqlite3,tempfile,unicodedata,urllib.request
from pathlib import Path
import xml.etree.ElementTree as ET
from stage_lexical_sources import wordnet,key,ROOT
from audit_entry_spans import audit

def tokenize(s):
    return set(re.findall(r"[^\W\d_]+",unicodedata.normalize("NFC",s.casefold()),re.UNICODE))

def span_tokens(path,source,spans):
    wanted=defaultdict(list)
    for s in spans:
        for page in range(s["start"][2],s["next_start"][2]+1):
            wanted[page].append(s)
    result=defaultdict(set);count=0
    for _,page in ET.iterparse(path,events=("end",)):
        if page.tag!="OBJECT":continue
        if count in wanted:
            lines=list(page.iter("LINE"))
            for s in wanted[count]:
                start=s["start"][1] if count==s["start"][2] else 0
                end=s["next_start"][1] if count==s["next_start"][2] else len(lines)
                for line in lines[start:end]:
                    result[s["anchor"]].update(tokenize(" ".join(w.text or "" for w in line.findall("WORD"))))
        count+=1;page.clear()
    if count!=source["objects"]:raise ValueError("unexpected page count")
    return result

def validate(review,drafts):
    expected={(d,s["order"]) for d in review["identities"].values() for s in drafts[d]["senses"]}
    keys=[(r["draft_id"],r["order"]) for r in review["findings"]]
    if set(keys)!=expected or len(keys)!=len(expected):raise ValueError("incomplete or duplicate sense review")
    for r in review["findings"]:
        if r["decision"] not in {"retain_candidate","split_candidate"} or not r["terms"]:raise ValueError("invalid review")
    return len(keys)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--report",type=Path,required=True);args=p.parse_args()
    base=ROOT/"data/audit";review=json.loads((base/"pilot-sense-review.json").read_text())
    drafts={r["id"]:r for r in map(json.loads,(ROOT/"data/pilot/draft-v0.jsonl").read_text().splitlines())}
    total=validate(review,drafts)
    sources=json.loads((base/"calonghi-anchor-sample.json").read_text());spans=json.loads((base/"calonghi-entry-spans.json").read_text())
    tokens={};marker_checks=[]
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        for src in sorted({s["source"] for s in spans}):
            f=folder/(src+".xml")
            url=f"https://archive.org/download/{src}/{src}_djvu.xml"
            with urllib.request.urlopen(url,timeout=120) as r, f.open("wb") as w:
                while chunk:=r.read(1024*1024):w.write(chunk)
            with f.open("rb") as r:h=hashlib.file_digest(r,"sha256").hexdigest()
            if h!=sources[src]["sha256"]:raise ValueError("OCR snapshot changed")
            tokens[src]=span_tokens(f,sources[src],[s for s in spans if s["source"]==src])
        marker_checks=audit(spans,sources,folder)
        pilot={key(r["lemma"]) for r in drafts.values()}
        wn=wordnet(folder,pilot)
        with sqlite3.connect(":memory:") as q:
            for alias,name in [("lat","latinwordnet"),("ita","multiwordnet-it")]:
                q.execute("ATTACH DATABASE ? AS "+alias,((folder/(name+".sqlite")).resolve().as_uri()+"?mode=ro",))
            q.execute("PRAGMA query_only=ON")
            # Query words at lemma level only; do not map concepts to homonyms or senses.
            by_key={}
            coverage=set()
            for k in pilot:
                words={r[0] for r in q.execute("SELECT DISTINCT i.word FROM lat.lemma_synset l JOIN ita.italian_word i USING(synset) WHERE l.normalized_key=? AND l.phrase='N'",(k,))}
                if words:coverage.add(k)
                by_key[k]=set().union(*(tokenize(w.replace("_"," ")) for w in words))
            anchors={d:a for a,d in review["identities"].items()}
            results=[]
            for r in review["findings"]:
                d=r["draft_id"];probe=set().union(*(tokenize(w) for w in r["terms"]))
                hits={src:len(probe & ss[anchors[d]]) for src,ss in tokens.items()}
                lemma=key(drafts[d]["lemma"])
                results.append({"draft_id":d,"order":r["order"],"decision":r["decision"],
                    "ocr_probe_hits_by_edition":hits,
                    "wordnet_lemma_probe_count":len(probe & by_key[lemma]),
                    "reference_status":r.get("reference",{}).get("status","pending"),
                    "status":"pending_independent_review"})
        report={"reviewed_as_candidates":total,"decisions":dict(Counter(r["decision"] for r in results)),
                "proposed_omissions":len(review["omissions"]),
                "historical_spans":len(marker_checks),
                "ocr_evidence_markers_matched":sum(e["ocr_marker_match"] for r in marker_checks for e in r["evidence"]),
                "senses_with_ocr_probe_in_both_editions":sum(all(n>0 for n in r["ocr_probe_hits_by_edition"].values()) for r in results),
                "senses_with_ocr_probe_in_either_edition":sum(any(n>0 for n in r["ocr_probe_hits_by_edition"].values()) for r in results),
                "senses_with_wordnet_lemma_probe":sum(r["wordnet_lemma_probe_count"]>0 for r in results),
                "pilot_with_wordnet_candidates":len(coverage),"pilot_total":len(pilot),
                "results":results,"validated_senses":0,
                "limitations":["Exact lexical overlap is not semantic evidence; a miss may reflect inflection, OCR or wording. OCR spans may include headings and reading-order errors.",
                 "WordNet candidates are at lemma level, never homonym assignments. No joint persistent index or source text is exported.",
                 "Classical reference statuses are editorial observations, not automated verification of edition or independent review."]}
    args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k!="results"},ensure_ascii=False))
if __name__=="__main__":main()
