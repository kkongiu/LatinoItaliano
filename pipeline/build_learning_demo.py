#!/usr/bin/env python3
"""Build a test-only offline learning database with original editorial draft data."""
import argparse
from pathlib import Path
import sqlite3
import tempfile
from build_pilot_draft import build
from import_tei import key
from typo_index import build_typo_index

DDL = """
CREATE TABLE curriculum_profile(
 id TEXT PRIMARY KEY, track TEXT NOT NULL, school_year INTEGER NOT NULL CHECK(school_year BETWEEN 1 AND 5),
 review_status TEXT NOT NULL CHECK(review_status IN ('draft','reviewed'))
);
CREATE TABLE grammar_topic(
 id TEXT PRIMARY KEY, label_it TEXT NOT NULL, explanation_it TEXT NOT NULL,
 review_status TEXT NOT NULL CHECK(review_status IN ('draft','reviewed'))
);
CREATE TABLE profile_topic(
 profile_id TEXT NOT NULL REFERENCES curriculum_profile(id),
 topic_id TEXT NOT NULL REFERENCES grammar_topic(id),
 priority INTEGER NOT NULL CHECK(priority BETWEEN 1 AND 5),
 PRIMARY KEY(profile_id,topic_id)
);
CREATE TABLE sense_topic(
 sense_id INTEGER NOT NULL REFERENCES sense(id), topic_id TEXT NOT NULL REFERENCES grammar_topic(id),
 PRIMARY KEY(sense_id,topic_id)
);
CREATE TABLE form_topic(
 form_id INTEGER NOT NULL REFERENCES form(id), topic_id TEXT NOT NULL REFERENCES grammar_topic(id),
 PRIMARY KEY(form_id,topic_id)
);
CREATE TABLE example_draft(
 sense_id INTEGER NOT NULL REFERENCES sense(id), latin_text TEXT NOT NULL, italian_text TEXT NOT NULL,
 PRIMARY KEY(sense_id,latin_text)
);
CREATE TABLE form_review(
 form_id INTEGER PRIMARY KEY REFERENCES form(id), status TEXT NOT NULL CHECK(status IN ('draft','reviewed'))
);
CREATE INDEX sense_text_it_idx ON sense_text(lang,sense_id);
"""
TOPICS = [
 ("case.gen","Genitivo","Il genitivo esprime spesso specificazione: di chi? di che cosa?"),
 ("case.dat","Dativo","Il dativo indica spesso il destinatario o il termine."),
 ("case.abl","Ablativo","L'ablativo può esprimere mezzo, causa, provenienza e altre funzioni."),
 ("case.nom","Nominativo","Il nominativo indica spesso il soggetto."),
 ("case.voc","Vocativo","Il vocativo serve a rivolgersi direttamente a qualcuno."),
 ("case.acc","Accusativo","L'accusativo indica spesso il complemento oggetto."),
 ("verb.perf","Perfetto","Il perfetto indicativo esprime spesso un'azione conclusa."),
 ("verb.pres","Presente","Il presente indicativo esprime spesso un'azione contemporanea."),
 ("prep","Preposizioni","Controlla quale caso regge la preposizione."),
 ("sub.temp","Subordinata temporale","Esprime il tempo in cui avviene un fatto."),
 ("sub.caus","Subordinata causale","Esprime la causa o il motivo."),
 ("sub.conc","Subordinata concessiva","Presenta una circostanza nonostante la quale avviene il fatto."),
 ("sub.fin","Subordinata finale","Esprime lo scopo."),
 ("sub.cons","Subordinata consecutiva","Esprime una conseguenza.")
]
# Original examples and morphology, explicitly draft, not a complete morphological engine.
FORMS = [
 ("puella","sostantivo femminile","puellarum","N;GEN;PL","Genitivo plurale","case.gen"),
 ("puella","sostantivo femminile","puellae","N;GEN;SG","Genitivo singolare","case.gen"),
 ("puella","sostantivo femminile","puellae","N;DAT;SG","Dativo singolare","case.dat"),
 ("puella","sostantivo femminile","puellae","N;NOM;PL","Nominativo plurale","case.nom"),
 ("puella","sostantivo femminile","puellae","N;VOC;PL","Vocativo plurale","case.voc"),
 ("rosa","sostantivo femminile","rosae","N;GEN;SG","Genitivo singolare","case.gen"),
 ("rosa","sostantivo femminile","rosae","N;DAT;SG","Dativo singolare","case.dat"),
 ("rosa","sostantivo femminile","rosae","N;NOM;PL","Nominativo plurale","case.nom"),
 ("rosa","sostantivo femminile","rosae","N;VOC;PL","Vocativo plurale","case.voc"),
 ("miles","sostantivo maschile","militibus","N;DAT;PL","Dativo plurale","case.dat"),
 ("miles","sostantivo maschile","militibus","N;ABL;PL","Ablativo plurale","case.abl"),
 ("fero","verbo irregolare","tulit","V;IND;PERF;ACT;3;SG","Indicativo perfetto attivo, terza persona singolare","verb.perf"),
 ("fero","verbo irregolare","tulerunt","V;IND;PERF;ACT;3;PL","Indicativo perfetto attivo, terza persona plurale","verb.perf"),
 ("sum","verbo irregolare","fuit","V;IND;PERF;ACT;3;SG","Indicativo perfetto, terza persona singolare","verb.perf"),
 ("sum","verbo irregolare","est","V;IND;PRES;ACT;3;SG","Indicativo presente, terza persona singolare","verb.pres"),
 ("volo","verbo irregolare","vis","V;IND;PRES;ACT;2;SG","Indicativo presente, seconda persona singolare","verb.pres"),
 ("dico","verbo","dixit","V;IND;PERF;ACT;3;SG","Indicativo perfetto attivo, terza persona singolare","verb.perf"),
 ("facio","verbo","fecit","V;IND;PERF;ACT;3;SG","Indicativo perfetto attivo, terza persona singolare","verb.perf"),
 ("capio","verbo","cepit","V;IND;PERF;ACT;3;SG","Indicativo perfetto attivo, terza persona singolare","verb.perf"),
 ("peto","verbo","petunt","V;IND;PRES;ACT;3;PL","Indicativo presente attivo, terza persona plurale","verb.pres"),
 ("res","sostantivo femminile","rerum","N;GEN;PL","Genitivo plurale","case.gen"),
 ("bellum","sostantivo neutro","belli","N;GEN;SG","Genitivo singolare","case.gen"),
 ("bellum","sostantivo neutro","bella","N;NOM;PL","Nominativo plurale","case.nom"),
 ("bellum","sostantivo neutro","bella","N;ACC;PL","Accusativo plurale","case.acc"),
 ("bellum","sostantivo neutro","bella","N;VOC;PL","Vocativo plurale","case.voc"),
]
SENSES = [
 ("cum","preposizione",1,"prep","Cum amicis ambulat.","Cammina con gli amici."),
 ("cum","congiunzione",1,"sub.temp","Cum venit, gaudeo.","Quando arriva, sono contento."),
 ("cum","congiunzione",3,"sub.caus",None,None),
 ("cum","congiunzione",4,"sub.conc",None,None),
 ("ut","congiunzione e avverbio",3,"sub.fin","Venit ut discat.","Viene per imparare."),
 ("ut","congiunzione e avverbio",4,"sub.cons",None,None),
]
def choose(db,lemma,pos):
    ids=db.execute("SELECT id,paradigm FROM entry WHERE lemma=? AND pos=?",(lemma,pos)).fetchall()
    # Disambiguate the two dico entries by full paradigm.
    if lemma=="dico":ids=[r for r in ids if "dixi" in r[1]]
    if len(ids)!=1:raise ValueError((lemma,pos,ids))
    return ids[0][0]

def augment(output):
    stats=build(output)
    try:
        with sqlite3.connect(output) as db:
            db.execute("PRAGMA foreign_keys=ON")
            db.executescript(DDL)
            db.executemany("INSERT INTO grammar_topic VALUES(?,?,?,'draft')",TOPICS)
            db.executemany("INSERT INTO curriculum_profile VALUES(?,?,?,'draft')",
                [(f"{track}-{year}",track,year) for track in ("scientifico","classico","scienze_umane") for year in range(1,6)])
            # Only two explicitly demonstrative profiles receive proposed topic priorities.
            for profile,topics in [
                ("scientifico-2",[("prep",5),("case.gen",5),("case.dat",4),("sub.temp",4),("sub.fin",3),("verb.perf",4)]),
                ("classico-4",[("sub.caus",5),("sub.conc",5),("sub.cons",4),("sub.temp",3)])]:
                db.executemany("INSERT INTO profile_topic VALUES(?,?,?)",[(profile,t,p) for t,p in topics])
            for lemma,pos,surface,code,analysis,topic in FORMS:
                eid=choose(db,lemma,pos)
                fid=db.execute("INSERT INTO form(entry_id,surface,search_key,analysis_code,analysis_it) VALUES(?,?,?,?,?)",
                    (eid,surface,key(surface),code,analysis)).lastrowid
                db.execute("INSERT INTO form_review VALUES(?,'draft')",(fid,))
                db.execute("INSERT INTO form_topic VALUES(?,?)",(fid,topic))
            for lemma,pos,order,topic,la,it in SENSES:
                eid=choose(db,lemma,pos)
                sid=db.execute("SELECT id FROM sense WHERE entry_id=? AND sort_order=?",(eid,order)).fetchone()[0]
                db.execute("INSERT INTO sense_topic VALUES(?,?)",(sid,topic))
                if la:db.execute("INSERT INTO example_draft VALUES(?,?,?)",(sid,la,it))
            build_typo_index(db)
            assert not db.execute("PRAGMA foreign_key_check").fetchall()
            assert db.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
            assert db.execute("SELECT COUNT(*) FROM form WHERE search_key=?",(key("rosae"),)).fetchone()[0]==4
            assert db.execute("SELECT COUNT(*) FROM form WHERE search_key=?",(key("vis"),)).fetchone()[0]==1
            assert db.execute("SELECT COUNT(*) FROM entry WHERE search_key=?",(key("vis"),)).fetchone()[0]==1
            stats.update(draft_forms=len(FORMS),draft_topics=len(TOPICS),draft_examples=3,
                         profile_count=15,profiles_with_sample_priorities=2,integrity="ok")
        stats["db_bytes"]=output.stat().st_size
        return stats
    except BaseException:
        output.unlink(missing_ok=True)
        raise
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",type=Path)
    args=p.parse_args()
    if args.db: result=augment(args.db)
    else:
        with tempfile.TemporaryDirectory() as d:result=augment(Path(d)/"learning.sqlite")
    import json
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
