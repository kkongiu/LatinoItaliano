#!/usr/bin/env python3
"""B073: uncapped source evidence, never a release export."""
import argparse
import json
import sqlite3
import tempfile
from pathlib import Path
from b071_inventory import (ROOT, acquire, InventoryGraph, LILA, ONTOLEX,
                            RDF, RDFS, candidate, Literal)
from import_tei import import_tei, self_test as tei_test

SCHEMA = """
CREATE TABLE identity(id TEXT PRIMARY KEY, kind TEXT NOT NULL);
CREATE TABLE label(id TEXT REFERENCES identity(id), text TEXT, search_key TEXT,
                   PRIMARY KEY(id,text));
CREATE TABLE written(id TEXT REFERENCES identity(id), text TEXT, search_key TEXT,
                     PRIMARY KEY(id,text));
CREATE TABLE pos(id TEXT REFERENCES identity(id), value TEXT, PRIMARY KEY(id,value));
CREATE TABLE variant(id TEXT REFERENCES identity(id), target TEXT, PRIMARY KEY(id,target));
CREATE INDEX label_key ON label(search_key);
CREATE INDEX written_key ON written(search_key);
"""

def load_lila(graph, db):
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript(SCHEMA)
    identities=set(graph.subjects(RDF.type,LILA.Lemma))
    hypo=set(graph.subjects(RDF.type,LILA.Hypolemma))
    for ident in sorted(identities|hypo,key=str):
        sid=str(ident)
        kind="lemma+hypolemma" if ident in identities and ident in hypo else ("lemma" if ident in identities else "hypolemma")
        db.execute("INSERT INTO identity VALUES (?,?)",(sid,kind))
        for table,predicate in (("label",RDFS.label),("written",ONTOLEX.writtenRep)):
            values={str(x) for x in graph.objects(ident,predicate) if isinstance(x,Literal)}
            db.executemany("INSERT INTO "+table+" VALUES (?,?,?)",
                           ((sid,v,candidate(v)) for v in sorted(values)))
        for table,predicate in (("pos",LILA.hasPOS),("variant",LILA.lemmaVariant)):
            values={str(x) for x in graph.objects(ident,predicate)}
            db.executemany("INSERT INTO "+table+" VALUES (?,?)",((sid,v) for v in sorted(values)))
    counts={t:db.execute("SELECT count(*) FROM "+t).fetchone()[0]
            for t in ("identity","label","written","pos","variant")}
    counts.update(lemma_identities=len(identities),hypolemma_identities=len(hypo),
        normalized_label_keys=db.execute("SELECT count(DISTINCT search_key) FROM label").fetchone()[0],
        normalized_written_keys=db.execute("SELECT count(DISTINCT search_key) FROM written").fetchone()[0],
        ambiguous_label_keys=db.execute("SELECT count(*) FROM (SELECT search_key FROM label WHERE search_key IS NOT NULL GROUP BY search_key HAVING count(DISTINCT id)>1)").fetchone()[0],
        unresolved_variant_targets=db.execute("SELECT count(*) FROM variant v LEFT JOIN identity i ON v.target=i.id WHERE i.id IS NULL").fetchone()[0])
    if not identities or counts["identity"]!=len(identities|hypo):
        raise ValueError("Identity reconciliation failed")
    if db.execute("PRAGMA integrity_check").fetchone()[0]!="ok" or db.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("LiLa staging integrity failure")
    return counts

def self_test():
    from rdflib import URIRef
    from b071_inventory import PREFIX
    g=InventoryGraph()
    a,b=URIRef(PREFIX+"1"),URIRef(PREFIX+"2")
    for ident in (a,b):
        g.add((ident,RDF.type,LILA.Lemma))
        g.add((ident,RDFS.label,Literal("res")))
    g.add((a,ONTOLEX.writtenRep,Literal("rēs")))
    g.add((a,LILA.lemmaVariant,b))
    with sqlite3.connect(":memory:") as db:
        r=load_lila(g,db)
        assert r["identity"]==2 and r["ambiguous_label_keys"]==1
        assert r["written"]==1 and r["variant"]==1
    tei_test()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    self_test()
    args.out.mkdir(parents=True,exist_ok=False)
    specs={s["key"]:s for s in json.loads((ROOT/"data/licenses/b071-snapshots.json").read_text())["sources"]}
    with tempfile.TemporaryDirectory(prefix="b073-") as tmp:
        lp,lm=acquire(specs["lila-lemma-bank"],Path(tmp))
        sp,sm=acquire(specs["perseus-ls"],Path(tmp))
        graph=InventoryGraph()
        graph.parse(lp,format="turtle")
        with sqlite3.connect(args.out/"lila.sqlite") as db:
            lc=load_lila(graph,db)
        del graph
        sc=import_tei(sp,args.out/"ls.sqlite")
    # Cross-source key coincidences are candidate links, never semantic equivalences.
    with sqlite3.connect(args.out/"lila.sqlite") as db:
        db.execute("ATTACH DATABASE ? AS ls",(str(args.out/"ls.sqlite"),))
        db.execute("""CREATE TABLE cross_source AS
            SELECT DISTINCT l.id AS lila_id,e.id AS ls_entry_id,l.search_key
            FROM label l JOIN ls.entry e ON e.search_key=l.search_key
            WHERE l.search_key IS NOT NULL""")
        db.execute("CREATE UNIQUE INDEX cross_pair ON cross_source(lila_id,ls_entry_id,search_key)")
        links,keys=db.execute("SELECT count(*),count(DISTINCT search_key) FROM cross_source").fetchone()
        if db.execute("PRAGMA integrity_check").fetchone()[0]!="ok":
            raise ValueError("Cross-source staging integrity failure")
    report={"status":"STAGING_ONLY","lila":lc,"lewis_short":sc["counts"],
            "cross_source_candidate_pairs":links,"cross_source_keys":keys,
            "sources":[lm,sm],"self_test":"passed","integrity":"ok",
            "new_italian_translations":0,"verified_author_associations":0,
            "limitations":["Cross-source matches are spelling coincidences only.",
             "Raw TEI citations are not verified author associations.",
             "No source databases exported; no distribution approval."]}
    payload=json.dumps(report,indent=2,ensure_ascii=False)+"\n"
    (args.out/"report.json").write_text(payload,encoding="utf-8")
    print(payload)
if __name__=="__main__":
    main()
