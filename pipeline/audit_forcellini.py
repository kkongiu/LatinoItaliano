#!/usr/bin/env python3
"""Check whether Forcellini release contains standalone lexical data or a web wrapper."""
import json
from pathlib import Path
import tempfile
import urllib.request
import zipfile
import re
from collections import Counter
from audit_tei_ocr import metadata,fetch

API="https://api.github.com/repos/latin-dict/Forcellini/releases/tags/v1.3"

def main():
    req=urllib.request.Request(API,headers={"User-Agent":"LatinoItaliano-source-audit/0.3","Accept":"application/vnd.github+json"})
    with urllib.request.urlopen(req,timeout=60) as response:
        release=json.load(response)
    assets=[{"name":a["name"],"size":a["size"],"url":a["browser_download_url"]} for a in release.get("assets",[])]
    result={"tag":release["tag_name"],"assets":assets,"archives":[],"limitations":["File inventory and pattern counts are not proof of offline operation or lexical completeness."]}
    for a in assets:
        if not a["name"].lower().endswith(".zip") or a["size"]>150_000_000: continue
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"release.zip"
            fetch(a["url"],p)
            with zipfile.ZipFile(p) as z:
                files=[i for i in z.infolist() if not i.is_dir()]
                suffixes=Counter(Path(i.filename).suffix.lower() for i in files)
                total=sum(i.file_size for i in files)
                html=[i for i in files if Path(i.filename).suffix.lower() in (".html",".htm",".js") and i.file_size<=2_000_000]
                remote=Counter()
                for i in html[:100]:
                    s=z.read(i).decode("utf-8",errors="replace")
                    remote.update(re.findall(r"https?://([A-Za-z0-9.-]+)",s))
                result["archives"].append({"name":a["name"],**metadata(p),
                    "file_count":len(files),"uncompressed_bytes":total,"suffixes":dict(suffixes),
                    "sample_filenames":[i.filename for i in files[:30]],
                    "remote_host_references_in_small_html_js":dict(remote),
                    "html_js_files_sampled":min(len(html),100)})
    out=Path("reports/local/forcellini.json");out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()
