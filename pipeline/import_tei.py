#!/usr/bin/env python3
"""Loss-preserving TEI staging import. Not a publishable Italian dictionary."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sqlite3
import tempfile
import xml.etree.ElementTree as ET
from audit_tei_ocr import tag, normalize, metadata, fetch, SOURCES

SCHEMA = Path(__file__).with_name("schema.sql")
STAGING = """
CREATE TABLE tei_entry_raw (
 entry_id INTEGER PRIMARY KEY REFERENCES entry(id) ON DELETE CASCADE,
 source_xml TEXT NOT NULL,
 source_key TEXT NOT NULL,
 source_xml_id TEXT,
 source_entry_type TEXT NOT NULL
);
CREATE TABLE tei_citation_raw (
 id INTEGER PRIMARY KEY,
 entry_id INTEGER NOT NULL REFERENCES entry(id) ON DELETE CASCADE,
 sense_id INTEGER,
 locator TEXT NOT NULL,
 source_xml TEXT NOT NULL,
 FOREIGN KEY(sense_id,entry_id) REFERENCES sense(id,entry_id),
 UNIQUE(entry_id,locator)
);
"""

def key(text):
    return normalize(text).replace("j","i").replace("v","u")

def import_tei(path, output):
    if output.exists():
        raise FileExistsError("Refusing to overwrite database")
    output.parent.mkdir(parents=True,exist_ok=True)
    stats = metadata(path)
    db = sqlite3.connect(output)
    c = db.cursor()
    counts = Counter()
    try:
        db.executescript(SCHEMA.read_text(encoding="utf-8"))
        db.executescript(STAGING)
        c.execute("""INSERT INTO source_document
            (source_key,title,url,version_label,sha256,license_label,attribution)
            VALUES(?,?,?,?,?,?,?)""",
            ("lewis-short-eng1","A Latin Dictionary (Lewis & Short, 1879)",
             SOURCES["ls1"],stats["sha256"],stats["sha256"],"CC BY-SA (version to verify)",
             "Lewis & Short; Perseus Digital Library"))
        doc = c.lastrowid

        def add_entry(e):
            counts["entries"] += 1
            loc = f"entry/{counts['entries']}"
            raw_key = e.get("key","")
            # Retain exact source key and every entry independently.
            head = next(("".join(x.itertext()).strip() for x in e.iter()
                         if tag(x)=="orth" and "".join(x.itertext()).strip()), "")
            # Prefer source headword key; trailing disambiguation digits are not lemma text.
            lemma = re.sub(r"\d+$","",raw_key).strip() or head
            if not lemma:
                counts["headword_missing"] += 1
                lemma = "[source headword missing]"
            c.execute("INSERT INTO entry(lemma,search_key,pos,review_status) VALUES(?,?,?,'imported')",
                      (lemma,key(lemma),"unknown"))
            eid = c.lastrowid
            c.execute("INSERT INTO entry_source VALUES(?,?,?)",(eid,doc,loc))
            c.execute("INSERT INTO tei_entry_raw VALUES(?,?,?,?,?)",
                      (eid,ET.tostring(e,encoding="unicode"),raw_key,
                       e.get("{http://www.w3.org/XML/1998/namespace}id") or e.get("id"),tag(e)))
            sibling_orders = Counter()

            def walk(node, parent_sense, path_parts):
                for i, child in enumerate(node):
                    t = tag(child)
                    child_path = path_parts + (f"{t}[{i}]",)
                    locator = loc + "/" + "/".join(child_path)
                    sid = parent_sense
                    if t == "sense":
                        order = sibling_orders[parent_sense]
                        sibling_orders[parent_sense] += 1
                        c.execute("""INSERT INTO sense(entry_id,parent_id,sort_order,label)
                                     VALUES(?,?,?,?)""",
                                  (eid,parent_sense,order,child.get("n")))
                        sid = c.lastrowid
                        c.execute("INSERT INTO sense_source VALUES(?,?,?)",(sid,doc,locator))
                        counts["senses"] += 1
                    if t == "cit":
                        c.execute("""INSERT INTO tei_citation_raw(entry_id,sense_id,locator,source_xml)
                                     VALUES(?,?,?,?)""",
                                  (eid,sid,locator,ET.tostring(child,encoding="unicode")))
                        counts["citations"] += 1
                    walk(child,sid,child_path)
            walk(e,None,())
        # Current TEI contains top-level entries; detect nested entries rather than silently losing text.
        depth = 0
        for event,e in ET.iterparse(path,events=("start","end")):
            if tag(e) not in ("entry","entryFree"):
                continue
            if event == "start":
                depth += 1
                if depth > 1:
                    raise ValueError("Nested TEI entry; adapt importer before proceeding")
            else:
                add_entry(e)
                depth -= 1
                e.clear()
        if not counts["entries"]:
            raise ValueError("No entries imported")
        db.commit()
        integrity = db.execute("PRAGMA integrity_check").fetchone()[0]
        foreign_errors = db.execute("PRAGMA foreign_key_check").fetchall()
        assert integrity == "ok" and not foreign_errors
        assert db.execute("SELECT COUNT(*) FROM entry").fetchone()[0] == counts["entries"]
        assert db.execute("SELECT COUNT(*) FROM sense").fetchone()[0] == counts["senses"]
        assert db.execute("SELECT COUNT(*) FROM tei_citation_raw").fetchone()[0] == counts["citations"]
        assert db.execute("SELECT COUNT(*) FROM sense_text WHERE lang='it'").fetchone()[0] == 0
        return {"source":stats,"counts":dict(counts),"integrity":integrity,
                "foreign_key_errors":len(foreign_errors),"verified_italian_definitions":0,
                "db_bytes":output.stat().st_size,"status":"staging_only",
                "limitations":["POS/paradigms and text roles not yet parsed.",
                               "No Italian translations or review performed.",
                               "Raw citation XML is not yet a validated quotation.",
                               "Database contains third-party source text; do not distribute."]}
    except BaseException:
        db.close()
        output.unlink(missing_ok=True)
        raise
    finally:
        db.close()

def self_test():
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"fixture.xml"
        path.write_text('<TEI><entryFree key="rēs1" id="a"><sense n="I"><sense n="A"><cit><quote>ex</quote><bibl>A</bibl></cit></sense></sense><sense n="II"/></entryFree><entry key="res2"><sense/></entry></TEI>')
        out=Path(d)/"test.db"
        r=import_tei(path,out)
        assert r["counts"]=={"entries":2,"senses":4,"citations":1}
        with sqlite3.connect(out) as db:
            db.execute("PRAGMA foreign_keys=ON")
            assert db.execute("SELECT COUNT(*) FROM entry WHERE search_key='res'").fetchone()[0]==2
            assert db.execute("SELECT COUNT(*) FROM sense WHERE parent_id IS NOT NULL").fetchone()[0]==1
            try:
                db.execute("INSERT INTO sense(entry_id,parent_id,sort_order) VALUES(2,1,1)")
                raise AssertionError("Cross-entry parent accepted")
            except sqlite3.IntegrityError:
                pass
    print("TEI staging import fixture PASS")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--self-test",action="store_true")
    p.add_argument("--input",type=Path,default=Path("raw/ls1.xml"))
    p.add_argument("--download",action="store_true")
    p.add_argument("--db",type=Path)
    p.add_argument("--report",type=Path)
    args=p.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.db or not args.report:
        p.error("--db and --report required")
    if args.download:
        fetch(SOURCES["ls1"],args.input)
    result=import_tei(args.input,args.db)
    args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    main()
