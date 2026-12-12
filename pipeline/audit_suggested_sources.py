#!/usr/bin/env python3
"""Measure the three suggested sources. Metrics only; never execute SQL dumps."""
import csv, hashlib, json, re, unicodedata, urllib.request
from collections import Counter, defaultdict
from pathlib import Path

SOURCES={
 "lwn":("gfranzini/latinwordnet","8afef279f5535a7b147ade8570631d3b8d78228d"),
 "ww":("blagae/whitakers_words","7e92275f28998c68926a90c928e48ef69016ca39"),
 "lemlat":("CIRCSE/LEMLAT3","e8328948fb4b9b73b625aeda3639137c5e49a1ff")
}
manifest={}
def get(src,path):
    repo,sha=SOURCES[src]
    url=f"https://raw.githubusercontent.com/{repo}/{sha}/{path}"
    with urllib.request.urlopen(url,timeout=90) as r: b=r.read()
    manifest[src+":"+path]={"url":url,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
    return b.decode("utf-8-sig")

def key(s):
    return "".join(c for c in unicodedata.normalize("NFD",s.casefold()) if not unicodedata.combining(c)).replace("j","i").replace("v","u").strip()

# Single-row INSERTs, MySQL quoting; no evaluation or execution of downloaded SQL.
FIELD=re.compile(r"""(?:'((?:''|\\.|[^'\\])*)'|"((?:""|\\.|[^"\\])*)"|(NULL))\s*(,|$)""",re.I)
def rows(data,table):
    prefix=f"INSERT INTO {table} VALUES ("
    for line in data.splitlines():
        if not line.startswith(prefix):continue
        if not line.endswith(");"):raise ValueError("unexpected row ending")
        s=line[len(prefix):-2]; vals=[];pos=0
        while pos<len(s):
            m=FIELD.match(s,pos)
            if not m:raise ValueError(f"{table}: unsupported literal at offset {pos}")
            a,b,n,_=m.groups()
            v=a if a is not None else b
            if v is not None:
                v=v.replace("''","'") if a is not None else v.replace('""','"')
                v=re.sub(r"\\(.)",lambda z:z.group(1),v)
            vals.append(v);pos=m.end()
        if len(vals)!=4:raise ValueError(f"{table}: expected four fields")
        yield vals

def main():
    pilot={key(r["lemma"]) for r in csv.DictReader(open("pipeline/pilot100.csv",encoding="utf-8"))}
    lat=list(rows(get("lwn","latinwordnet/db/latin/latin_lemma.sql"),"latin_lemma"))
    it=list(rows(get("lwn","latinwordnet/db/italian/italian_synset.sql"),"italian_synset"))
    assert lat and it
    italian={i:{w for w in (words or "").split() if w not in {"GAP!","PSEUDOGAP!"}} for i,words,phrases,gloss in it}
    latin=defaultdict(set); aligned=defaultdict(set); concept_pairs=set(); gloss_pairs=set()
    for i,pos,lemma,phrase in lat:
        k=key(lemma)
        if phrase!="N":continue
        latin[k].add(i)
        if italian.get(i):
            aligned[k].add(i);concept_pairs.add((k,i))
            gloss_pairs.update((k,w) for w in italian[i])
    ww=get("ww","whitakers_words/data/DICTLINE.GEN")
    inf=get("ww","whitakers_words/data/INFLECTS.LAT")
    uniq=get("ww","whitakers_words/data/UNIQUES.LAT")
    addons=get("ww","whitakers_words/data/ADDONS.LAT")
    lemlat=get("lemlat","lemlat_db.sql")
    tables=re.findall(r"^CREATE TABLE \x60([^\x60]+)\x60",lemlat,re.M)
    inserts=Counter(re.findall(r"^INSERT INTO \x60([^\x60]+)\x60",lemlat,re.M))
    report={"wordnet":{"latin_rows":len(lat),"italian_synset_rows":len(it),"normalized_latin_nonphrase_keys":len(latin),"keys_with_italian_words":len(aligned),"distinct_lemma_synset_links":len(concept_pairs),"distinct_lemma_italian_word_candidates":len(gloss_pairs),"pilot_latin_keys":len(pilot&latin.keys()),"pilot_italian_keys":len(pilot&aligned.keys()),"pilot_missing_italian":sorted(pilot-aligned.keys()),"pilot_total":len(pilot)},
      "whitaker":{"dictionary_nonblank_lines":sum(bool(l.strip()) for l in ww.splitlines()),"inflection_nonblank_lines":sum(bool(l.strip()) for l in inf.splitlines()),"unique_nonblank_lines":sum(bool(l.strip()) for l in uniq.splitlines()),"addon_nonblank_lines":sum(bool(l.strip()) for l in addons.splitlines())},
      "lemlat":{"tables":tables,"insert_statements":dict(inserts),"note":"Statement counts, not row or lemma counts; SQL dump not executed."},"sources":manifest,"status":"audit_only; no imported or validated meanings; no raw data exported"}
    print(json.dumps(report,ensure_ascii=False))
if __name__=="__main__":main()
