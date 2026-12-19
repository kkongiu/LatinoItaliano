#!/usr/bin/env python3
"""Check all isolated B160 entry/sense links against the authorized local XML."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import xml.etree.ElementTree as ET

XML_SHA = "3a5847257eca38dcf8ac334efd7b6e7e26f537a28a2949e208774b862bd8542c"
BODY_SHA = "0155e59ac2472fd17d852299548823897a674aa81be8371b534f9693ae7a5b05"


def tag(node):
    return node.tag.rsplit("}", 1)[-1]


def verify(xml, db):
    with xml.open("rb") as f:
        assert hashlib.file_digest(f, "sha256").hexdigest() == XML_SHA
    raw = xml.read_bytes()
    start = raw.index(b"<text>")
    assert hashlib.sha256(raw[start:]).hexdigest() == BODY_SHA
    for marker in (b"https://creativecommons.org/licenses/by-sa/4.0/",
                   b"https://www.perseus.tufts.edu/", b"offer Perseus any modifications made"):
        assert marker in raw[:start]
    del raw
    with sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True) as conn:
        erows = conn.execute("select x.locator,e.id,e.lemma from entry_source x join entry e on x.entry_id=e.id").fetchall()
        srows = conn.execute("select x.locator,s.id,s.entry_id,s.parent_id,s.label from sense_source x join sense s on x.sense_id=s.id").fetchall()
        assert conn.execute("select count(*) from sense_text t left join sense_source s on t.sense_id=s.sense_id and t.locator=s.locator and t.document_id=s.document_id where s.sense_id is null").fetchone()[0] == 0
        gloss_count = conn.execute("select count(*) from sense_text").fetchone()[0]
    entries = {loc: (eid, lemma) for loc, eid, lemma in erows}
    senses = {loc: (sid,eid,parent,label) for loc,sid,eid,parent,label in srows}
    assert len(entries) == len(erows) == 51596 and len(senses) == len(srows) == 101992
    entry_count = 0
    xml_ids = set()

    def walk(node, loc, eid, parent):
        for i, child in enumerate(node):
            t = tag(child)
            sub = f"{loc}/{t}[{i}]"
            sid = parent
            if t == "sense":
                sid, expected_entry, expected_parent, label = senses.pop(sub)
                assert (eid, parent, child.get("n")) == (expected_entry, expected_parent, label), sub
            walk(child, sub, eid, sid)

    for _, node in ET.iterparse(xml, events=("end",)):
        if tag(node) not in ("entry", "entryFree"):
            continue
        entry_count += 1
        loc = f"entry/{entry_count}"
        eid, expected = entries.pop(loc)
        source_id = node.get("{http://www.w3.org/XML/1998/namespace}id") or node.get("id")
        assert source_id and source_id not in xml_ids, loc
        xml_ids.add(source_id)
        lemma = re.sub(r"\d+$", "", node.get("key", "")).strip()
        if not lemma:
            lemma = next(("".join(n.itertext()).strip() for n in node.iter()
                          if tag(n) == "orth" and "".join(n.itertext()).strip()), "[source headword missing]")
        assert lemma == expected, (loc, lemma, expected)
        walk(node, loc, eid, None)
        node.clear()
    assert not entries and not senses
    return {"authorized_xml_sha256": XML_SHA, "body_sha256": BODY_SHA,
            "source_entry_and_lemma_matches": entry_count, "unique_xml_entry_ids": len(xml_ids),
            "sense_path_parent_and_label_matches": len(srows),
            "draft_glosses_linked_to_verified_senses": gloss_count, "unresolved_locator_count": 0,
            "semantic_review": False, "redistributed": False}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("tei", type=Path)
    p.add_argument("export", type=Path)
    a = p.parse_args()
    print(json.dumps(verify(a.tei, a.export), indent=2))
