#!/usr/bin/env python3
"""Read-only triage of original editorial identities; never validates analyses or inserts aliases."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sqlite3

from import_tei import key

HEAD = re.compile(r"^\s*([^\W\d_]+)\s*,", re.UNICODE)
TARGET = re.compile(
    r"\b(rinvio a|variante di|comparativo di|superlativo di|plurale di|participio di)\s+([^\W\d_]+)(?=[\s,;).]|$)",
    re.IGNORECASE,
)
NONCANONICAL = re.compile(r"\b(?:comparativo|superlativo|forma di consultazione|forma flessa)\b", re.IGNORECASE)
CATEGORIES = re.compile(
    r"\b(?:sostantivo|aggettivo|avverbio|congiunzione|preposizione|pronome|verbo|interiezione|numerale|particella)\b",
    re.IGNORECASE,
)


def audit(rows):
    by_key = defaultdict(list)
    by_id = {}
    counts = Counter()
    flags = defaultdict(dict)
    edges = defaultdict(set)
    for ident, lemma, stored_key, pos, paradigm in rows:
        if ident in by_id:
            raise ValueError(f"duplicate draft ID: {ident}")
        by_id[ident] = (lemma, pos, paradigm)
        by_key[stored_key].append(ident)
        if key(lemma) != stored_key:
            flags[ident]["key_mismatch"] = True

    for ident, (lemma, pos, paradigm) in by_id.items():
        matches = sorted({(m[0].lower(), key(m[1])) for s in (pos, paradigm) for m in TARGET.findall(s)})
        if matches:
            links = []
            for rel, target in matches:
                ids = sorted(by_key.get(target, []))
                state = ("self" if ident in ids else
                         "unique_candidate" if len(ids) == 1 else "ambiguous" if ids else "missing")
                links.append({"relation": rel, "target_key": target, "state": state, "candidate_ids": ids})
                if state == "unique_candidate":
                    edges[ident].add(ids[0])
                counts["explicit_" + state] += 1
            flags[ident]["explicit_links"] = links
        elif NONCANONICAL.search(pos + " " + paradigm):
            flags[ident]["marked_form_without_target"] = True
        match = HEAD.match(paradigm)
        if match and key(match[1]) != key(lemma):
            flags[ident]["paradigm_head_mismatch"] = key(match[1])
        cats = sorted(set(CATEGORIES.findall(pos.lower())))
        if len(cats) > 1:
            flags[ident]["multiple_pos_labels"] = cats
    # True cycles among uniquely resolved candidates only. Ambiguous targets are not edges.
    cyclic = set()
    for start in edges:
        def returns(node):
            pending = list(edges.get(node, ()))
            seen = set()
            while pending:
                n = pending.pop()
                if n == start:
                    return True
                if n not in seen:
                    seen.add(n)
                    pending.extend(edges.get(n, ()))
            return False
        if returns(start):
            cyclic.add(start)
    for ident in cyclic:
        flags[ident]["reference_cycle"] = True

    for details in flags.values():
        counts.update(details.keys())
    return {"keys": len(by_key), "draft_identities": len(by_id),
            "identities_with_heuristic_flags": len(flags),
            "counts": dict(sorted(counts.items())), "flags": dict(sorted(flags.items())),
            "status": "triage_only_no_validation"}


def audit_database(path):
    if not path.is_file():
        raise FileNotFoundError(path)
    with sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True) as db:
        integrity = db.execute("PRAGMA quick_check").fetchall()
        if integrity != [("ok",)]:
            raise ValueError("invalid SQLite snapshot")
        rows = db.execute("""
            SELECT d.draft_id,e.lemma,e.search_key,e.pos,e.paradigm
            FROM draft_identity d JOIN entry e ON e.id=d.entry_id
            WHERE e.review_status='draft' ORDER BY d.draft_id
        """).fetchall()
        expected = db.execute("SELECT COUNT(*) FROM entry").fetchone()[0]
        if len(rows) != expected or not rows:
            raise ValueError("expected every entry to be an identified editorial draft")
    return audit(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(audit_database(args.db), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
