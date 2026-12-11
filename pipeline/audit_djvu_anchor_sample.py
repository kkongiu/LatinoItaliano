"""Riprodurre il controllo OCR puntuale; non stampa né esporta il testo delle fonti."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import unicodedata
import xml.etree.ElementTree as ET


def key(token):
    token = unicodedata.normalize("NFD", token.casefold())
    return "".join(c for c in token if c.isalpha()).replace("j", "i").replace("v", "u")


def audit(path, definition):
    with path.open("rb") as handle:
        digest = hashlib.file_digest(handle, "sha256").hexdigest()
    if digest != definition["sha256"]:
        raise ValueError(f"{path.name}: SHA-256 inatteso")
    targets = {}
    for lemma, (leaf, line, index) in definition["anchors"].items():
        targets.setdefault(leaf, []).append((lemma, line, index))
    seen = {}
    objects = 0
    for _, page in ET.iterparse(path, events=("end",)):
        if page.tag != "OBJECT":
            continue
        objects += 1
        raw = next(x.attrib["value"] for x in page.findall("PARAM") if x.get("name") == "PAGE")
        leaf = int(re.search(r"_(\d+)\.djvu$", raw)[1])
        if leaf in targets:
            lines = list(page.iter("LINE"))
            for lemma, line, index in targets[leaf]:
                words = [key(w.text or "") for w in lines[line].findall("WORD")]
                expected = key(lemma.split(":", 1)[0])
                # The start has at most a numbered homonym or a stray OCR token before the lemma.
                seen[lemma] = {"leaf": leaf, "line": line, "scan_index": index,
                               "headword_in_first_three_tokens": expected in words[:3]}
        page.clear()
    if objects != definition["objects"] or set(seen) != set(definition["anchors"]):
        raise ValueError(f"{path.name}: pagine o ancore non coerenti")
    return {"objects": objects, "anchors": seen}


if __name__ == "__main__":
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("--manifest", type=Path, required=True)
    cmd.add_argument("--ocr-dir", type=Path, required=True)
    args = cmd.parse_args()
    manifest = json.loads(args.manifest.read_text())
    results = {name: audit(args.ocr_dir / f"{name}.xml", config)
               for name, config in manifest.items()}
    print(json.dumps(results, indent=2, ensure_ascii=False))
