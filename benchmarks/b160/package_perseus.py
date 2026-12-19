#!/usr/bin/env python3
"""Build a standalone, local-only B161 data candidate from the audited B160 lane."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
from urllib.parse import quote

from lxml import etree

from verify_authorized_tei import verify, XML_SHA, BODY_SHA

INPUT = "1bd51f489c557563ab07dad55a5b68c3b74afe9cb11d572bfce4ccae524729ff"
PIN = "1c34cdf756c63cf37db61bd366d733431dbd7aa0"
NAV = f"https://github.com/PerseusDL/lexica/blob/{PIN}/CTS_XML_TEI/perseus/pdllex/lat/ls/lat.ls.perseus-eng1.xml"
CC = "https://creativecommons.org/licenses/by-sa/4.0/"
PERSEUS = "https://www.perseus.tufts.edu/"
CREDIT = "Charlton T. Lewis and Charles Short, A Latin Dictionary (1879); Perseus Digital Library, Tufts University."
README = """# Lewis & Short / Perseus component — B161 local candidate

Charlton T. Lewis and Charles Short, *A Latin Dictionary* (1879).
Machine-readable edition: [Perseus Digital Library, Tufts University](https://www.perseus.tufts.edu/).

This separately packaged source-derived dataset is offered under
[Creative Commons Attribution-ShareAlike 4.0 International](https://creativecommons.org/licenses/by-sa/4.0/);
see LICENSE.txt. No noncommercial condition applies to this component.
The schema contains source identity, entry and sense tables and locators, and Italian
machine-produced **draft** glosses. Changes include structured extraction, normalized lookup keys,
machine translation, and selective omissions. There is no claim of endorsement or editorial verification.
The base import omitted all unrelated source lanes, citations, morphology, and mixed-source POS enrichment;
567 flagged glosses and 7,590 unglossed senses are distinguished in the manifest.

The authorized TEI snapshot and original imported snapshot have distinct headers.
The manifest pins them by distinct checksums and identifies their byte-identical lexical body.
The public reference URL is for traceability, not the authorized-header copy.
Use entry_traceback for the TEI entry's XML ID and internal path; use sense_source for the exact nested sense path.
The linked public Perseus page is a headword reference, not a proof of identity across homonyms.
The XML ID and ordinal are the immutable identity.

This candidate is not yet a release. Before distribution, keep this ZIP independently available
under its own license and make the modified data and transformations available to Perseus.
Do not place it under the separate noncommercial terms for the original dictionary or its software.
"""


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def entry_rows(xml):
    # No DTD resolution, entity dereferences or network access.
    for i, (_, node) in enumerate(etree.iterparse(str(xml), events=("end",),
                                                 tag=("entry", "entryFree"),
                                                 load_dtd=False, no_network=True, resolve_entities=False), 1):
        key = node.get("key") or ""
        xmlid = node.get("{http://www.w3.org/XML/1998/namespace}id") or node.get("id")
        assert xmlid
        href = (f"{PERSEUS}hopper/text?doc=Perseus:text:1999.04.0059:entry={quote(key, safe='')}"
                if key else PERSEUS)
        yield f"entry/{i}", xmlid, key, href
        node.clear()
        while node.getprevious() is not None:
            del node.getparent()[0]


def build(xml, source, full_license, output):
    if digest(source) != INPUT:
        raise ValueError("Unrecognized B160 input")
    raw_license = full_license.read_text()
    if not raw_license.startswith("Attribution-ShareAlike 4.0 International") or "Section 8" not in raw_license:
        raise ValueError("The complete standalone BY-SA 4.0 text is required")
    if output.exists():
        raise FileExistsError(output)
    evidence = verify(xml, source)
    output.mkdir()
    target = output / "perseus.sqlite"
    shutil.copyfile(source, target)
    with sqlite3.connect(target, uri=True) as db:
        db.execute("pragma foreign_keys=on")
        db.execute("attach database ? as original", (source.resolve().as_uri() + "?mode=ro",))
        db.execute("""create table entry_traceback(
            entry_id integer primary key references entry(id), xml_id text not null unique,
            source_key text not null, source_path text not null unique, public_reference text not null
        )""")
        locators = {loc: eid for loc, eid in db.execute("select locator,entry_id from entry_source")}
        db.executemany("insert into entry_traceback values(?,?,?,?,?)",
                       ((locators.pop(loc), xmlid, key, loc, href)
                        for loc, xmlid, key, href in entry_rows(xml)))
        assert not locators
        db.execute("""update source_document set url=?, version_label=?, sha256=?,
            license_label=?, attribution=? where source_key='perseus-ls' and redistribution_status='pending'""",
                   (PERSEUS, "authorized TEI (local header) / lexical body matches pinned import",
                    XML_SHA, "CC BY-SA 4.0", CREDIT))
        assert db.execute("select changes()").fetchone()[0] == 1
        for t in ("entry", "sense", "entry_source", "sense_source", "sense_text"):
            for lhs, rhs in (("main","original"),("original","main")):
                assert db.execute(f"select 1 from (select * from {lhs}.{t} except select * from {rhs}.{t}) limit 1").fetchone() is None
        assert db.execute("pragma quick_check").fetchall() == [("ok",)]
        assert db.execute("pragma foreign_key_check").fetchall() == []
        report = {"staging_only": True, "tracebacks": evidence["unique_xml_entry_ids"],
                  "unchanged_lexical_tables": 5, "unresolved": 0, "tests": {}}
        for q in ["amo", "res", "bellum", "sum", "nonexistentxxx"]:
            args = (q,)
            direct = """select e.id from entry e join entry_traceback x on x.entry_id=e.id
                         where e.search_key=? order by e.id"""
            d = db.execute(direct,args).fetchall()
            assert d == db.execute("select id from original.entry where search_key=? order by id", args).fetchall()
            assert bool(d) == (q != "nonexistentxxx")
            report["tests"][q] = len(d)
        assert db.execute("select count(*) from entry_traceback where public_reference not like ?", (PERSEUS+"%",)).fetchone()[0] == 0
    (output / "ATTRIBUTION.md").write_text(README)
    (output / "LICENSE.txt").write_text(raw_license)
    manifest = {
        "component":"LatinoItaliano Perseus / Lewis & Short", "version":"B161-local",
        "status":"pending_distribution_and_editorial_review", "license":"CC-BY-SA-4.0",
        "license_url":CC, "attribution":CREDIT, "source_site":PERSEUS, "public_reference_copy":NAV,
        "public_reference_copy_note":"same lexical body; not the authorized-header snapshot",
        "authorized_xml_sha256":XML_SHA, "lexical_body_sha256":BODY_SHA,
        "original_import_xml_sha256":"421782f2b444f2705077745e7b0455314bb0ebaee3d66acf0110f88e4b5a121c",
        "code_revision_base":"5d0283ed262269097ab89df031dc4918ede1b617",
        "transformation":"benchmarks/b160/package_perseus.py",
        "entries":51596, "senses":101992, "italian_draft_glosses":223081,
        "quarantined_glosses":567, "senses_without_gloss":7590,
        "files":{f.name:{"bytes":f.stat().st_size,"sha256":digest(f)}
                 for f in sorted(output.iterdir())}}
    (output / "manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n")
    return report


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("authorized_xml","b160_export","license","output"):
        p.add_argument(n,type=Path)
    a=p.parse_args()
    print(json.dumps(build(a.authorized_xml,a.b160_export,a.license,a.output),indent=2))
