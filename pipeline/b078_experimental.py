#!/usr/bin/env python3
"""Experimental app-compatible database. Never marks automatic data reviewed."""
import argparse,json,sqlite3,time,re,xml.etree.ElementTree as ET
from pathlib import Path
from build_b070 import build
from import_tei import key
from audit_tei_ocr import tag
from release_audit import audit

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--evidence",type=Path,required=True)
    p.add_argument("--drafts",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    a=p.parse_args()
    build(a.output)
    with sqlite3.connect(a.output) as db:
        db.execute("PRAGMA foreign_keys=ON")
        for alias,path in (("ls",a.evidence/"ls.sqlite"),("lila",a.evidence/"lila.sqlite"),("tr",a.drafts)):
            db.execute("ATTACH DATABASE ? AS "+alias,(path.resolve().as_uri()+"?mode=ro",))
        scalar=lambda q:db.execute(q).fetchone()[0]
        base=scalar("SELECT count(*) FROM entry")
        offset=scalar("SELECT max(id) FROM entry")
        soff=scalar("SELECT max(id) FROM sense")
        doc=db.execute("""INSERT INTO source_document(source_key,title,url,version_label,sha256,license_label,attribution)
          VALUES('perseus-ls','Lewis & Short (1879)','https://github.com/PerseusDL/lexica','1c34cdf756c63cf37db61bd366d733431dbd7aa0','421782f2b444f2705077745e7b0455314bb0ebaee3d66acf0110f88e4b5a121c','CC BY-SA; adapted drafts CC BY-SA 4.0','Perseus Digital Library; Lewis & Short')""").lastrowid
        # Keep the original editorial entries and each source homonym independent.
        db.execute("""INSERT INTO entry(id,lemma,search_key,pos,review_status)
          SELECT id+?,lemma,search_key,pos,'draft' FROM ls.entry ORDER BY id""",(offset,))
        db.execute("INSERT INTO entry_source SELECT entry_id+?, ?,locator FROM ls.entry_source",(offset,doc))
        # Source sense IDs are assigned in preorder; parent always precedes child.
        db.execute("""INSERT INTO sense(id,entry_id,parent_id,sort_order,label,review_status)
          SELECT id+?,entry_id+?,CASE WHEN parent_id IS NULL THEN NULL ELSE parent_id+? END,sort_order,label,'draft'
          FROM ls.sense ORDER BY id""",(soff,offset,soff))
        db.execute("INSERT INTO sense_source SELECT sense_id+?, ?,locator FROM ls.sense_source",(soff,doc))
        db.execute("""CREATE TABLE machine_translation_review(
          sense_text_id INTEGER PRIMARY KEY REFERENCES sense_text(id), source_hash TEXT NOT NULL, flags TEXT NOT NULL)""")
        for sid,loc,h,t,flags in db.execute("""SELECT a.sense_id,a.locator,d.source_sha256,d.italian,d.flags
          FROM tr.association a JOIN tr.draft d USING(source_sha256) ORDER BY a.sense_id,a.ordinal"""):
            tid=db.execute("""INSERT INTO sense_text(sense_id,lang,text,text_role,review_status,document_id,locator)
              VALUES(?,'it',?,'translation','draft',?,?)""",(sid+soff,t,doc,loc)).lastrowid
            db.execute("INSERT INTO machine_translation_review VALUES(?,?,?)",(tid,h,flags))
        # B074.4/5: explicit review queue, no invented repairs or glosses.
        db.execute("""CREATE TABLE recovery_queue AS SELECT s.id AS source_sense_id,
          CASE WHEN EXISTS(SELECT 1 FROM tr.association a JOIN tr.draft d USING(source_sha256)
          WHERE a.sense_id=s.id AND d.flags<>'') THEN 'FLAGGED_DRAFT' ELSE 'NO_EXTRACTED_GLOSS' END AS reason
          FROM ls.sense s WHERE NOT EXISTS(SELECT 1 FROM tr.association a WHERE a.sense_id=s.id)
          OR EXISTS(SELECT 1 FROM tr.association a JOIN tr.draft d USING(source_sha256) WHERE a.sense_id=s.id AND d.flags<>'')""")
        # B075: source-attested spelling forms only, not inferred inflections.
        db.execute("""CREATE TABLE source_spelling_candidate AS
          SELECT DISTINCT c.ls_entry_id+? AS entry_id,w.text AS surface,w.search_key,w.id AS lila_identity
          FROM lila.cross_source c JOIN lila.written w ON w.id=c.lila_id
          WHERE w.search_key IS NOT NULL""",(offset,))
        db.execute("CREATE INDEX spelling_candidate_key ON source_spelling_candidate(search_key)")
        # B076: preserve bibliographic evidence separately, not verified examples.
        db.execute("""CREATE TABLE citation_candidate(id INTEGER PRIMARY KEY,entry_id INTEGER NOT NULL REFERENCES entry(id),
          sense_id INTEGER REFERENCES sense(id),locator TEXT NOT NULL,bibliography TEXT,quotation TEXT)""")
        # ElementTree serialization includes tail text; wrap the fragment to parse it safely.
        assert ET.fromstring("<fragment><cit><quote>amo</quote></cit> tail</fragment>").find("cit") is not None
        for cid,eid,sid,loc,raw in db.execute("SELECT id,entry_id,sense_id,locator,source_xml FROM ls.tei_citation_raw"):
            node=ET.fromstring("<fragment>"+raw+"</fragment>")
            def extract(name):
                return " | ".join(" ".join("".join(x.itertext()).split()) for x in node.iter() if tag(x)==name) or None
            db.execute("INSERT INTO citation_candidate VALUES(?,?,?,?,?,?)",(cid,eid+offset,sid+soff if sid else None,loc,extract("bibl"),extract("quote")))
        db.execute("UPDATE build_metadata SET value='DEMONSTRATION_ONLY' WHERE key='release_status'")
        db.execute("UPDATE build_metadata SET value='b078-experimental-drafts' WHERE key='demo_version'")
        if scalar("PRAGMA integrity_check")!="ok" or db.execute("PRAGMA foreign_key_check").fetchone():
            raise ValueError("Database integrity failed")
        if scalar("SELECT count(*) FROM machine_translation_review")!=scalar("SELECT count(*) FROM tr.association"):
            raise ValueError("Translation count mismatch")
        if scalar("SELECT count(*) FROM entry")!=base+scalar("SELECT count(*) FROM ls.entry"):
            raise ValueError("Entry reconciliation failed")
        stats={k:scalar(q) for k,q in {
          "keys":"SELECT count(DISTINCT search_key) FROM entry",
          "entries":"SELECT count(*) FROM entry",
          "senses":"SELECT count(*) FROM sense",
          "italian_texts":"SELECT count(*) FROM sense_text WHERE lang='it'",
          "machine_drafts":"SELECT count(*) FROM machine_translation_review",
          "review_queue":"SELECT count(*) FROM recovery_queue",
          "missing_gloss_senses":"SELECT count(*) FROM recovery_queue WHERE reason='NO_EXTRACTED_GLOSS'",
          "forms":"SELECT count(*) FROM form",
          "spelling_candidates":"SELECT count(*) FROM source_spelling_candidate",
          "citation_candidates":"SELECT count(*) FROM citation_candidate",
          "bibliography_candidates":"SELECT count(*) FROM citation_candidate WHERE bibliography IS NOT NULL",
          "verified_new_translations":"SELECT count(*) FROM machine_translation_review r JOIN sense_text t ON t.id=r.sense_text_id WHERE t.review_status='reviewed'"
        }.items()}
        start=time.perf_counter()
        for word in ("amo","rosa","sum","bellum","res")*100:
            db.execute("SELECT id FROM entry WHERE search_key=?",(key(word),)).fetchall()
        stats["500_exact_queries_ms"]=round((time.perf_counter()-start)*1000,2)
    result={"status":"EXPERIMENTAL_ONLY","counts":stats,"release_audit":audit(a.output),
      "limitations":["No semantic corrections or new inflection paradigms validated.",
      "Spelling coincidences do not establish identity; not added as analyzed forms.",
      "Citation candidates not verified against author/work/edition.",
      "No public deployment; editorial gate remains blocked."]}
    if result["release_audit"]["release_ready"]:raise ValueError("Unexpected release approval")
    a.report.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
if __name__=="__main__":
    main()
