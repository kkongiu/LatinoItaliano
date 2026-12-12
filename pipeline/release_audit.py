#!/usr/bin/env python3
"""Check an offline SQLite artifact against editorial release requirements.
A passing technical prototype does not imply a release-ready lexicon."""
import argparse
import json
from pathlib import Path
import sqlite3
from license_audit import check_bundle, read_json, ROOT

def audit(path):
    if not path.is_file():raise FileNotFoundError(path)
    uri=path.resolve().as_uri()+"?mode=ro"
    with sqlite3.connect(uri,uri=True) as db:
        tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        mandatory={"entry","sense","sense_text","source_document","entry_source","sense_source","example","form"}
        if not mandatory.issubset(tables):
            return {"release_ready":False,"missing_tables":sorted(mandatory-tables)}
        scalar=lambda q:db.execute(q).fetchone()[0]
        errors={
            "non_reviewed_entries":scalar("SELECT count(*) FROM entry WHERE review_status<>'reviewed'"),
            "entries_without_approved_provenance":scalar("""SELECT count(*) FROM entry e WHERE NOT EXISTS(
                SELECT 1 FROM entry_source es JOIN source_document d ON d.id=es.document_id
                WHERE es.entry_id=e.id AND d.redistribution_status='allowed')"""),
            "non_reviewed_senses":scalar("SELECT count(*) FROM sense WHERE review_status<>'reviewed'"),
            "senses_without_reviewed_italian":scalar("""SELECT count(*) FROM sense s WHERE NOT EXISTS(
                SELECT 1 FROM sense_text t WHERE t.sense_id=s.id AND t.lang='it' AND t.review_status='reviewed')"""),
            "non_reviewed_sense_texts":scalar("SELECT count(*) FROM sense_text WHERE review_status<>'reviewed'"),
            "senses_without_approved_provenance":scalar("""SELECT count(*) FROM sense s WHERE NOT EXISTS(
                SELECT 1 FROM sense_source ss JOIN source_document d ON d.id=ss.document_id
                WHERE ss.sense_id=s.id AND d.redistribution_status='allowed')"""),
            "unapproved_source_documents":scalar("SELECT count(*) FROM source_document WHERE redistribution_status<>'allowed'"),
            "non_reviewed_examples":scalar("SELECT count(*) FROM example WHERE review_status<>'reviewed'"),
            "foreign_key_errors":len(db.execute("PRAGMA foreign_key_check").fetchall()),
            "integrity_errors":0 if scalar("PRAGMA integrity_check")=="ok" else 1,
            "staging_tables":len([t for t in tables if t.endswith("_raw") or t.startswith("kaikki_") or t.endswith("_draft")]),
        }
        total_forms=scalar("SELECT count(*) FROM form")
        errors["forms_without_review"]=total_forms if "form_review" not in tables else scalar("""SELECT count(*) FROM form f
            WHERE NOT EXISTS(SELECT 1 FROM form_review r WHERE r.form_id=f.id AND r.status='reviewed')""")
        total_entries=scalar("SELECT count(*) FROM entry")
        total_senses=scalar("SELECT count(*) FROM sense")
        marker=None
        if "build_metadata" in tables:
            r=db.execute("SELECT value FROM build_metadata WHERE key='release_status'").fetchone()
            marker=r[0] if r else None
        counts={"entries":total_entries,"senses":total_senses,"forms":total_forms}
        release_ready=(total_entries>0 and total_senses>0 and marker=="RELEASE_CANDIDATE" and not any(errors.values()))
        return {"release_ready":release_ready,"counts":counts,"release_status":marker,
                "checks":errors,"limitations":["Metadata flags alone cannot prove independent philological review or legal clearance.",
                 "Separate editorial quality, coverage, accessibility, device and distribution gates remain required."]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",type=Path,required=True)
    p.add_argument("--expect-blocked",action="store_true")
    p.add_argument("--bundle",type=Path,help="Directory containing the lexical bundle manifest and this DB")
    p.add_argument("--channel",choices=["github","direct","google-play","app-store"])
    args=p.parse_args()
    result=audit(args.db)
    if not args.expect_blocked:
        try:
            if args.bundle is None or args.channel is None:
                raise ValueError("release requires --bundle and --channel")
            manifest=read_json(args.bundle/"manifest.json")
            if args.db.resolve() not in {(args.bundle/c["path"]).resolve() for c in manifest["components"]}:
                raise ValueError("audited database is not a bundle component")
            result["license_gate"]=check_bundle(args.bundle,read_json(ROOT/"data/licenses/source-registry.json"),args.channel)
        except (ValueError,KeyError,TypeError,OSError,sqlite3.Error) as e:
            result["license_gate"]={"metadata_gate_pass":False,"error":str(e)}
            result["release_ready"]=False
    print(json.dumps(result,ensure_ascii=False,indent=2))
    if args.expect_blocked:
        if result["release_ready"]:raise SystemExit("ERROR: demo unexpectedly passed release gate")
    elif not result["release_ready"]:raise SystemExit(2)
if __name__=="__main__":main()
