"""Record local facsimile bytes for the pinned holdout without reading OCR."""
import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re

from PIL import Image
from prepare_visual_worksheet import fingerprint, window_index


def inventory(manifest, directory):
    records, hashes = [], set()
    for case, (edition, scans) in window_index(manifest).items():
        if not re.fullmatch(r"[a-z0-9]+", edition):
            raise ValueError(f"{case}: invalid edition")
        for scan in scans:
            file = directory / f"{edition}-{scan}.jpg"
            data = file.read_bytes()
            with Image.open(BytesIO(data)) as img:
                if img.format != "JPEG":
                    raise ValueError(f"{file.name}: expected JPEG")
                img.load()  # Reject truncated downloads, not just malformed headers.
                width, height = img.size
            digest = hashlib.sha256(data).hexdigest()
            if digest in hashes:
                raise ValueError(f"{file.name}: duplicate image bytes")
            hashes.add(digest)
            records.append({
                "case_id": case, "edition": edition, "scan": scan,
                "download": f"https://archive.org/download/{edition}/page/n{scan}.jpg",
                "sha256": digest, "bytes": len(data), "width": width, "height": height,
            })
    return {"format": 1, "manifest_fingerprint": fingerprint(manifest),
            "pages": records}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--images", type=Path, required=True)
    parser.add_argument("--compare", type=Path)
    args = parser.parse_args()
    try:
        result = inventory(json.loads(args.manifest.read_text()), args.images)
        if args.compare and result != json.loads(args.compare.read_text()):
            raise ValueError("facsimile bytes, metadata or manifest changed")
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.exit(2, f"{error}\n")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
