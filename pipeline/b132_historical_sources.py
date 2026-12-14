#!/usr/bin/env python3
import urllib.request,json,hashlib,time,re
from pathlib import Path
ROOT=Path("build/b132");ROOT.mkdir(parents=True,exist_ok=True)
sources=[("latin_italian","dizionariolatino00calouoft"),("italian_latin","dizionarioitalia00calo"),("latin_italian_alt","dizionariolatino02geor")]
def fetch(url):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"LatinoItaliano historical validation research/1.0"}),timeout=90) as r:return r.read()
        except Exception:
            if attempt==2:raise
            time.sleep(2**attempt)
report=[]
for direction,ident in sources:
    row={"direction":direction,"identifier":ident,"status":"unverified"}
    try:
        meta=json.loads(fetch("https://archive.org/metadata/"+ident))
        m=meta["metadata"]
        row["bibliography"]={k:m.get(k) for k in ("title","creator","date","publisher","rights","licenseurl","language","possible-copyright-status")}
        (ROOT/(ident+".metadata.json")).write_text(json.dumps(meta,ensure_ascii=False,indent=2))
        files=[f for f in meta["files"] if f["name"].endswith(("_djvu.txt","_djvu.xml","_scandata.xml"))]
        row["files"]=[]
        for f in files:
            from urllib.parse import quote
            data=fetch("https://archive.org/download/"+ident+"/"+quote(f["name"]))
            sha=hashlib.sha256(data).hexdigest()
            if f.get("sha1") and hashlib.sha1(data).hexdigest()!=f["sha1"]:raise ValueError("archive SHA1 mismatch")
            (ROOT/f["name"]).write_bytes(data)
            row["files"].append({"name":f["name"],"bytes":len(data),"sha256":sha})
            if f["name"].endswith("_djvu.txt"):
                t=data.decode("utf-8",errors="replace")
                row["ocr"]={"characters":len(t),"lines":len(t.splitlines()),"replacement_characters":t.count("\ufffd"),"alphabetic_fraction":sum(c.isalpha() for c in t)/max(1,len(t)),"tokens":len(re.findall(r"[^\W\d_]+",t))}
        row["status"]="acquired_ocr" if row.get("ocr") else "metadata_only"
    except Exception as e:row["error"]=str(e)
    report.append(row)
(ROOT/"report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps(report,ensure_ascii=False,indent=2))
if not any(r["status"]=="acquired_ocr" for r in report):raise SystemExit("No usable OCR acquired")
