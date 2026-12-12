"""Prepare and freeze a visual-only boundary worksheet, without opening OCR."""
import argparse
import hashlib
import json
from pathlib import Path


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def fingerprint(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


KINDS = {"start", "uncertain"}
LEFT = {"unknown", "continuation", "starts_entry"}
RIGHT = {"unknown", "continues", "ends_entry"}


def window_index(manifest):
    out = {}
    require(manifest["format"] == 1 and manifest["direction"] == "la-it",
            "expected the pinned Latin-to-Italian holdout manifest")
    for edition, source in manifest["sources"].items():
        for window in source["windows"]:
            pages = [page["scan"] for page in window["pages"]]
            require(len(pages) == 2 and pages[1] == pages[0] + 1, "bad scan pair")
            cid = window["case_id"]
            require(cid not in out, "duplicate case id")
            out[cid] = (edition, pages)
    require(bool(out), "no windows")
    return out


def worksheet(manifest):
    return {
        "format": 1, "manifest_fingerprint": fingerprint(manifest),
        "windows": [
            {"case_id": key, "edition": edition, "scans": scans,
             "checked_columns": [], "left_edge": "unknown", "right_edge": "unknown",
             "markers": [], "state": "open"}
            for key, (edition, scans) in window_index(manifest).items()
        ],
    }


def check(manifest, draft, freeze=False):
    expected = worksheet(manifest)
    require(type(draft) is dict and set(draft) == set(expected), "unknown top-level fields")
    require(draft["format"] == 1 and draft["manifest_fingerprint"] == expected["manifest_fingerprint"],
            "worksheet belongs to a different holdout manifest")
    require(type(draft["windows"]) is list and len(draft["windows"]) == len(expected["windows"]),
            "wrong number of windows")
    summary = {}
    for blank, current in zip(expected["windows"], draft["windows"]):
        cid = blank["case_id"]
        require(type(current) is dict and set(current) == set(blank), f"{cid}: unknown fields")
        for field in ("case_id", "edition", "scans"):
            require(current[field] == blank[field], f"{cid}: changed {field}")
        state = current["state"]
        require(state in ("open", "complete"), f"{cid}: invalid state")
        columns = current["checked_columns"]
        scans = current["scans"]
        permitted = {(scan, col) for scan in scans for col in (1, 2)}
        require(type(columns) is list and all(type(pair) is list and len(pair) == 2
                and all(type(n) is int for n in pair) for pair in columns), f"{cid}: invalid columns")
        checked = {tuple(pair) for pair in columns}
        require(checked <= permitted and len(checked) == len(columns), f"{cid}: duplicate or foreign column")
        require(current["left_edge"] in LEFT and current["right_edge"] in RIGHT, f"{cid}: invalid edge")
        require(type(current["markers"]) is list, f"{cid}: invalid markers")
        prev = None
        counts = {kind: 0 for kind in sorted(KINDS)}
        for point in current["markers"]:
            keys = ("scan", "column", "visual_line", "visual_character")
            require(type(point) is dict and set(point) == {*keys, "kind"}, f"{cid}: unknown marker fields")
            loc = tuple(point[k] for k in keys)
            require(all(type(n) is int and n > 0 for n in loc), f"{cid}: coordinates must be positive integers")
            require(loc[:2] in checked, f"{cid}: marker on unchecked or foreign column")
            require(prev is None or prev < loc, f"{cid}: duplicate/unsorted marker")
            require(point["kind"] in KINDS, f"{cid}: invalid marker kind")
            counts[point["kind"]] += 1
            prev = loc
        if state == "complete":
            require(checked == permitted, f"{cid}: not all columns checked")
            require("unknown" not in (current["left_edge"], current["right_edge"]),
                    f"{cid}: unexamined edges")
            require(bool(current["markers"]), f"{cid}: empty completed window; log at least an uncertain point")
        if freeze:
            require(state == "complete", f"{cid}: window is still open")
        summary[cid] = {"checked_columns": len(checked), **counts, "state": state}
    return {"manifest_fingerprint": expected["manifest_fingerprint"], "windows": summary,
            "annotation_fingerprint": fingerprint(draft) if freeze else None,
            "independently_reviewed": False, "scored": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--worksheet", type=Path)
    parser.add_argument("--freeze", action="store_true")
    args = parser.parse_args()
    if args.freeze and not args.worksheet:
        parser.error("--freeze requires --worksheet")
    try:
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        result = (check(manifest, json.loads(args.worksheet.read_text(encoding="utf-8")), args.freeze)
                  if args.worksheet else worksheet(manifest))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
