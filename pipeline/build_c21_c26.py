#!/usr/bin/env python3
"""C21-C26: conservative original morphology and an offline demonstration database."""
import argparse,json,sqlite3,tempfile,os
from collections import defaultdict,Counter
from pathlib import Path
from contextlib import closing
from build_editorial_v1 import ROOT
from build_c05_c07 import build_enrichment,DATA
from build_sense_review_packets import tasks
from build_learning_demo import augment,DDL
from import_tei import key
from audit_c19_examples import FILE as C19_FILE
from release_audit import audit
SPEC=ROOT/"data/expansion/c21-c26-original.json"
CASES={"NOM":"Nominativo","GEN":"Genitivo","DAT":"Dativo","ACC":"Accusativo","ABL":"Ablativo","VOC":"Vocativo"}
# Stem classes are explicitly assigned to editorial identities, never guessed from spelling.
END={
"third_m":(("GEN","is"),("DAT","i"),("ACC","em"),("ABL","e"),("VOC",None)),
"third_f":(("GEN","is"),("DAT","i"),("ACC","em"),("ABL","e"),("VOC",None)),
"third_i_f":(("GEN","is"),("DAT","i"),("ACC","em"),("ABL","e"),("VOC",None)),
"third_n":(("GEN","is"),("DAT","i"),("ACC",None),("ABL","e"),("VOC",None)),
"third_i_n":(("GEN","is"),("DAT","i"),("ACC",None),("ABL","i"),("VOC",None)),
"fourth_m":(("GEN","us"),("DAT","ui"),("ACC","um"),("ABL","u"),("VOC",None)),
"fourth_f":(("GEN","us"),("DAT","ui"),("ACC","um"),("ABL","u"),("VOC",None))}
def noun_forms(lemma,stem,kind):
    yield lemma,"N;NOM;SG","Nominativo singolare","case.nom"
    for c,e in END[kind]:
        yield lemma if e is None else stem+e,f"N;{c};SG",CASES[c]+" singolare","case."+c.lower()
    neuter=kind.endswith("_n");fourth=kind.startswith("fourth")
    plural=("ia" if kind=="third_i_n" else "a") if neuter else "us" if fourth else "es"
    gen="uum" if fourth else "ium" if kind.startswith("third_i") else "um"
    dat="ibus"
    for c,e in (("NOM",plural),("GEN",gen),("DAT",dat),("ACC",plural),("ABL",dat),("VOC",plural)):
        yield stem+e,f"N;{c};PL",CASES[c]+" plurale","case."+c.lower()
def adjective_forms(stem):
    # Positive third-declension, comparative (consonant stem), superlative first/second.
    for degree,s in (("POS",stem),("COMP",stem+"ior"),("SUP",stem+"issim")):
        for gender in ("M","F","N"):
            neuter=gender=="N"
            if degree=="SUP":
                first=gender=="F";nom="a" if first else "um" if neuter else "us"
                sg={"NOM":nom,"GEN":"ae" if first else "i","DAT":"ae" if first else "o","ACC":"am" if first else "um","ABL":"a" if first else "o","VOC":"a" if first else "um" if neuter else "e"}
                pl={"NOM":"ae" if first else "a" if neuter else "i","GEN":"arum" if first else "orum","DAT":"is","ACC":"as" if first else "a" if neuter else "os","ABL":"is","VOC":"ae" if first else "a" if neuter else "i"}
            else:
                nom=("e" if neuter else "is") if degree=="POS" else "" if not neuter else None
                sg={"NOM":nom,"GEN":"is","DAT":"i","ACC":nom if neuter else "em","ABL":"i" if degree=="POS" else "e","VOC":nom}
                ep=("ia" if degree=="POS" else "a") if neuter else "es"
                pl={"NOM":ep,"GEN":"ium" if degree=="POS" else "um","DAT":"ibus","ACC":ep,"ABL":"ibus","VOC":ep}
            for number,forms in (("SG",sg),("PL",pl)):
                for c,e in forms.items():
                    surface=stem+"ius" if e is None else s+e
                    yield surface,f"ADJ;{degree};{gender};{c};{number}",f"{CASES[c]} {'singolare' if number=='SG' else 'plurale'}, { {'M':'maschile','F':'femminile','N':'neutro'}[gender]}, { {'POS':'positivo','COMP':'comparativo','SUP':'superlativo'}[degree]}","case."+c.lower()
def generate(spec,ts):
    identities={t["draft_id"]:t for t in ts.values()}
    rows=[]
    for p in spec["paradigms"]:
        ident,lemma,stem,kind=p
        if identities[ident]["lemma"]!=lemma:raise ValueError("stale paradigm")
        forms=adjective_forms(stem) if kind=="adj3" else noun_forms(lemma,stem,kind)
        rows.extend((ident,*x) for x in forms)
    if len(set((i,s,c) for i,s,c,*_ in rows))!=len(rows):raise ValueError("duplicate form")
    return rows
def rank_context(candidates,rules,context):
    import re
    ws={key(x) for x in re.findall(r"[^\W\d_]+",context)}
    scores={(r["id"],r["order"]):len(ws&{key(c) for c in r["cues"]}) for r in rules}
    return sorted(candidates,key=lambda t:-scores.get((t["draft_id"],t["order"]),0))
def build(output):
    if output.exists():raise FileExistsError(output)
    output.parent.mkdir(parents=True,exist_ok=True)
    spec=json.loads(SPEC.read_text());c19=json.loads(C19_FILE.read_text())
    with tempfile.TemporaryDirectory(dir=output.parent) as d:
        folder=Path(d);base=folder/"base.sqlite";old=folder/"old.sqlite"
        build_enrichment(base,json.loads(DATA.read_text()));augment(old)
        with closing(sqlite3.connect(base)) as db,closing(sqlite3.connect(old)) as legacy:
            db.execute("PRAGMA foreign_keys=ON")
            ts=tasks(db);ids=dict(db.execute("SELECT draft_id,entry_id FROM draft_identity"))
            oldids=dict(legacy.execute("SELECT draft_id,entry_id FROM draft_identity"))
            if any(ids[k]!=v for k,v in oldids.items()):raise ValueError("bookmark identity changed")
            db.executescript(DDL)
            for table in ("curriculum_profile","grammar_topic","profile_topic"):
                rows=legacy.execute("SELECT * FROM "+table).fetchall()
                db.executemany("INSERT INTO "+table+" VALUES("+",".join("?" for _ in rows[0])+")",rows)
            for fid,eid,surf,k,code,analysis,doc,loc in legacy.execute("SELECT * FROM form"):
                db.execute("INSERT INTO form VALUES(?,?,?,?,?,?,?,?)",(fid,eid,surf,k,code,analysis,doc,loc))
            for table in ("form_review","form_topic"):
                rows=legacy.execute("SELECT * FROM "+table).fetchall()
                db.executemany("INSERT INTO "+table+" VALUES("+",".join("?" for _ in rows[0])+")",rows)
            def sid(ident,order):return db.execute("SELECT id FROM sense WHERE entry_id=? AND sort_order=?",(ids[ident],order)).fetchone()[0]
            # Map by stable entry identity and sense ordinal; no new source data.
            for table in ("sense_topic","example_draft"):
                for row in legacy.execute("SELECT * FROM "+table):
                    ident,order=legacy.execute("SELECT d.draft_id,s.sort_order FROM sense s JOIN draft_identity d ON d.entry_id=s.entry_id WHERE s.id=?",(row[0],)).fetchone()
                    db.execute("INSERT INTO "+table+" VALUES("+",".join("?" for _ in row)+")",(sid(ident,order),*row[1:]))
            forms=generate(spec,ts)
            for ident,surf,code,analysis,topic in forms:
                fid=db.execute("INSERT INTO form(entry_id,surface,search_key,analysis_code,analysis_it) VALUES(?,?,?,?,?)",(ids[ident],surf,key(surf),code,analysis)).lastrowid
                db.execute("INSERT INTO form_review VALUES(?,'draft')",(fid,))
                db.execute("INSERT INTO form_topic VALUES(?,?)",(fid,topic))
            db.executescript("""CREATE TABLE demo_editorial_note(sense_id INTEGER PRIMARY KEY REFERENCES sense(id),decision TEXT,note TEXT,status TEXT);
            CREATE TABLE demo_locution(sense_id INTEGER REFERENCES sense(id),latin TEXT,italian TEXT,note TEXT,PRIMARY KEY(sense_id,latin));
            CREATE TABLE demo_context_cue(sense_id INTEGER REFERENCES sense(id),cue TEXT,PRIMARY KEY(sense_id,cue));""")
            for p in spec["reviews"]:
                t=ts[f'{p["id"]}:{p["order"]}']
                if t["gloss"]!=p["expected_gloss"] or p["status"]!="pending_independent_review":raise ValueError("stale editorial note")
                db.execute("INSERT INTO demo_editorial_note VALUES(?,?,?,?)",(sid(p["id"],p["order"]),p["decision"],p["note"],p["status"]))
            db.execute("INSERT INTO demo_locution SELECT sense_id,latin,italian,note FROM locution_proposal")
            for p in c19["locutions"]:
                if ts[f'{p["id"]}:{p["order"]}']["gloss"]!=p["expected_gloss"]:raise ValueError("stale phrase")
                db.execute("INSERT INTO demo_locution VALUES(?,?,?,?)",(sid(p["id"],p["order"]),p["latin"],p["italian"],p["note"]))
            for p in spec["ranking_rules"]:
                for cue in p["cues"]:db.execute("INSERT INTO demo_context_cue VALUES(?,?)",(sid(p["id"],p["order"]),key(cue)))
            db.execute("UPDATE build_metadata SET value='DEMONSTRATION_ONLY' WHERE key='release_status'")
            db.execute("INSERT INTO build_metadata VALUES('demo_version','c26-original-1000')")
            def retrieve(surface):
                return {r[0] for r in db.execute("SELECT d.draft_id FROM draft_identity d JOIN entry e ON e.id=d.entry_id WHERE e.search_key=? UNION SELECT d.draft_id FROM draft_identity d JOIN form f ON f.entry_id=d.entry_id WHERE f.search_key=?",(key(surface),key(surface)))}
            probes=spec["morphology_probes"]
            results=[{"surface":p["surface"],"id":p["id"],"retrieved":p["id"] in retrieve(p["surface"])} for p in probes]
            fixes=[{"surface":s,"id":i,"retrieved":i in retrieve(s)} for s,i in (("partes","l07-a-069"),("fortissimi","draft-071"),("portu","l07-f-042"))]
            context_results=[]
            for probe in spec["context_probes"]:
                c=[t for t in ts.values() if t["search_key"]==key(probe["lemma"])]
                ranked=rank_context(c,spec["ranking_rules"],probe["context"])
                context_results.append({"lemma":probe["lemma"],"context":probe["context"],"expected":probe["id"],"first":ranked[0]["draft_id"],"matched":ranked[0]["draft_id"]==probe["id"],"all_retained":len(ranked)==len(c)})
            assert tasks(db)==ts and not db.execute("SELECT count(*) FROM source_document").fetchone()[0]
            assert db.execute("PRAGMA integrity_check").fetchone()[0]=="ok" and not db.execute("PRAGMA foreign_key_check").fetchall()
            count=lambda t:db.execute("SELECT count(*) FROM "+t).fetchone()[0]
            report={"keys":len({t["search_key"] for t in ts.values()}),"identities":len(ids),"senses":len(ts),"forms":count("form"),
                "new_form_analyses":len(forms),"paradigms":len(spec["paradigms"]),"legacy_entry_ids_preserved":len(oldids),
                "review_notes":count("demo_editorial_note"),"locution_associations":count("demo_locution"),
                "context_cues":count("demo_context_cue"),"fixes":fixes,"morphology_probes":results,"context_probes":context_results,
                "verified_senses":0,"status":"DEMONSTRATION_ONLY"}
            db.commit()
        assert not audit(base)["release_ready"]
        os.link(base,output)
    return report
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--db",type=Path,required=True);args=p.parse_args()
    print(json.dumps(build(args.db),ensure_ascii=False),flush=True)
if __name__=="__main__":main()
