#!/usr/bin/env python3
"""Stage two explicit exact lookup modes without modifying existing beta data."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import unicodedata

def plain(text):
    return "".join(ch for ch in unicodedata.normalize("NFD", text.lower())
                   if not unicodedata.category(ch).startswith("M")).replace("æ","ae").replace("œ","oe").strip()

def lat(text):
    return plain(text).replace("j", "i").replace("v", "u")

def bucket(key):
    h = 2166136261
    for b in key.encode("utf-8"):
        h = (h ^ b) * 16777619 & 0xFFFFFFFF
    return f"{h & 127:02x}"

def write(p, data):
    p.write_text(json.dumps(data, ensure_ascii=False, separators=(",",":"))+"\n")

def stage(dbpath, beta, assets, dest):
    if dest.exists():
        raise FileExistsError(dest)
    shutil.copytree(beta, dest)
    layer = dest/"perseus"
    layer.mkdir()
    with sqlite3.connect(dbpath.resolve().as_uri()+"?mode=ro", uri=True) as db:
        data = db.execute("""select e.id,e.lemma,e.search_key,x.xml_id,x.source_path,x.public_reference,
                             coalesce(t.text,'') from entry e join entry_traceback x on x.entry_id=e.id
                             left join sense s on s.entry_id=e.id left join sense_text t on t.sense_id=s.id
                             order by e.id,s.sort_order,s.id,t.id""")
        direct, inverse, entries = defaultdict(dict), defaultdict(dict), {}
        for eid, lemma, key, xmlid, path, url, gloss in data:
            row = entries.setdefault(eid, [lemma,[],xmlid,path,url])
            assert row[0] == lemma and row[2:] == [xmlid,path,url]
            direct[bucket(lat(key))].setdefault(lat(key), {})[eid] = row
            if gloss:
                if gloss not in row[1]:
                    row[1].append(gloss)
                k=plain(gloss)
                inverse[bucket(k)].setdefault(k, {})[eid] = [lemma,[gloss],xmlid,path,url]
        assert len(entries)==51596
    manifest = {"status":"local-preview-only","entries":len(entries),"files":{}}
    for prefix,src in (("la",direct),("it",inverse)):
        for name,rows in sorted(src.items()):
            filename=f"{prefix}-{name}.json"
            target=layer/filename
            write(target,{k:list(v.values()) for k,v in sorted(rows.items())})
            blob=target.read_bytes()
            manifest["files"][filename]={"bytes":len(blob),"sha256":hashlib.sha256(blob).hexdigest()}
    write(layer/"manifest.json",manifest)
    p=dest/"index.html"; h=p.read_text()
    h=h.replace('<script defer src="app.js"></script>', '<script defer src="perseus-preview.js"></script><script defer src="app.js"></script>')
    h=h.replace('</select><button type="submit">','<option value="pla">Perseus · lemma latino esatto (bozze)</option><option value="pit">Perseus · glossa italiana esatta (bozze)</option></select><button type="submit">')
    h=h.replace('LATINOITALIANO / B159 ONLINE','LATINOITALIANO / B161 · PROVA LOCALE')
    h=h.replace("Beta online separata: non include le traduzioni e le code di lavoro Perseus del database aggregato. Non è installabile offline e non è stata collaudata su un iPad fisico.",
                "Prova locale: Perseus è consultabile in due modalità separate e contiene traduzioni automatiche non revisionate. Non include le code di lavoro del database aggregato. Offline e iPad fisico non collaudati.")
    assert h.count("perseus-preview.js")==1 and h.count('value="pla"')==1
    p.write_text(h)
    p=dest/"app.js"; js=p.read_text()
    marker="  if(dir==='morph'&&!onlyNew){"
    assert js.count(marker)==1
    p.write_text(js.replace(marker,"  if(!onlyNew&&(dir==='pla'||dir==='pit')){await showPerseus(dir,word,key,()=>generation===current);return}\n"+marker))
    shutil.copyfile(assets,dest/"perseus-preview.js")
    print(json.dumps({"direct_keys":sum(map(len,direct.values())),"inverse_exact_keys":sum(map(len,inverse.values())),
                      "shards":len(manifest["files"]),
                      "largest_shard_bytes":max(x["bytes"] for x in manifest["files"].values())}))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("sqlite","beta","javascript","output"):
        p.add_argument(n,type=Path)
    a=p.parse_args()
    stage(a.sqlite,a.beta,a.javascript,a.output)
