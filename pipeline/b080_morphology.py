#!/usr/bin/env python3
"""Import full LatInfLexi morphology, preserving source paradigms and defects."""
import argparse,csv,json,sqlite3,tempfile
from pathlib import Path
from collections import Counter
from b071_inventory import acquire,candidate

REV="60c6f115a354abc3ad24456a5bbba7f3b7cae8fc"
FILES={"lexemes":"0b0a019be79c60414630df6ea42bd4e0d8259acd",
"cells":"22726719342ce866db6f5f2c447773eff56d65ed",
"forms":"45f2105da5e157d14ab90f76f932d2271629a442",
"package":"f31ffbbf8381d219a6a86d6e367bc449c54f4735"}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--ls",type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=False)
    counts=Counter()
    with tempfile.TemporaryDirectory() as tmp:
        paths={}
        sources=[]
        for name,sha in FILES.items():
            path="LatInfLexi-"+name+(".json" if name=="package" else ".csv")
            spec={"key":"latinflexi-"+name,"repository":"matteo-pellegrini/LatInfLexi","revision":REV,"path":path,"git_blob_sha1":sha,"license":"CC-BY-SA-4.0","attribution":"Matteo Pellegrini, Marco Passarotti, Sacha Beniamine; LatInfLexi","license_path":"LICENSE","license_git_blob_sha1":"c0338f7a5f59e3bbcbc6f144d164d4f61b32fc62"}
            paths[name],meta=acquire(spec,Path(tmp))
            sources.append(meta)
        pkg=json.loads(paths["package"].read_text())
        if not any("4.0" in x["name"] and "BY-SA" in x["name"] for x in pkg["licenses"]):
            raise ValueError("Unexpected license")
        def rows(n):
            with paths[n].open(encoding="utf-8-sig",newline="") as f:yield from csv.DictReader(f)
        with sqlite3.connect(a.out/"morphology.sqlite") as db:
            db.execute("PRAGMA foreign_keys=ON")
            db.executescript("""
            CREATE TABLE lexeme(id TEXT PRIMARY KEY,lemma_candidate TEXT,search_key TEXT,pos TEXT NOT NULL);
            CREATE TABLE cell(id TEXT PRIMARY KEY,ud TEXT,unimorph TEXT,pos TEXT);
            CREATE TABLE form(id TEXT PRIMARY KEY,lexeme TEXT NOT NULL REFERENCES lexeme(id),cell TEXT NOT NULL REFERENCES cell(id),surface TEXT NOT NULL,search_key TEXT,phonetic TEXT,frequency INTEGER,status TEXT NOT NULL);
            CREATE INDEX form_key ON form(search_key);
            CREATE INDEX form_lexeme ON form(lexeme);
            CREATE INDEX lexeme_key ON lexeme(search_key);
            """)
            for r in rows("lexemes"):
                ident=r["lexeme_id"]; lemma=ident.rsplit("_",1)[0]
                db.execute("INSERT INTO lexeme VALUES(?,?,?,?)",(ident,lemma,candidate(lemma),r["POS"]))
            for r in rows("cells"):
                db.execute("INSERT INTO cell VALUES(?,?,?,?)",(r["cell_id"],r["ud"],r["unimorph"],r["POS"]))
            for r in rows("forms"):
                surface=r["orth_form"]; k=candidate(surface) if surface not in ("","#DEF#") else None
                status="CANDIDATE" if k else "DEFECTIVE_OR_NON_SINGLE_WORD"
                freq=r.get("frequency","")
                db.execute("INSERT INTO form VALUES(?,?,?,?,?,?,?,?)",(r["form_id"],r["lexeme"],r["cell"],surface,k,r["phon_form"],int(freq) if freq.isdigit() else None,status))
                counts["source_rows"]+=1
            db.execute("ATTACH DATABASE ? AS ls",(a.ls.resolve().as_uri()+"?mode=ro",))
            db.execute("""CREATE TABLE entry_candidate AS SELECT DISTINCT l.id AS lexeme,e.id AS ls_entry_id,l.search_key FROM lexeme l JOIN ls.entry e ON l.search_key=e.search_key WHERE l.search_key IS NOT NULL""")
            db.execute("CREATE UNIQUE INDEX pair_idx ON entry_candidate(lexeme,ls_entry_id)")
            for name,q in {
            "lexemes":"SELECT count(*) FROM lexeme",
            "cells":"SELECT count(*) FROM cell",
            "usable_rows":"SELECT count(*) FROM form WHERE search_key IS NOT NULL",
            "distinct_surface_keys":"SELECT count(DISTINCT search_key) FROM form",
            "defective_or_non_single_word":"SELECT count(*) FROM form WHERE search_key IS NULL",
            "distinct_analyses":"SELECT count(*) FROM (SELECT DISTINCT lexeme,cell,search_key FROM form WHERE search_key IS NOT NULL)",
            "attested_frequency_positive":"SELECT count(*) FROM form WHERE frequency>0 AND search_key IS NOT NULL",
            "ambiguous_surface_keys":"SELECT count(*) FROM (SELECT search_key FROM form WHERE search_key IS NOT NULL GROUP BY search_key HAVING count(DISTINCT lexeme)>1)",
            "linked_lexemes":"SELECT count(DISTINCT lexeme) FROM entry_candidate",
            "candidate_pairs":"SELECT count(*) FROM entry_candidate",
            "linked_analyses":"SELECT count(*) FROM form WHERE search_key IS NOT NULL AND lexeme IN (SELECT lexeme FROM entry_candidate)"
            }.items():counts[name]=db.execute(q).fetchone()[0]
            if counts["source_rows"]!=counts["usable_rows"]+counts["defective_or_non_single_word"] or db.execute("PRAGMA foreign_key_check").fetchone() or db.execute("PRAGMA integrity_check").fetchone()[0]!="ok":raise ValueError("Reconciliation failed")
    result={"status":"MORPHOLOGY_STAGING","counts":dict(counts),"sources":sources,"integrity":"ok","verified_new_analyses":0,"limitations":["Source-generated paradigms are not necessarily corpus-attested.","Lexeme ID-derived spelling links are candidates, not semantic identity.","No merging with original forms or distribution approval."]}
    payload=json.dumps(result,indent=2)+"\n"
    (a.out/"report.json").write_text(payload)
    print(payload)
if __name__=="__main__":main()
