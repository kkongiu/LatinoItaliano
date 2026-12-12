#!/usr/bin/env python3
"""Local inventory and coverage-led editorial planning, no external lexicon imports."""
import argparse,collections,concurrent.futures,hashlib,json,sqlite3,tempfile,re,xml.etree.ElementTree as ET
from pathlib import Path
from import_tei import key
from benchmark_b01 import PREFIX,git_blob
from benchmark_lookup import WORD
from audit_tei_ocr import fetch,tag
from build_b041_b042 import splits
from build_editorial_v1 import ROOT

SPECS=("b01-biennio-proxy.json","b061-new-proxy.json","b069-new-proxy.json")
SKIP={"note","bibl","head","fw","speaker","stage","label","app","rdg","del"}
BOUND={"p","div","ab","s","l","lg","w","item","list","milestone","lb","pb","cb","sp","quote"}
ROMAN=re.compile(r"^[ivxlcdm]+$")
# These are hypotheses only. Never count them as a recognized form or a new lemma.
ENDINGS=("arum","orum","ibus","ium","arum","erunt","isset","untur","antur","ebat","abat","it","is","ae","am","as","es","em","um","os","us","a","i","o","e","s")
NOM=("","a","us","um","is","es","er","or","o","io","eo","e","x")
def latin_tokens(path,limit):
    root=ET.parse(path).getroot()
    body=next((x for x in root.iter() if tag(x)=="body"),None)
    if body is None:raise ValueError("No body")
    def pieces(node):
        kind=tag(node)
        if kind in SKIP:return
        boundary=kind in BOUND and not (kind=="lb" and node.get("break")=="no")
        if boundary:yield " "
        if kind=="choice":
            options=list(node)
            selected=next((x for name in ("reg","corr","expan","orig","sic","abbr") for x in options if tag(x)==name),None)
            if selected is not None:yield from pieces(selected)
        else:
            if node.text:yield node.text
            for child in node:
                yield from pieces(child)
                if child.tail:yield child.tail
        if boundary:yield " "
    n=0
    for m in WORD.finditer("".join(pieces(body))):
        k=key(m.group())
        if k:
            yield k;n+=1
            if n>=limit:return
def snapshot_specs():
    records={}
    for name in SPECS:
        spec=json.loads((ROOT/"data/audit"/name).read_text())
        for s in spec["sources"]:
            path=s["path"]
            if path in records:
                assert records[path]["git_blob_sha1"]==s["git_blob_sha1"]
            else:records[path]=s
    return list(records.values())
def acquire(s,folder,limit):
    dest=folder/(hashlib.sha256(s["path"].encode()).hexdigest()+".xml")
    fetch(PREFIX+s["path"],dest)
    if git_blob(dest.read_bytes())!=s["git_blob_sha1"]:raise ValueError("Changed development corpus: "+s["id"])
    return s["id"],list(latin_tokens(dest,limit)),s["git_blob_sha1"]
def inventory(db):
    heads={};identities=[]
    for ident,eid,lemma,k,pos,paradigm in db.execute("""SELECT d.draft_id,e.id,e.lemma,e.search_key,e.pos,e.paradigm
          FROM entry e JOIN draft_identity d ON d.entry_id=e.id ORDER BY e.id"""):
        row={"id":ident,"entry_id":eid,"lemma":lemma,"key":k,"pos":pos,"paradigm":paradigm}
        heads.setdefault(k,[]).append(ident);identities.append(row)
    return heads,identities
def possible_existing(token,heads):
    found=set()
    for ending in ENDINGS:
        if not token.endswith(ending):continue
        stem=token[:-len(ending)]
        if len(stem)<3:continue
        for suff in NOM:
            k=stem+suff
            if k in heads:found.add(k)
    return sorted(found)[:12]
def plan(groups,heads,forms):
    known=set(heads)|set(forms)
    total=collections.Counter()
    missing=collections.Counter()
    distribution=collections.defaultdict(set)
    per_work={}
    for work,words in groups.items():
        local=collections.Counter()
        for word in words:
            local["tokens"]+=1
            if word in known:local["exact"]+=1;continue
            if splits(word,known):local["enclitic_candidate"]+=1;continue
            local["unrecognized"]+=1
            missing[word]+=1;distribution[word].add(work)
        total.update(local);per_work[work]=dict(local)
    rows=[]
    for word,count in sorted(missing.items(),key=lambda x:(-x[1],-len(distribution[x[0]]),x[0])):
        hints=possible_existing(word,heads)
        if len(word)<=2 or ROMAN.fullmatch(word):
            route="check_abbreviation_or_numeral"
        elif hints:route="check_existing_morphology"
        else:route="identify_lemma_or_variant"
        rows.append({"surface":word,"occurrences":count,"works":len(distribution[word]),"route":route,"existing_lemma_hypotheses":hints,"state":"unreviewed"})
    n=total["tokens"]
    return {"tokens":n,"exact":total["exact"],"enclitic_candidates":total["enclitic_candidate"],"unrecognized":total["unrecognized"],
      "exact_pct":round(total["exact"]*100/n,2) if n else None,"exact_plus_enclitic_pct":round((total["exact"]+total["enclitic_candidate"])*100/n,2) if n else None,
      "missing_distinct":len(rows),"routes":dict(collections.Counter(x["route"] for x in rows)),"works":per_work,"queue":rows}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--db",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--development-corpus",action="store_true")
    p.add_argument("--limit-per-work",type=int,default=12000)
    p.add_argument("--workers",type=int,default=4)
    a=p.parse_args()
    if not 1<=a.workers<=8 or a.limit_per_work<1:p.error("invalid limits")
    a.out.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(a.db.resolve().as_uri()+"?mode=ro",uri=True) as db:
        heads,rows=inventory(db)
        forms={x[0] for x in db.execute("SELECT DISTINCT search_key FROM form")}
        assert db.execute("SELECT count(*) FROM source_document").fetchone()==(0,)
    with (a.out/"inventory.jsonl").open("w") as out:
        for row in rows:out.write(json.dumps(row,ensure_ascii=False)+"\n")
    report={"keys":len(heads),"identities":len(rows),"distinct_forms":len(forms),"status":"EDITORIAL_PLANNING_ONLY","source_definitions_imported":0}
    if a.development_corpus:
        with tempfile.TemporaryDirectory() as temp:
            with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool:
                acquired=list(pool.map(lambda s:acquire(s,Path(temp),a.limit_per_work),snapshot_specs()))
        groups={name:ws for name,ws,_ in acquired}
        result=plan(groups,heads,forms)
        queue=result.pop("queue")
        result["priority_top40"]=queue[:40]
        # Work only from normalized missing forms and hypotheses; no text excerpts or dictionary definitions.
        # The internal CI artifact is not a distributable dictionary.
        (a.out/"queue.json").write_text(json.dumps(queue,ensure_ascii=False,indent=2)+"\n")
        report.update({"development":result,"snapshots":{name:h for name,_,h in acquired},"tokenizer":"tei-boundaries-v2","not_comparable_to_frozen_b069":True,"limitations":["Surface coverage, not contextual correctness.","No external source entries added.","Hypotheses require human linguistic review."]})
    (a.out/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
