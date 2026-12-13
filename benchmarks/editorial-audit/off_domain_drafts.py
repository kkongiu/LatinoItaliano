"""Read-only inventory of repeated off-domain Italian draft translations."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sqlite3

CODE = re.compile(r"\b[0-9][A-E][0-9]{3}(?:\.[a-z])?\b", re.I)


def is_candidate(text):
    return len(CODE.findall(text)) >= 3


def audit(db):
    matches = []
    total = 0
    sql = """SELECT t.id,t.sense_id,e.id,e.lemma,t.text,t.review_status,t.document_id
      FROM sense_text t JOIN sense s ON s.id=t.sense_id JOIN entry e ON e.id=s.entry_id
      WHERE t.lang='it' ORDER BY t.id"""
    for row_id, sense_id, entry_id, lemma, text, state, document_id in db.execute(sql):
        total += 1
        if not is_candidate(text):
            continue
        matches.append(dict(row_id=row_id, sense_id=sense_id, entry_id=entry_id, lemma=lemma,
                            status=state, document_id=document_id,
                            text_sha256=hashlib.sha256(text.encode()).hexdigest()))
    return dict(italian_rows=total, candidate_rows=len(matches),
                candidate_senses=len({x["sense_id"] for x in matches}),
                distinct_lemmas=len({x["lemma"] for x in matches}),
                text_groups=Counter(x["text_sha256"] for x in matches),
                status_counts=Counter(x["status"] for x in matches),
                rows=matches)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path)
    p = parser.parse_args()
    with sqlite3.connect(p.database.resolve().as_uri() + "?mode=ro", uri=True) as db:
        db.execute("PRAGMA query_only=ON")
        print(json.dumps(audit(db), ensure_ascii=False, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
