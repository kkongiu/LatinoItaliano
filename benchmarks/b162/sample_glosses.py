#!/usr/bin/env python3
"""Read-only, deterministic B162 lexical review worksheet. Never commit worksheet text."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256, file_digest
import json
import re
from pathlib import Path
import sqlite3
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "b160"))
from export_b160 import contaminated
from verify_authorized_tei import XML_SHA, tag

B130_SHA = "681b6646053c7d9c2bc17864736b15ccf9d9388f67f7ef839d7ef9f97084796d"
SEED = "B162-preserved-sample-v1"
# Reproduce the marked-English-unit extractor from B074 (7d7e64f).
SKIP = {"cit", "quote", "bibl", "ref", "sense", "orth", "gramGrp", "etym", "note"}
GLOSS = {"hi", "gloss", "def", "tr"}
DRAFT_LOOKUP = """
select t.id, t.text, t.locator, s.id, e.lemma, y.source_hash, y.flags
from sense_text t join sense_source x using(sense_id,document_id,locator)
join sense s on s.id=t.sense_id join entry e on e.id=s.entry_id
left join machine_translation_review y on y.sense_text_id=t.id
where t.document_id=1 and t.lang='it' and t.review_status='draft' and t.text_role='translation'
order by t.id
"""


def digest(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def rank_key(row, seed=SEED):
    return sha256(f"{seed}/{row['id']}".encode()).digest()


def compact(text):
    return " ".join(text.split())


def local_text(node):
    # Exclude nested senses, whose glosses have separate locators.
    for fragment in (node.text,):
        if fragment:
            yield fragment
    for child in node:
        if tag(child) != "sense":
            yield from local_text(child)
        if child.tail:
            yield child.tail


def marked_units(node):
    for child in node:
        kind = tag(child)
        if kind in SKIP:
            continue
        if kind not in GLOSS:
            yield from marked_units(child)
            continue
        if kind == "hi" and child.get("rend", "").lower() not in ("ital", "italic", "italics", "i"):
            continue
        lang = child.get("{http://www.w3.org/XML/1998/namespace}lang", child.get("lang", ""))
        if lang and lang not in ("en", "eng"):
            continue
        if any(tag(x) in SKIP for x in child.iter() if x is not child):
            continue
        text = compact("".join(child.itertext()))
        if text and any(c.isalpha() for c in text):
            yield text


def contamination_signals(text):
    """High-specificity review triggers, not a classifier or release whitelist."""
    hits = set()
    if re.search(r"city name\s*\(optional, probably does not need a translation\)", text, re.I):
        hits.add("translator_instruction")
    if re.search(r"@title\s*:", text, re.I):
        hits.add("metadata_marker")
    tokens = re.findall(r"[^\W\d_]+", text.casefold())
    for period in range(1, 5):
        for i in range(len(tokens) - 8 * period + 1):
            segment = tokens[i:i+period]
            if tokens[i:i+8*period] == segment * 8:
                hits.add("eightfold_token_loop")
                return hits
    return hits


def source_context(xml, locators):
    hit = {}
    pending = defaultdict(set)
    for loc in locators:
        pending[loc.split("/")[1]].add(loc)

    def visit(node, path, selected, xml_id):
        if path in selected:
            hit[path] = {"xml_id": xml_id, "scope": compact(" ".join(local_text(node))),
                         "units": sorted(set(marked_units(node)))}
        for i, sub in enumerate(node):
            visit(sub, f"{path}/{tag(sub)}[{i}]", selected, xml_id)

    ordinal = 0
    for _, node in ET.iterparse(xml, events=("end",)):
        if tag(node) not in ("entry", "entryFree"):
            continue
        ordinal += 1
        ordinal_key = str(ordinal)
        selected = pending.pop(ordinal_key, None)
        if selected:
            xml_id = node.get("id") or node.get("{http://www.w3.org/XML/1998/namespace}id")
            if not xml_id:
                raise ValueError(f"No source ID for entry {ordinal}")
            visit(node, f"entry/{ordinal}", selected, xml_id)
        node.clear()
    if set(hit) != set(locators):
        raise ValueError("Selected sense paths failed to resolve")
    return hit


def choose(dbpath, xml, per_stratum, *, seed=SEED, excluded_entries=frozenset()):
    if digest(dbpath) != B130_SHA or digest(xml) != XML_SHA:
        raise ValueError("B162 takes the pinned B130 and authorized TEI snapshots")
    counts, population, signal_counts = Counter(), defaultdict(list), defaultdict(Counter)
    with sqlite3.connect(dbpath.resolve().as_uri() + "?mode=ro", uri=True) as db:
        recovery = defaultdict(set)
        for sid, loc, text, kind in db.execute("""
            select a.sense_id,a.locator,c.italian,c.kind
            from recovery_association a join recovery_candidate c using(hash,kind)
        """):
            recovery[sid, loc, text].add(kind)
        for rid, text, loc, sid, lemma, source_hash, flags in db.execute(DRAFT_LOOKUP):
            if contaminated(text):
                counts["quarantined"] += 1
                continue
            kinds = sorted(recovery.get((sid, loc, text), ()))
            if source_hash is not None:
                cohort = "first_flagged" if flags and flags.strip() else "first_unflagged"
            elif kinds:
                cohort = "recovered"
            else:
                counts["untraced"] += 1
                continue
            counts[cohort] += 1
            signals = contamination_signals(text)
            if signals:
                signal_counts[cohort]["any"] += 1
                signal_counts[cohort].update(signals)
            population[cohort].append(dict(id=rid, text=text, locator=loc, lemma=lemma,
                                           flags=flags, recovery=kinds, source_hash=source_hash))
    if sum(counts.values()) != 223648 or counts["quarantined"] != 567 or counts["untraced"]:
        raise ValueError(f"Unexpected population: {counts}")
    selected = {}
    for cohort, members in sorted(population.items()):
        eligible = (r for r in members if r["locator"].split("/")[1] not in excluded_entries)
        selected[cohort] = sorted(eligible, key=lambda r: rank_key(r, seed))[:per_stratum]
        if len(selected[cohort]) != per_stratum:
            raise ValueError(f"Too few eligible rows in {cohort}")
    locators = {row["locator"] for rows in selected.values() for row in rows}
    pairs = source_context(xml, locators)
    for rows in selected.values():
        for row in rows:
            row.update(pairs[row["locator"]])
            row["matched_source_units"] = [u for u in row["units"]
                if sha256(u.encode()).hexdigest() == row["source_hash"]]
    return {"seed": seed, "population": dict(counts), "signal_counts": {k: dict(v) for k, v in signal_counts.items()}, "rows": selected,
            "note": "First-pass exact unit only where the stored SHA matches. Recovery scope is the exact TEI sense, excluding nested senses. No implied semantic approval."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("b130_db", type=Path)
    parser.add_argument("authorized_xml", type=Path)
    parser.add_argument("worksheet", type=Path)
    parser.add_argument("--per-stratum", type=int, default=12, choices=range(1, 101))
    args = parser.parse_args()
    result = choose(args.b130_db, args.authorized_xml, args.per_stratum)
    with args.worksheet.open("x", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(json.dumps({"population": result["population"], "signal_counts": result["signal_counts"],
                      "selected_ids": {k: [r["id"] for r in v] for k, v in result["rows"].items()}}))


if __name__ == "__main__":
    main()
