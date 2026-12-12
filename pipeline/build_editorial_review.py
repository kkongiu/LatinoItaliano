#!/usr/bin/env python3
"""Build a separate, non-distributable editorial review database from audited locators."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sqlite3
import tempfile
from build_pilot_draft import build, ROOT
from audit_entry_spans import audit, loc, norm
from import_tei import key

AUDIT=ROOT/"data/audit"
SOURCES=AUDIT/"calonghi-anchor-sample.json"
SPANS=AUDIT/"calonghi-entry-spans.json"

# Explicit editorial identity mapping, not a match by headword or homonym order.
# Calonghi ius 1 = brodo, ius 2 = diritto; draft IDs occur in reverse order.
IDENTITIES={"ius:1":"draft-012","ius:2":"draft-011","peto":"draft-008","virtus":"draft-009"}
TITLES={
 "dizionariolatino02geor":"Georges-Calonghi 1896 (Illinois)",
 "dizionariolatino00calouoft":"Georges-Calonghi 1898 (Toronto)",
 "dizionarioitalia00calo":"Calonghi-Rivoire 1895 (Italiano-Latino)"}

DDL="""
CREATE TABLE editorial_anchor (
 id INTEGER PRIMARY KEY,
 document_id INTEGER NOT NULL REFERENCES source_document(id),
 anchor TEXT NOT NULL, direction TEXT NOT NULL CHECK(direction IN ('la-it','it-la')),
 lemma TEXT NOT NULL, leaf INTEGER NOT NULL, line INTEGER NOT NULL, scan INTEGER NOT NULL,
 next_leaf INTEGER, next_line INTEGER, next_scan INTEGER,
 status TEXT NOT NULL DEFAULT 'candidate' CHECK(status='candidate'),
 UNIQUE(document_id,anchor),
 CHECK((next_scan IS NULL AND next_leaf IS NULL AND next_line IS NULL) OR
       (next_scan IS NOT NULL AND next_leaf IS NOT NULL AND next_line IS NOT NULL AND
       (next_scan>scan OR (next_scan=scan AND next_line>line))))
);
CREATE TABLE editorial_anchor_match (
 anchor_id INTEGER NOT NULL REFERENCES editorial_anchor(id),
 entry_id INTEGER NOT NULL REFERENCES entry(id),
 match_kind TEXT NOT NULL CHECK(match_kind IN ('explicit_identity','unique_key','ambiguous_key')),
 PRIMARY KEY(anchor_id,entry_id)
);
CREATE TABLE editorial_evidence (
 id INTEGER PRIMARY KEY, anchor_id INTEGER NOT NULL REFERENCES editorial_anchor(id),
 kind TEXT NOT NULL CHECK(kind IN ('citation','reggenza')),
 code TEXT NOT NULL, leaf INTEGER NOT NULL,line INTEGER NOT NULL,scan INTEGER NOT NULL,
 marker_match INTEGER CHECK(marker_match IN (0,1)),
 review_status TEXT NOT NULL DEFAULT 'printed_observation_only' CHECK(review_status='printed_observation_only'),
 UNIQUE(anchor_id,kind,code)
);
CREATE TABLE editorial_review (
 sense_id INTEGER PRIMARY KEY REFERENCES sense(id),
 state TEXT NOT NULL DEFAULT 'pending' CHECK(state='pending'),
 task TEXT NOT NULL
);
CREATE INDEX editorial_review_anchor_idx ON editorial_anchor_match(entry_id);
"""

def assemble(db_path,ocr_dir=None):
    if db_path.exists():raise FileExistsError(db_path)
    definitions=json.loads(SOURCES.read_text(encoding="utf-8"))
    spans=json.loads(SPANS.read_text(encoding="utf-8"))
    indexed={(s["source"],s["anchor"]):s for s in spans}
    if len(indexed)!=len(spans):raise ValueError("duplicate span")
    verified={}
    if ocr_dir is not None:
        for record in audit(spans,definitions,ocr_dir):
            verified[(record["source"],tuple(record["start"]))]=record
    build(db_path)
    try:
        with sqlite3.connect(db_path) as db:
            db.execute("PRAGMA foreign_keys=ON")
            db.executescript(DDL)
            db.execute("UPDATE build_metadata SET value='EDITORIAL_STAGING_ONLY' WHERE key='release_status'")
            db.execute("UPDATE build_metadata SET value='candidate_anchor_links_only' WHERE key='source_verification'")
            for source,definition in sorted(definitions.items()):
                doc=db.execute("""INSERT INTO source_document(source_key,title,url,version_label,sha256,license_label,attribution,redistribution_status)
                    VALUES(?,?,?,?,?,?,?,'pending')""",
                    (source,TITLES[source],"https://archive.org/details/"+source,"DjVu XML snapshot",
                     definition["sha256"],"Historical work; specific OCR redistribution pending",TITLES[source])).lastrowid
                for anchor,point in sorted(definition["anchors"].items()):
                    lemma=anchor.split(":")[0]
                    span=indexed.get((source,anchor))
                    start=loc(point)
                    if span and loc(span["start"])!=start:raise ValueError("anchor differs")
                    end=loc(span["next_start"]) if span else (None,None,None)
                    aid=db.execute("""INSERT INTO editorial_anchor(document_id,anchor,direction,lemma,leaf,line,scan,next_leaf,next_line,next_scan)
                        VALUES(?,?,?,?,?,?,?,?,?,?)""",
                        (doc,anchor,definition["direction"],lemma,*start,*end)).lastrowid
                    if definition["direction"]=="la-it":
                        hits=db.execute("SELECT id FROM entry WHERE search_key=?",(key(lemma),)).fetchall()
                        if anchor in IDENTITIES:
                            eid=db.execute("SELECT entry_id FROM draft_identity WHERE draft_id=?",(IDENTITIES[anchor],)).fetchone()
                            if not eid or eid not in hits:raise ValueError("explicit identity mismatch")
                            matches=[(eid[0],"explicit_identity")]
                        else:
                            matches=[(h[0],"unique_key" if len(hits)==1 else "ambiguous_key") for h in hits]
                        db.executemany("INSERT INTO editorial_anchor_match VALUES(?,?,?)",
                                       [(aid,eid,kind) for eid,kind in matches])
                    if span:
                        observed=verified.get((source,start))
                        marks={(e["kind"],e["code"]):int(e["ocr_marker_match"]) for e in observed["evidence"]} if observed else {}
                        for e in span["evidence"]:
                            pos=loc(e["at"])
                            if not (start[2],start[1]) <= (pos[2],pos[1]) < (end[2],end[1]):raise ValueError("evidence outside span")
                            db.execute("INSERT INTO editorial_evidence(anchor_id,kind,code,leaf,line,scan,marker_match) VALUES(?,?,?,?,?,?,?)",
                                       (aid,e["kind"],e["code"],*pos,marks.get((e["kind"],e["code"]))))
            db.execute("""INSERT INTO editorial_review(sense_id,task)
                SELECT s.id,CASE WHEN EXISTS(SELECT 1 FROM editorial_anchor_match m JOIN editorial_anchor a ON a.id=m.anchor_id
                    WHERE m.entry_id=s.entry_id AND a.next_scan IS NOT NULL AND m.match_kind='explicit_identity')
                  THEN 'compare_complete_span_and_verify_sense'
                  WHEN EXISTS(SELECT 1 FROM editorial_anchor_match m WHERE m.entry_id=s.entry_id)
                  THEN 'locate_full_entry_and_verify_identity_and_sense'
                  ELSE 'find_source_and_verify_sense' END FROM sense s""")
            assert db.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
            assert not db.execute("PRAGMA foreign_key_check").fetchall()
            assert db.execute("SELECT count(*) FROM sense_text WHERE review_status='reviewed'").fetchone()[0]==0
            assert db.execute("SELECT count(*) FROM entry_source").fetchone()[0]==0
            assert db.execute("SELECT count(*) FROM sense_source").fetchone()[0]==0
            count=lambda query:db.execute(query).fetchone()[0]
            result={"release_status":"EDITORIAL_STAGING_ONLY","headwords":count("SELECT count(DISTINCT search_key) FROM entry"),
              "draft_entries":count("SELECT count(*) FROM entry"),"pending_senses":count("SELECT count(*) FROM editorial_review"),
              "source_documents":count("SELECT count(*) FROM source_document"),
              "anchors":count("SELECT count(*) FROM editorial_anchor"),"complete_span_candidates":count("SELECT count(*) FROM editorial_anchor WHERE next_scan IS NOT NULL"),
              "matched_entries":count("SELECT count(DISTINCT entry_id) FROM editorial_anchor_match"),
              "matches_by_kind":dict(db.execute("SELECT match_kind,count(*) FROM editorial_anchor_match GROUP BY match_kind")),
              "evidence":dict(db.execute("SELECT kind,count(*) FROM editorial_evidence GROUP BY kind")),
              "markers_rechecked_against_ocr":count("SELECT count(*) FROM editorial_evidence WHERE marker_match IS NOT NULL"),
              "markers_matched":count("SELECT count(*) FROM editorial_evidence WHERE marker_match=1"),
              "review_tasks":dict(db.execute("SELECT task,count(*) FROM editorial_review GROUP BY task")),
              "verified_senses":0,"integrity":"ok"}
            # A source number must never map ius broth to the legal draft or vice versa.
            assert db.execute("""SELECT count(*) FROM editorial_anchor a JOIN editorial_anchor_match m ON a.id=m.anchor_id
                JOIN draft_identity d ON d.entry_id=m.entry_id WHERE a.anchor='ius:1' AND d.draft_id='draft-012'""").fetchone()[0]==2
            assert db.execute("""SELECT count(*) FROM editorial_anchor a JOIN editorial_anchor_match m ON a.id=m.anchor_id
                JOIN draft_identity d ON d.entry_id=m.entry_id WHERE a.anchor='ius:2' AND d.draft_id='draft-011'""").fetchone()[0]==2
            return result
    except BaseException:
        db_path.unlink(missing_ok=True)
        raise

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",type=Path);p.add_argument("--report",type=Path);p.add_argument("--ocr-dir",type=Path)
    args=p.parse_args()
    if args.db: result=assemble(args.db,args.ocr_dir)
    else:
        with tempfile.TemporaryDirectory() as d:result=assemble(Path(d)/"review.sqlite",args.ocr_dir)
    if args.report:
        args.report.parent.mkdir(parents=True,exist_ok=True)
        args.report.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()
