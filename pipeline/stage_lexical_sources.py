#!/usr/bin/env python3
"""L06/L08 source-isolated staging. No release export or execution of downloaded SQL."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import shutil
import tempfile
import unicodedata
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
SOURCES={
 "latinwordnet":("gfranzini/latinwordnet","8afef279f5535a7b147ade8570631d3b8d78228d","CC-BY-SA-4.0"),
 "multiwordnet-it":("gfranzini/latinwordnet","8afef279f5535a7b147ade8570631d3b8d78228d","CC-BY-3.0"),
 "whitaker-data":("blagae/whitakers_words","7e92275f28998c68926a90c928e48ef69016ca39","LicenseRef-Whitaker"),
 "lemlat":("CIRCSE/LEMLAT3","e8328948fb4b9b73b625aeda3639137c5e49a1ff","CC-BY-NC-SA-4.0")
}
EXPECTED={
 "latinwordnet/db/latin/latin_lemma.sql":"8bb233724b9e3ec6b62d68ce942bd94521f965ae46fdc5adf4232c3cbff21a5d",
 "latinwordnet/db/italian/italian_synset.sql":"e60954e5d1c747fa6a33a7788a8f5978007d52a23fdb7d5415ee2058dc4bbe05",
 "whitakers_words/data/DICTLINE.GEN":"7091375858c061f3f33c53222f8fba27089805d28963072a54d24d472bee9d94",
 "whitakers_words/data/INFLECTS.LAT":"24bd9816e767e40911bf3d0cccdd16d68d74716ab0a02022427252fbb66b7b3f",
 "whitakers_words/data/UNIQUES.LAT":"bdbf601836c54086f2f9520d28dc137e3d9c8596a1df7cbc8434a3e596936539",
 "whitakers_words/data/ADDONS.LAT":"71324c5ef2050b0bd6c9c8ab3f5de4cd65d166e20ba3558f8733c847e4fe53b1",
 "lemlat_db.sql":"44e943a5d317f28c4ab1f1c56dccf2c5122738bd27041f9438b30a8f5994ace1"
}
def key(s):
    return "".join(c for c in unicodedata.normalize("NFD",s.casefold()) if not unicodedata.combining(c)).replace("j","i").replace("v","u").strip()

def fetch(db,source,path):
    repo,revision,license=SOURCES[source]
    url=f"https://raw.githubusercontent.com/{repo}/{revision}/{path}"
    with urllib.request.urlopen(url,timeout=90) as r:b=r.read()
    h=hashlib.sha256(b).hexdigest()
    if h!=EXPECTED[path]:raise ValueError("Unexpected source snapshot: "+path)
    db.execute("INSERT INTO source_snapshot VALUES(?,?,?,?,?,?, 'pending')",(path,source,url,revision,h,license))
    return b.decode("utf-8-sig")

def open_stage(folder,source):
    p=folder/(source+".sqlite")
    if p.exists():raise FileExistsError(p)
    db=sqlite3.connect(p)
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript("""CREATE TABLE source_snapshot(path TEXT PRIMARY KEY, source_key TEXT NOT NULL, url TEXT NOT NULL,
      revision TEXT NOT NULL, sha256 TEXT NOT NULL, license TEXT NOT NULL, status TEXT CHECK(status='pending'));
    CREATE TABLE build_metadata(key TEXT PRIMARY KEY,value TEXT NOT NULL);
    INSERT INTO build_metadata VALUES('release_status','SOURCE_STAGING_ONLY');""")
    return p,db

# Strict literal parser for the known pinned MySQL INSERT formats. No eval/executescript on remote data.
TOKEN=re.compile(r"""(?:'((?:''|\\.|[^'\\])*)'|"((?:""|\\.|[^"\\])*)"|(NULL)|(-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?))""",re.I)
ESC={"0":"\0","b":"\b","n":"\n","r":"\r","t":"\t","Z":"\x1a"}
def tuples(s):
    pos=0
    def ws(i):
        while i<len(s) and s[i].isspace():i+=1
        return i
    while True:
        pos=ws(pos)
        if pos>=len(s) or s[pos]!="(":raise ValueError("expected SQL tuple")
        pos+=1;out=[]
        while True:
            pos=ws(pos);m=TOKEN.match(s,pos)
            if not m:raise ValueError("unsupported SQL value at offset "+str(pos))
            a,b,n,num=m.groups()
            v=a if a is not None else b
            if v is not None:
                v=v.replace("''","'") if a is not None else v.replace('""','"')
                v=re.sub(r"\\(.)",lambda z:ESC.get(z.group(1),z.group(1)),v)
            elif num is not None:v=num
            out.append(v);pos=ws(m.end())
            if pos<len(s) and s[pos]==",":pos+=1;continue
            if pos>=len(s) or s[pos]!=")":raise ValueError("invalid tuple end")
            pos+=1;break
        yield out
        pos=ws(pos)
        if pos==len(s):break
        if s[pos]!=",":raise ValueError("invalid multi-row separator")
        pos+=1

def inserts(data,table,arity):
    prefixes=(f"INSERT INTO {table} VALUES (",f"INSERT INTO \x60{table}\x60 VALUES (")
    for line in data.splitlines():
        prefix=next((x for x in prefixes if line.startswith(x)),None)
        if prefix is None:continue
        if not line.endswith(";"):raise ValueError("unsupported INSERT terminator")
        for r in tuples(line[len(prefix)-1:-1]):
            if len(r)!=arity:raise ValueError("invalid column count: "+table)
            yield r

def close_stage(p,db):
    db.commit()
    assert db.execute("PRAGMA integrity_check").fetchall()==[("ok",)]
    assert not db.execute("PRAGMA foreign_key_check").fetchall()
    assert db.execute("SELECT value FROM build_metadata WHERE key='release_status'").fetchone()==("SOURCE_STAGING_ONLY",)
    db.close()
    return {"bytes":p.stat().st_size,"integrity":"ok","release_status":"SOURCE_STAGING_ONLY"}

def wordnet(folder,pilot):
    lp,l=open_stage(folder,"latinwordnet")
    ip,i=open_stage(folder,"multiwordnet-it")
    lat=fetch(l,"latinwordnet","latinwordnet/db/latin/latin_lemma.sql")
    it=fetch(i,"multiwordnet-it","latinwordnet/db/italian/italian_synset.sql")
    l.executescript("""CREATE TABLE lemma_synset(row_id INTEGER PRIMARY KEY, synset TEXT NOT NULL,pos TEXT NOT NULL,
      lemma_original TEXT NOT NULL, phrase TEXT NOT NULL, normalized_key TEXT NOT NULL,
      UNIQUE(synset,lemma_original,phrase));
    CREATE INDEX lemma_lookup ON lemma_synset(normalized_key,pos);
    CREATE INDEX synset_lookup ON lemma_synset(synset);""")
    l.executemany("INSERT INTO lemma_synset VALUES(?,?,?,?,?,?)",
        ((n,s,p,w,f,key(w)) for n,(s,p,w,f) in enumerate(inserts(lat,"latin_lemma",4),1)))
    i.executescript("""CREATE TABLE italian_synset(synset TEXT PRIMARY KEY,words TEXT,phrases TEXT,gloss TEXT);
    CREATE TABLE italian_word(synset TEXT REFERENCES italian_synset(synset),word TEXT NOT NULL,PRIMARY KEY(synset,word));
    CREATE INDEX reverse_word ON italian_word(word);""")
    i.executemany("INSERT INTO italian_synset VALUES(?,?,?,?)",inserts(it,"italian_synset",4))
    i.executemany("INSERT INTO italian_word VALUES(?,?)",((s,w) for s,words in i.execute("SELECT synset,words FROM italian_synset")
        for w in sorted(set((words or "").split())-{"GAP!","PSEUDOGAP!"})))
    lrows=l.execute("SELECT count(*) FROM lemma_synset").fetchone()[0]
    irows=i.execute("SELECT count(*) FROM italian_synset").fetchone()[0]
    lmeta=close_stage(lp,l);imeta=close_stage(ip,i)
    # Ephemeral cross-source comparison only. No materialized cross-lane database.
    with sqlite3.connect(":memory:") as q:
        q.execute("ATTACH DATABASE ? AS lat",(lp.resolve().as_uri()+"?mode=ro",))
        q.execute("ATTACH DATABASE ? AS ita",(ip.resolve().as_uri()+"?mode=ro",))
        q.execute("PRAGMA query_only=ON")
        base=" FROM lat.lemma_synset l JOIN ita.italian_word i USING(synset) WHERE l.phrase='N'"
        keys={r[0] for r in q.execute("SELECT DISTINCT l.normalized_key"+base)}
        n=q.execute("SELECT count(*) FROM (SELECT DISTINCT l.normalized_key,i.word"+base+")").fetchone()[0]
        exact=q.execute("SELECT count(*) FROM (SELECT DISTINCT l.lemma_original,l.pos,l.synset,i.word"+base+")").fetchone()[0]
        collisions=q.execute("SELECT count(*) FROM (SELECT normalized_key FROM lat.lemma_synset WHERE phrase='N' GROUP BY normalized_key HAVING count(DISTINCT lemma_original)>1)").fetchone()[0]
        pcount=len(keys&pilot)
        # Reverse lookup parity for all pairs, no exported text.
        reverse=q.execute("SELECT count(*) FROM (SELECT DISTINCT i.word,l.normalized_key FROM ita.italian_word i JOIN lat.lemma_synset l USING(synset) WHERE l.phrase='N')").fetchone()[0]
        assert reverse==n
    return {"latin":dict(lmeta,rows=lrows),"italian":dict(imeta,synsets=irows),
        "aligned_keys":len(keys),"normalized_word_pairs":n,"original_pos_synset_word_links":exact,
        "normalized_collision_keys":collisions,"pilot_keys":pcount,"pilot_total":len(pilot),
        "reverse_pair_parity":reverse==n,"validated_senses":0}

def whitaker(folder):
    p,db=open_stage(folder,"whitaker-data")
    base="whitakers_words/data/"
    db.executescript("""CREATE TABLE lexeme_line(line_no INTEGER PRIMARY KEY,stem_1 TEXT,stem_2 TEXT,stem_3 TEXT,stem_4 TEXT,
      pos TEXT NOT NULL,grammar_code TEXT,properties TEXT,english_gloss TEXT,continuation INTEGER NOT NULL);
    CREATE TABLE stem_candidate(line_no INTEGER REFERENCES lexeme_line(line_no),slot INTEGER,stem_original TEXT,normalized_key TEXT,
      PRIMARY KEY(line_no,slot));
    CREATE INDEX stem_lookup ON stem_candidate(normalized_key);
    CREATE TABLE rule_line(source_file TEXT,line_no INTEGER,raw_text TEXT,PRIMARY KEY(source_file,line_no));""")
    for n,line in enumerate(fetch(db,"whitaker-data",base+"DICTLINE.GEN").splitlines(),1):
        if not line.strip():continue
        if len(line)<109:raise ValueError("short dictionary record")
        stems=[line[a:a+19].strip() for a in range(0,76,19)]
        gloss=line[109:].strip()
        db.execute("INSERT INTO lexeme_line VALUES(?,?,?,?,?,?,?,?,?,?)",
            (n,*stems,line[76:83].strip(),line[83:100].strip(),line[100:109].strip(),gloss,int(gloss.startswith("|"))))
        db.executemany("INSERT INTO stem_candidate VALUES(?,?,?,?)",
            ((n,j,s,key(s)) for j,s in enumerate(stems,1) if s and s!="zzz" and s!="-"))
    for name in ("INFLECTS.LAT","UNIQUES.LAT","ADDONS.LAT"):
        text=fetch(db,"whitaker-data",base+name)
        db.executemany("INSERT INTO rule_line VALUES(?,?,?)",
            ((name,n,t) for n,t in enumerate(text.splitlines(),1) if t.strip()))
    result={"dictionary_lines":db.execute("SELECT count(*) FROM lexeme_line").fetchone()[0],
        "continuation_lines":db.execute("SELECT sum(continuation) FROM lexeme_line").fetchone()[0],
        "distinct_stem_keys":db.execute("SELECT count(DISTINCT normalized_key) FROM stem_candidate").fetchone()[0],
        "stem_links":db.execute("SELECT count(*) FROM stem_candidate").fetchone()[0],
        "rule_lines":dict(db.execute("SELECT source_file,count(*) FROM rule_line GROUP BY source_file")),
        "validated_forms":0}
    return dict(result,**close_stage(p,db))

def lemlat(folder,pilot):
    p,db=open_stage(folder,"lemlat")
    data=fetch(db,"lemlat","lemlat_db.sql")
    counts={};columns={}
    # Preserve source row identity; selected tables only. Schema types stored as text
    # because this is staging, not a reconstruction of MariaDB semantics.
    for table in ("lemmario","lessario","cod_morf","cod_morf_it","forme_ecc","lemma_ending","analysis","formario"):
        m=re.search(r"^CREATE TABLE \x60"+table+r"\x60 \(\n(.*?)^\) ENGINE=",data,re.M|re.S)
        if m is None:raise ValueError("source table missing: "+table)
        cols=re.findall(r"^\s+\x60([A-Za-z0-9_]+)\x60\s",m.group(1),re.M)
        if not cols or len(set(cols))!=len(cols) or "staging_row" in cols:raise ValueError("unsupported source schema")
        dest="raw_"+table
        db.execute('CREATE TABLE "'+dest+'" (staging_row INTEGER PRIMARY KEY,'+",".join('"'+c+'" TEXT' for c in cols)+")")
        sql='INSERT INTO "'+dest+'" VALUES('+",".join("?" for _ in range(len(cols)+1))+")"
        db.executemany(sql,((n,*r) for n,r in enumerate(inserts(data,table,len(cols)),1)))
        counts[table]=db.execute('SELECT count(*) FROM "'+dest+'"').fetchone()[0];columns[table]=cols
    db.executescript("""CREATE TABLE lemma_lookup(staging_row INTEGER PRIMARY KEY REFERENCES raw_lemmario(staging_row),
       normalized_key TEXT NOT NULL);
       CREATE INDEX lemma_key_idx ON lemma_lookup(normalized_key);
       CREATE TABLE analysis_lookup(staging_row INTEGER PRIMARY KEY REFERENCES raw_analysis(staging_row),
       normalized_surface TEXT NOT NULL);
       CREATE INDEX analysis_key_idx ON analysis_lookup(normalized_surface);""")
    db.executemany("INSERT INTO lemma_lookup VALUES(?,?)",((n,key(w)) for n,w in db.execute("SELECT staging_row,lemma FROM raw_lemmario") if w and key(w)))
    db.executemany("INSERT INTO analysis_lookup VALUES(?,?)",((n,key(w)) for n,w in db.execute("SELECT staging_row,wf_input FROM raw_analysis") if w and key(w)))
    keys={r[0] for r in db.execute("SELECT DISTINCT normalized_key FROM lemma_lookup")}
    summary={"rows_by_table":counts,"columns":columns,"normalized_lemma_keys":len(keys),
       "pilot_lemma_keys":len(keys&pilot),"pilot_total":len(pilot),
       "indexed_analysis_surface_keys":db.execute("SELECT count(DISTINCT normalized_surface) FROM analysis_lookup").fetchone()[0],
       "validated_forms":0}
    return dict(summary,**close_stage(p,db))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report",type=Path,required=True)
    parser.add_argument("--staging-dir",type=Path,help="Optional local persistence under ignored build/; never distribute")
    args=parser.parse_args()
    pilot={key(r["lemma"]) for r in csv.DictReader((ROOT/"pipeline/pilot100.csv").open(encoding="utf-8"))}
    def run(folder):
        return {"wordnet":wordnet(folder,pilot),"whitaker":whitaker(folder),"lemlat":lemlat(folder,pilot),
            "status":"staging only; not a release; no source payload released",
            "limitations":["Synset join is a semantic candidate, not an Italian dictionary sense.",
            "Whitaker stems are not lemmata; lines are not validated inflection rules.",
            "LEMLAT selected raw tables only; no morphological decoder or validated form coverage.",
            "Separate source licensing lanes; release approvals pending."]}
    if args.staging_dir:
        folder=args.staging_dir.resolve()
        allowed=(ROOT/"build").resolve()
        if allowed==folder or allowed not in folder.parents or not allowed.is_relative_to(ROOT.resolve()):
            parser.error("--staging-dir must be a new directory within repository build/")
        folder.mkdir(parents=True,exist_ok=False)
        try:
            result=run(folder)
        except BaseException:
            shutil.rmtree(folder)
            raise
        result["local_staging_retained"]=True
    else:
        with tempfile.TemporaryDirectory() as d:
            result=run(Path(d))
        result["local_staging_retained"]=False
    args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,ensure_ascii=False))
if __name__=="__main__":main()
