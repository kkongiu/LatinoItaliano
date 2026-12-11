#!/usr/bin/env python3
"""L02/L03: acquire Kaikki data and measure lexical vs inflected senses."""
import argparse
import collections
import gzip
import hashlib
import json
import pathlib
import tempfile
import urllib.request
from datetime import datetime, timezone

URL = "https://kaikki.org/itwiktionary/Latino/kaikki.org-dictionary-Latino.jsonl"
PILOT = "res ago fero ratio cum ut peto virtus mos ius".split()

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def acquire(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        raise FileExistsError("Refusing to overwrite an existing snapshot")
    part = path.with_suffix(path.suffix + ".part")
    req = urllib.request.Request(URL, headers={"User-Agent": "LatinoItaliano-source-audit/0.1"})
    try:
        with urllib.request.urlopen(req, timeout=90) as r, part.open("xb") as f:
            if r.headers.get("Content-Type", "").startswith("text/html"):
                raise ValueError("Unexpected HTML instead of dataset")
            for chunk in iter(lambda: r.read(1024 * 1024), b""):
                f.write(chunk)
        with part.open(encoding="utf-8") as f:
            if not isinstance(json.loads(f.readline()), dict):
                raise ValueError("Not a JSONL object")
        part.replace(path)
    finally:
        if part.exists():
            part.unlink()

def classify(s):
    tags = set(s.get("tags", []))
    if s.get("form_of") or "form-of" in tags:
        return "inflected"
    if s.get("alt_of") or "alt-of" in tags:
        return "variant"
    if any(isinstance(g, str) and g.strip() for g in s.get("glosses", [])):
        return "gloss_candidate"
    return "unclassified"

def audit(path):
    counts = collections.Counter()
    words, candidates, lexical_keys = set(), set(), set()
    parts = collections.Counter()
    pilot = {p: collections.Counter() for p in PILOT}
    open_text = gzip.open if path.suffix == ".gz" else open
    with open_text(path, "rt", encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError(f"Line {n}: expected object")
            counts["records_total"] += 1
            if row.get("lang_code") != "la":
                counts["records_other_or_missing_language"] += 1
                continue
            word = row.get("word")
            if not isinstance(word, str) or not word.strip():
                counts["missing_word"] += 1
                continue
            counts["latin_records"] += 1
            words.add(word)
            pos = row.get("pos", "")
            parts[pos] += 1
            senses = row.get("senses", [])
            for sense in senses:
                c = classify(sense)
                counts[c] += 1
                counts["senses_total"] += 1
                if c == "gloss_candidate":
                    candidates.add(word)
                    lexical_keys.add((word, pos))
                if word.casefold() in pilot:
                    pilot[word.casefold()][c] += 1
                if sense.get("examples"):
                    counts["senses_with_examples"] += 1
    if not counts["latin_records"]:
        raise ValueError("No Latin records found; check format or language field")
    return {"sha256": digest(path), "bytes": path.stat().st_size,
            "counts": dict(counts), "distinct_surface_words": len(words),
            "distinct_gloss_candidate_words": len(candidates),
            "distinct_gloss_candidate_word_pos_pairs": len(lexical_keys),
            "records_by_pos": dict(parts),
            "pilot": {k: dict(v) for k, v in pilot.items()},
            "limitations": ["Gloss candidates are not verified Italian definitions.",
                            "Word/POS pairs do not distinguish all homonyms.",
                            "Form/variant classification relies on explicit source metadata.",
                            "No citation or editorial validation performed."]}

def self_test():
    with tempfile.TemporaryDirectory() as d:
        path = pathlib.Path(d) / "fixture.jsonl"
        rows = [
            {"lang_code":"la","word":"rosa","pos":"noun","senses":[{"glosses":["rosa"]}]},
            {"lang_code":"la","word":"rosae","pos":"noun","senses":[{"form_of":[{"word":"rosa"}],"glosses":["genitivo"]}]},
            {"lang_code":"la","word":"res","pos":"noun","senses":[{"glosses":["cosa"]},{"tags":["form-of"],"glosses":["forma"]}]},
            {"lang_code":"it","word":"rosa","pos":"noun","senses":[{"glosses":["fiore"]}]},
            {"lang_code":"la","word":"rosa","pos":"noun","senses":[{"alt_of":[{"word":"rosa"}]},{ }]}
        ]
        path.write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
        r = audit(path)
        assert r["counts"]["records_total"] == 5
        assert r["counts"]["latin_records"] == 4
        assert r["counts"]["inflected"] == 2
        assert r["counts"]["variant"] == 1
        assert r["counts"]["gloss_candidate"] == 2
        assert r["counts"]["unclassified"] == 1
        assert r["distinct_surface_words"] == 3
        assert r["distinct_gloss_candidate_word_pos_pairs"] == 2
        assert r["pilot"]["res"] == {"gloss_candidate":1,"inflected":1}
        print("Synthetic fixture: PASS")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=pathlib.Path)
    p.add_argument("--download", action="store_true")
    p.add_argument("--output", type=pathlib.Path)
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.input or not args.output:
        p.error("--input and --output are required unless --self-test")
    if args.download:
        acquire(args.input)
    result = audit(args.input)
    result["observed_at_utc"] = datetime.now(timezone.utc).isoformat()
    result["source_url"] = URL if args.download else None
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
