"""Generate blinded Calonghi facsimile windows: coordinates only, no OCR or ranked candidates."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET


def page_layout(path, expected_count):
    pages = []
    for _, page in ET.iterparse(path, events=("end",)):
        if page.tag != "OBJECT":
            continue
        pages.append(tuple(sum(1 for _ in col.iter("LINE")) for col in page.iter("PAGECOLUMN")))
        page.clear()
    if len(pages) != expected_count:
        raise ValueError(f"{path.name}: scan count does not match pinned manifest")
    return pages


def draw(source, definition, pages, seed):
    if not re.fullmatch(r"[a-z0-9_]+", source):
        raise ValueError("Invalid archive identifier")
    anchors = [coord[2] for coord in definition["anchors"].values()]
    if len(set(anchors)) < 3:
        raise ValueError("Need at least three pinned anchor pages to bracket the Latin body")
    start, stop = min(anchors), max(anchors)
    width = stop - start + 1
    excluded = {n for a in anchors for n in range(a - 2, a + 3)}
    cases = []
    for third in range(3):
        lo, hi = start + (width * third) // 3, start + (width * (third + 1)) // 3
        eligible = [
            i for i in range(lo, hi - 1)
            if not {i, i + 1} & excluded
            and all(sum(pages[j]) >= 100 for j in (i, i + 1))
        ]
        if not eligible:
            raise ValueError(f"{source}: no eligible two-page window in third {third + 1}")
        scan = min(eligible, key=lambda i: (hashlib.sha256(
            f"{seed}:{source}:{third}:{i}".encode()).digest(), i))
        segments = []
        for j in (scan, scan + 1):
            segments.append({
                "scan": j, "facsimile": f"https://archive.org/details/{source}/page/n{j}/mode/1up",
                "ocr_line_count": sum(pages[j]),
            })
        cases.append({
            "case_id": f"{source}-third-{third + 1}", "pages": segments,
            "eligible_windows_in_third": len(eligible), "review_state": "pending", "entries": [],
        })
    return cases


def prepare(manifest, directory, seed):
    result = {"format": 1, "seed": seed, "direction": "la-it", "sources": {}}
    for source, definition in sorted(manifest.items()):
        if definition["direction"] != "la-it":
            continue
        if not re.fullmatch(r"[a-z0-9_]+", source):
            raise ValueError("Invalid archive identifier")
        path = directory / f"{source}.xml"
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if digest != definition["sha256"]:
            raise ValueError(f"{path.name}: checksum does not match pinned manifest")
        result["sources"][source] = {
            "sha256": digest, "objects": definition["objects"],
            "windows": draw(source, definition, page_layout(path, definition["objects"]), seed),
        }
    if not result["sources"]:
        raise ValueError("No Latin–Italian source")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", required=True, type=Path)
    parser.add_argument("--ocr-dir", required=True, type=Path)
    parser.add_argument("--seed", required=True, type=int)
    args = parser.parse_args()
    manifest = json.loads(args.sources.read_text(encoding="utf-8"))
    print(json.dumps(prepare(manifest, args.ocr_dir, args.seed), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
