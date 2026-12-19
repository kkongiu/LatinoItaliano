"""Install the original LI artwork into a staged Pages build (never deploys)."""
import argparse
from pathlib import Path
import json
import re
import shutil

ASSETS = Path(__file__).with_name("assets")
SPECS = {"favicon.png": 32, **{f"icons/Icon-{kind}{n}.png": n
         for kind in ("", "maskable-") for n in (192, 512)}}

def apply(site):
    site = site.resolve()
    manifest = json.loads((site / "manifest.json").read_text())
    assert {i["src"] for i in manifest["icons"]} == set(SPECS) - {"favicon.png"}
    index = site / "index.html"
    sw = site / "offline-sw.js"
    html = index.read_text()
    worker = sw.read_text()
    assert all(f'"{p}"' in worker for p in SPECS)
    assert 'href="icons/Icon-192.png"' in html
    assert 'href="favicon.png?li=1"' not in html
    worker, n = re.subn("(const CACHE = 'latinoitaliano-pwa-[a-f0-9]+)';", r"\1-li1';", worker)
    assert n == 1
    for p, size in SPECS.items():
        src = ASSETS / Path(p).name
        d = src.read_bytes()
        assert d[:8] == b"\x89PNG\r\n\x1a\n" and int.from_bytes(d[16:20], "big") == int.from_bytes(d[20:24], "big") == size
        assert (site / p).is_file()
    for p in SPECS:
        shutil.copyfile(ASSETS / Path(p).name, site / p)
    html = html.replace('  <link rel="apple-touch-icon"', '  <link rel="icon" type="image/png" href="favicon.png?li=1">\n  <link rel="apple-touch-icon"', 1)
    html = html.replace('href="icons/Icon-192.png"', 'href="icons/Icon-192.png?li=1"', 1)
    index.write_text(html)
    sw.write_text(worker)
    print("Branding staged; database, manifest, and offline behavior unchanged (cache key refreshed).")

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("site", type=Path)
    apply(p.parse_args().site)
