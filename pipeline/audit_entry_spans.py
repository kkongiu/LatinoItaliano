"""Audit manually located historical entries without emitting OCR or app data."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import unicodedata
import xml.etree.ElementTree as ET


def norm(text):
    return "".join(c for c in unicodedata.normalize("NFD", text.casefold())
                   if c.isalnum()).replace("j", "i").replace("v", "u")


def loc(values):
    if (not isinstance(values, list) or len(values) != 3
            or any(type(n) is not int or n < 0 for n in values)):
        raise ValueError("locator must be [DjVu leaf, zero-based XML line, scan index]")
    return tuple(values)


def position(locator):
    _, line, scan = locator
    return scan, line


def index_lines(path, definition, points):
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != definition["sha256"]:
            raise ValueError(f"{path.name}: unexpected checksum")
    by_scan = defaultdict(list)
    for point in points:
        by_scan[point[2]].append(point)
    found, count = {}, 0
    for _, page in ET.iterparse(path, events=("end",)):
        if page.tag != "OBJECT":
            continue
        if count in by_scan:
            match = next((re.search(r"_(\d+)\.djvu$", p.get("value", ""))
                          for p in page.findall("PARAM") if p.get("name") == "PAGE"), None)
            lines = list(page.iter("LINE"))
            for point in by_scan[count]:
                leaf, line, _ = point
                if match is None or int(match[1]) != leaf or line >= len(lines):
                    raise ValueError(f"{path.name}: invalid scanned line {point}")
                words = [norm(w.text or "") for w in lines[line].findall("WORD")]
                if not any(words):
                    raise ValueError(f"{path.name}: no OCR words at {point}")
                found[point] = words
        count += 1
        page.clear()
    if count != definition["objects"] or set(found) != points:
        raise ValueError(f"{path.name}: object count or scanned pages do not match")
    return found


def audit(entries, sources, directory):
    groups, used = defaultdict(list), set()
    for entry in entries:
        source, lemma, homonym = entry["source"], entry["lemma"], entry["homonym"]
        direction = entry["direction"]
        if (source not in sources or direction not in ("la-it", "it-la")
                or direction != sources[source]["direction"]
                or type(homonym) is not int or homonym < 1 or not lemma.isalpha()):
            raise ValueError("invalid source or editorial identity")
        identity = (direction, norm(lemma), homonym)
        # Match the explicitly documented editions/directions. Never infer identity from OCR.
        if (source, identity) in used:
            raise ValueError(f"{source}: duplicate identity {identity}")
        used.add((source, identity))
        start, end = loc(entry["start"]), loc(entry["next_start"])
        if start != loc(sources[source]["anchors"][entry["anchor"]]):
            raise ValueError(f"{source}: start differs from the audited anchor")
        form, _, ordinal = entry["anchor"].partition(":")
        if norm(form) != identity[1] or int(ordinal or 1) != homonym:
            raise ValueError(f"{source}: anchor does not identify this homonym")
        if position(start) >= position(end):
            raise ValueError("empty or inverted span")
        seen_tags = set()
        for e in entry["evidence"]:
            tag = (e["kind"], e["code"])
            if (e["kind"] not in ("citation", "reggenza") or tag in seen_tags
                    or not re.fullmatch(r"[a-z0-9_]+", e["code"])
                    or not position(start) <= position(loc(e["at"])) < position(end)
                    or not isinstance(e["tokens"], list) or not e["tokens"]
                    or not all(isinstance(x, str) and x.isalnum() for x in e["tokens"])):
                raise ValueError("invalid, duplicate or out-of-span evidence")
            seen_tags.add(tag)
        groups[source].append((start, end, entry, identity))
    result = []
    for source, spans in sorted(groups.items()):
        spans.sort(key=lambda t: position(t[0]))
        if any(position(a[1]) > position(b[0]) for a, b in zip(spans, spans[1:])):
            raise ValueError(f"{source}: overlapping spans")
        points = {p for start, end, entry, _ in spans
                  for p in (start, end, *(loc(e["at"]) for e in entry["evidence"]))}
        lines = index_lines(directory / f"{source}.xml", sources[source], points)
        for start, end, entry, identity in spans:
            result.append(dict(
                source=source, source_sha256=sources[source]["sha256"], lemma=entry["lemma"], identity=identity,
                start=start, next_start=end, status="candidate_only",
                headword_in_first_three_tokens=identity[1] in lines[start][:3],
                evidence=[dict(kind=e["kind"], code=e["code"], at=e["at"],
                               status="printed_observation_only",
                               ocr_marker_match=set(map(norm, e["tokens"])).issubset(lines[loc(e["at"])]))
                          for e in entry["evidence"]]))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sources", "entries", "ocr-dir"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    sources = json.loads(args.sources.read_text(encoding="utf-8"))
    data = json.loads(args.entries.read_text(encoding="utf-8"))
    print(json.dumps(audit(data, sources, args.ocr_dir), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
