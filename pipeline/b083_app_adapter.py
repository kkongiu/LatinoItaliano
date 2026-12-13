#!/usr/bin/env python3
"""Build a compact app-specific copy, preserving separate morphology identities."""
import argparse,sqlite3,json
from pathlib import Path
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--db",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    a=p.parse_args()
    with sqlite3.connect(a.db) as db:
        db.execute("PRAGMA foreign_keys=ON")
        scalar=lambda q:db.execute(q).fetchone()[0]
        # Compact only the app copy; full evidence is reproducible with B081.
        db.executescript("""
        CREATE INDEX IF NOT EXISTS morph_entry_reverse ON morphology_entry_candidate(entry_id,lexeme);
        CREATE INDEX IF NOT EXISTS sense_text_sense_lookup ON sense_text(sense_id,lang);
        CREATE INDEX IF NOT EXISTS sense_entry_lookup ON sense(entry_id);
        CREATE INDEX IF NOT EXISTS citation_entry_lookup ON citation_candidate(entry_id);
        CREATE INDEX IF NOT EXISTS entry_length_lookup ON entry(length(search_key));
        CREATE TABLE app_morphology_entry(lexeme TEXT PRIMARY KEY REFERENCES morphology_lexeme(id),entry_id INTEGER UNIQUE NOT NULL REFERENCES entry(id));
        """)
        start=scalar("SELECT max(id) FROM entry")
        for i,(ident,lemma,k,pos) in enumerate(db.execute("SELECT id,lemma_candidate,search_key,pos FROM morphology_lexeme ORDER BY id"),1):
            eid=start+i
            # Source identity may have a non-single-word lemma or homonym suffix.
            # Keep it accessible by inflected forms, without inventing a lexical match.
            lemma=lemma or ident
            k=k or lemma.casefold().strip() or ident
            db.execute("INSERT INTO entry(id,lemma,search_key,pos,paradigm,review_status) VALUES(?,?,?,?,?,'draft')",(eid,lemma,k,{"verb":"verbo","noun":"sostantivo"}.get(pos,pos),"Paradigma LatInfLexi (candidato)"))
            db.execute("INSERT INTO app_morphology_entry VALUES(?,?)",(ident,eid))
        db.executescript("""
        CREATE VIEW app_morphology_lookup AS
        SELECT x.entry_id,f.surface,f.search_key,f.cell AS analysis_code,c.ud,c.unimorph,f.frequency
        FROM morphology_form f JOIN app_morphology_entry x ON x.lexeme=f.lexeme JOIN morphology_cell c ON c.id=f.cell;
        CREATE VIEW app_morphology_link AS
        SELECT x.entry_id AS paradigm_id,c.entry_id FROM morphology_entry_candidate c JOIN app_morphology_entry x ON x.lexeme=c.lexeme;
        """)
        # No copying candidate matches into verified dictionary entries.
        stats={"paradigm_entries":scalar("SELECT count(*) FROM app_morphology_entry"),
        "searchable_morphology_rows":scalar("SELECT count(*) FROM app_morphology_lookup"),
        "candidate_links":scalar("SELECT count(*) FROM app_morphology_link"),
        "lexical_entries":start,"original_forms":scalar("SELECT count(*) FROM form")}
        if stats["searchable_morphology_rows"]!=scalar("SELECT count(*) FROM morphology_form"):
            raise ValueError("Unmapped morphology: "+str(db.execute("SELECT f.lexeme,count(*) FROM morphology_form f LEFT JOIN app_morphology_entry x ON x.lexeme=f.lexeme WHERE x.entry_id IS NULL GROUP BY f.lexeme LIMIT 20").fetchall()))
        if db.execute("PRAGMA foreign_key_check").fetchone():raise ValueError("Foreign key failure")
        db.execute("UPDATE build_metadata SET value='b083-experimental' WHERE key='demo_version'")
        db.commit()
        db.execute("VACUUM")
        if scalar("PRAGMA integrity_check")!="ok":raise ValueError("Integrity failure")
    stats["db_bytes"]=a.db.stat().st_size
    stats["status"]="EXPERIMENTAL_ONLY"
    a.report.write_text(json.dumps(stats,indent=2)+"\n")
    print(json.dumps(stats,indent=2))
if __name__=="__main__":main()
