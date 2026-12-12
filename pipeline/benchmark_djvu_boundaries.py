"""Measure ranked DjVu candidates against annotated Calonghi boundaries; no text output."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from audit_entry_spans import index_lines, loc, position
from extract_calonghi import headwords
from import_tei import key
from rank_calonghi_boundaries import score


def bbox(element):
    return [int(v) for v in element.attrib["coords"].split(",")[:4]]


def box(words):
    bounds = [bbox(w) for w in words if w.get("coords")]
    if not bounds:
        return None
    return [min(b[0] for b in bounds), min(b[3] for b in bounds),
            max(b[2] for b in bounds), max(b[1] for b in bounds)]


def candidates(path, scans, heads):
    """Reuse the existing score, but do not assume DjVu supplies ABBYY bold data."""
    scan = 0
    for _, page in ET.iterparse(path, events=("end",)):
        if page.tag != "OBJECT":
            continue
        if scan in scans:
            ordinal = 0
            lines = list(page.iter("LINE"))
            for bi, column in enumerate(page.iter("PAGECOLUMN")):
                bounds = box(column.iter("WORD"))
                for pi, para in enumerate(column.iter("PARAGRAPH")):
                    for li, line in enumerate(para.findall("LINE")):
                        if ordinal >= len(lines) or line is not lines[ordinal]:
                            raise ValueError(f"reordered DjVu lines on scan {scan}")
                        words = line.findall("WORD")
                        raw = " ".join(w.text or "" for w in words)
                        ranked = score(dict(source_text=raw, formatting=[], page=scan,
                                            block=bi, paragraph=pi, line=li,
                                            bbox=box(words), block_bbox=bounds), heads)
                        if ranked is not None:
                            yield (scan, ordinal), (ranked["key"], ranked["score"])
                        ordinal += 1
            if ordinal != len(lines):
                raise ValueError(f"unmapped DjVu lines on scan {scan}")
        scan += 1
        page.clear()


def evaluate(ranked, spans, anchors, cutoff):
    retained = {pos: k for pos, (k, s) in ranked.items() if s >= cutoff}
    points = sorted(retained)
    rows = []
    for entry in spans:
        start, end = [position(loc(entry[f])) for f in ("start", "next_start")]
        start_ok = retained.get(start) == key(entry["lemma"])
        interior = sum(start < p < end for p in points)
        end_ok = end in retained
        rows.append(dict(anchor=entry["anchor"], start_ok=start_ok,
                         end_detected=end_ok, false_interior=interior,
                         span_exact=start_ok and end_ok and not interior))
    reused = {e["anchor"] for e in spans}
    holdout = {a: retained.get(position(loc(p))) == key(a.split(":", 1)[0])
               for a, p in anchors.items() if a not in reused}
    by_lemma = defaultdict(list)
    for entry, row in zip(spans, rows):
        by_lemma[entry["lemma"]].append(row)
    homonyms = {
        lemma: dict(separate_starts=all(r["start_ok"] for r in group),
                    exact_spans=all(r["span_exact"] for r in group))
        for lemma, group in by_lemma.items() if len(group) > 1
    }
    return dict(spans=rows, starts_only_holdout=holdout, homonyms=homonyms)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sources", "entries", "ocr-dir", "headword-tei"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    sources = json.loads(args.sources.read_text(encoding="utf-8"))
    data = json.loads(args.entries.read_text(encoding="utf-8"))
    heads = headwords(args.headword_tei)
    results = {}
    for source, definition in sorted(sources.items()):
        spans = [e for e in data if e["source"] == source and e["direction"] == "la-it"]
        if not spans:
            continue
        anchors = definition["anchors"]
        points = {loc(p) for p in anchors.values()} | {loc(e["next_start"]) for e in spans}
        path = args.ocr_dir / f"{source}.xml"
        index_lines(path, definition, points)
        scans = {p[2] for p in points}
        scans |= {scan for e in spans for scan in range(e["start"][2], e["next_start"][2] + 1)}
        ranked = dict(candidates(path, scans, heads))
        # Thresholds match rank_calonghi_boundaries; do not tune on the benchmark.
        results[source] = {tier: evaluate(ranked, spans, anchors, cutoff)
                           for tier, cutoff in (("medium", 4), ("high", 7))}
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
