#!/usr/bin/env python3
"""B071: ephemeral source acquisition and aggregate inventory comparison.
No release export, no external source text in logs or artifacts.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import tempfile
import xml.etree.ElementTree as ET
from rdflib import Graph, URIRef, Literal, RDF, RDFS, Namespace
from audit_tei_ocr import fetch, tag
from import_tei import key

ROOT = Path(__file__).resolve().parents[1]
LILA = Namespace("http://lila-erc.eu/ontologies/lila/")
ONTOLEX = Namespace("http://www.w3.org/ns/lemon/ontolex#")
PREFIX = "http://lila-erc.eu/data/id/lemma/"
EXCLUDED_POS = {LILA.proper_noun, LILA.punctuation, LILA.symbol}

def candidate(text):
    k = key(text)
    return k if k and k.isalpha() else None

def hashes(path):
    size = path.stat().st_size
    sha1 = hashlib.sha1(("blob %d\0" % size).encode())
    sha256 = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            sha1.update(chunk)
            sha256.update(chunk)
    return {"bytes": size, "git_blob_sha1": sha1.hexdigest(), "sha256": sha256.hexdigest()}

def acquire(spec, folder):
    base = "https://raw.githubusercontent.com/{repository}/{revision}/".format(**spec)
    path = folder / (spec["key"] + Path(spec["path"]).suffix)
    fetch(base + spec["path"], path)
    digest = hashes(path)
    for field in ("bytes", "git_blob_sha1", "sha256"):
        if field in spec and spec[field] != digest[field]:
            raise ValueError("Pinned snapshot mismatch: " + spec["key"] + " " + field)
    result = {"source": spec["key"], "url": base + spec["path"],
              "revision": spec["revision"], "declared_license": spec["license"],
              "attribution": spec["attribution"], "approval": "pending", **digest}
    if "license_path" in spec:
        lp = folder / (spec["key"] + "-LICENSE")
        fetch(base + spec["license_path"], lp)
        ld = hashes(lp)
        if ld["git_blob_sha1"] != spec["license_git_blob_sha1"]:
            raise ValueError("Pinned license mismatch: " + spec["key"])
        result.update(license_url=base + spec["license_path"], license_hashes=ld)
    return path, result

class InventoryGraph(Graph):
    """Retain only triples needed for counts; do not retain entire RDF graph."""
    def add(self, triple):
        s, p, o = triple
        if isinstance(s, URIRef) and str(s).startswith(PREFIX):
            if (p == RDF.type and o in (LILA.Lemma, LILA.Hypolemma)) or p in (
                    RDFS.label, LILA.hasPOS, ONTOLEX.writtenRep, LILA.lemmaVariant):
                super().add(triple)
        return self

def lila_inventory(path):
    graph = InventoryGraph()
    graph.parse(path, format="turtle")
    identities = set(graph.subjects(RDF.type, LILA.Lemma))
    if not identities:
        raise ValueError("No explicitly typed LiLa lemma identities")
    all_keys, common, aliases = set(), set(), set()
    groups = defaultdict(set)
    pos_counts = Counter()
    missing_label = multiple_labels = excluded = missing_pos = 0
    for ident in identities:
        labels = {str(x) for x in graph.objects(ident, RDFS.label) if isinstance(x, Literal)}
        keys = {k for label in labels if (k := candidate(label))}
        if not keys:
            missing_label += 1
        if len(keys) > 1:
            multiple_labels += 1
        poses = set(graph.objects(ident, LILA.hasPOS))
        if not poses:
            missing_pos += 1
        for pos in poses:
            pos_counts[str(pos)] += 1
        for k in keys:
            groups[k].add(ident)
        all_keys.update(keys)
        if poses and poses <= EXCLUDED_POS:
            excluded += 1
        elif poses and len(keys) == 1 and not (poses & EXCLUDED_POS):
            common.update(keys)
        aliases.update(k for x in graph.objects(ident, ONTOLEX.writtenRep)
                       if isinstance(x, Literal) and (k := candidate(str(x))))
    return all_keys, common, {
        "typed_lemma_identities": len(identities),
        "normalized_label_keys": len(all_keys),
        "common_candidate_keys": len(common),
        "written_representation_keys": len(aliases),
        "written_representation_only_keys": len(aliases-all_keys),
        "identities_without_single_word_label": missing_label,
        "identities_with_multiple_normalized_labels": multiple_labels,
        "identities_without_pos": missing_pos,
        "excluded_proper_punctuation_symbol_identities": excluded,
        "keys_with_multiple_identities": sum(len(ids)>1 for ids in groups.values()),
        "variant_relation_count": sum(1 for _ in graph.triples((None,LILA.lemmaVariant,None))),
        "pos_identity_counts": dict(sorted(pos_counts.items())),
    }

def ls_inventory(path):
    keys = set()
    counts = Counter()
    for _, e in ET.iterparse(path, events=("end",)):
        if tag(e) not in ("entry", "entryFree"):
            continue
        counts["entries"] += 1
        head = next(("".join(x.itertext()).strip() for x in e.iter()
                     if tag(x) == "orth" and "".join(x.itertext()).strip()), "")
        raw = re.sub(r"\d+$", "", e.get("key", "")).strip() or head
        k = candidate(raw)
        if k:
            keys.add(k)
        else:
            counts["excluded_non_single_word_or_missing_headword"] += 1
        for node in e.iter():
            if tag(node) in ("sense", "cit"):
                counts[tag(node)] += 1
        e.clear()
    if not counts["entries"] or not keys:
        raise ValueError("No Lewis & Short headword candidates")
    return keys, {**counts, "normalized_single_word_candidates":len(keys)}

def compare(original, lila, common, ls):
    # These are key coincidences, never claims of sense identity.
    union = original | common | ls
    return {"original_keys":len(original),"lila_all_label_keys":len(lila),
            "lila_common_candidate_keys":len(common),"ls_candidate_keys":len(ls),
            "lila_common_and_ls":len(common & ls),
            "original_and_ls":len(original & ls),
            "original_and_lila_common":len(original & common),
            "new_candidates_supported_by_both_sources":len((common & ls)-original),
            "union_with_original_candidate_keys":len(union),
            "additional_candidate_keys":len(union-original),
            "target_keys":50000,"candidate_pool_reaches_target":len(union)>=50000,
            "new_italian_entries_generated":0,"independently_validated_new_entries":0}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    with sqlite3.connect(args.db.resolve().as_uri()+"?mode=ro", uri=True) as db:
        original = {x[0] for x in db.execute("SELECT DISTINCT search_key FROM entry")}
        if not original or db.execute("SELECT count(*) FROM source_document").fetchone()[0]:
            raise ValueError("Expected original-only baseline")
    manifest = json.loads((ROOT/"data/licenses/b071-snapshots.json").read_text())
    specs = {s["key"]:s for s in manifest["sources"]}
    with tempfile.TemporaryDirectory(prefix="b071-") as tmp:
        folder = Path(tmp)
        lp, lm = acquire(specs["lila-lemma-bank"], folder)
        sp, sm = acquire(specs["perseus-ls"], folder)
        lila, common, lc = lila_inventory(lp)
        ls, sc = ls_inventory(sp)
        result = {"status":"STAGING_ONLY","sources":[lm,sm],"lila":lc,"lewis_short":sc,
                  "comparison":compare(original,lila,common,ls),
                  "limitations":["Canonical label keys are candidates, not validated lexical identities.",
                                 "Variant relationships are counted, not merged.",
                                 "No source text, candidate list or database exported.",
                                 "No distribution approvals modified; no new Italian translations."]}
    args.report.parent.mkdir(parents=True,exist_ok=True)
    payload=json.dumps(result,ensure_ascii=False,indent=2)+"\n"
    args.report.write_text(payload,encoding="utf-8")
    print(payload,flush=True)

if __name__ == "__main__":
    main()
