#!/usr/bin/env python3
"""Fail-closed lexical bundle metadata gate. Not a legal or content audit.

Bundle directory contains manifest.json plus only inventoried .sqlite files,
LICENSES/<name>.txt and NOTICES/<name>.txt. Each component declares path,
sha256, license, lane, license_file, notice_file, sources [{key,sha256}].
Each auxiliary file declares path and sha256. Approved registry snapshots
contain sha256, approval, attribution, channels, license_sha256. Channel must be explicit.
Source rows in DB source_document must exactly match the declared snapshots.
No source in the initial registry is approved. Run independently of editorial gate.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sqlite3

ROOT=Path(__file__).resolve().parents[1]
HEX=re.compile(r"[0-9a-f]{64}\Z")
LANES={
 "sa":{"CC-BY-SA-4.0"},
 "nc-sa":{"CC-BY-NC-SA-4.0"},
 "by":{"CC-BY-3.0","CC-BY-4.0"},
 "permissive":{"MIT","LicenseRef-Whitaker"},
 "historical":{"LicenseRef-PublicDomain","CC0-1.0"},
}
def require(condition,message):
    if not condition: raise ValueError(message)
def digest(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def valid_hash(h):return isinstance(h,str) and HEX.fullmatch(h) is not None
def safe_rel(s):
    require(isinstance(s,str) and s and "\\" not in s,"invalid path")
    p=PurePosixPath(s)
    require(not p.is_absolute() and ".." not in p.parts and s==p.as_posix() and s!=".","unsafe path")
    return p
def read_json(p):
    def no_dupes(pairs):
        d={}
        for k,v in pairs:
            require(k not in d,"duplicate JSON key")
            d[k]=v
        return d
    return json.loads(p.read_text(encoding="utf-8"),object_pairs_hook=no_dupes)
def registry_index(reg):
    require(reg.get("version")==1,"registry version")
    records={}
    for s in reg["sources"]:
        require(s["key"] not in records,"duplicate source key")
        require(s.get("status") in {"pending","approved","excluded"},"unknown source status")
        require(s["lane"] in LANES,"unknown lane")
        snapshots={}
        for a in s["approved_snapshots"]:
            require(s["status"]=="approved","pending source has approvals")
            require(valid_hash(a["sha256"]) and a["sha256"] not in snapshots,"invalid or duplicate snapshot")
            require(s["license"] in LANES[s["lane"]],"license not allowed for lane")
            require(valid_hash(a["license_sha256"]),"missing approved license text checksum")
            require(all(isinstance(a.get(k),str) and a[k].strip() for k in ("approval","attribution")),"missing approval or attribution")
            require(isinstance(a.get("channels"),list) and a["channels"] and all(c in {"github","direct","google-play","app-store"} for c in a["channels"]),"invalid channels")
            snapshots[a["sha256"]]=a
        records[s["key"]]=(s,snapshots)
    return records
def check_bundle(bundle,registry,channel):
    require(channel in {"github","direct","google-play","app-store"},"explicit distribution channel required")
    require(bundle.is_dir() and not bundle.is_symlink(),"invalid bundle directory")
    sources=registry_index(registry)
    actual=set()
    for p in bundle.rglob("*"):
        require(not p.is_symlink(),"symlink in bundle")
        if p.is_file():actual.add(p.relative_to(bundle).as_posix())
        elif not p.is_dir():raise ValueError("nonregular bundle file")
    require("manifest.json" in actual,"missing manifest")
    m=read_json(bundle/"manifest.json")
    require(m.get("version")==1,"manifest version")
    require(m.get("channel")==channel,"manifest channel mismatch")
    require(isinstance(m.get("components"),list) and m["components"],"no components")
    require(isinstance(m.get("auxiliary"),list),"missing auxiliary inventory")
    declared={"manifest.json"}
    def verify_file(r):
        rel=safe_rel(r["path"]).as_posix()
        require(rel not in declared,"duplicate inventoried path")
        require(rel in actual and valid_hash(r["sha256"]),"missing file or invalid hash")
        require(digest(bundle/rel)==r["sha256"],"checksum mismatch: "+rel)
        declared.add(rel);return rel
    aux=set()
    for f in m["auxiliary"]:
        rel=verify_file(f);p=PurePosixPath(rel)
        require(len(p.parts)==2 and p.parts[0] in {"LICENSES","NOTICES"} and p.suffix==".txt","unexpected auxiliary file")
        require((bundle/rel).stat().st_size>0,"empty auxiliary file");aux.add(rel)
    for c in m["components"]:
        rel=verify_file(c)
        require(PurePosixPath(rel).suffix==".sqlite","only .sqlite lexical components")
        lane=c["lane"];license=c["license"]
        require(lane in LANES and license in LANES[lane],"component license/lane mismatch")
        lp=c["license_file"];np=c["notice_file"]
        require(lp in aux and lp.startswith("LICENSES/") and np in aux and np.startswith("NOTICES/"),"missing license or notice")
        require(isinstance(c["sources"],list) and c["sources"],"no source provenance")
        expected={}
        for ref in c["sources"]:
            k,h=ref["key"],ref["sha256"]
            require((k,h) not in expected,"duplicate source snapshot")
            require(k in sources and valid_hash(h),"unknown source or invalid hash")
            s,snaps=sources[k]
            require(s["status"]=="approved" and h in snaps,"source not approved: "+k)
            require(s["lane"]==lane and s["license"]==license,"mixed or relicensed source: "+k)
            require(channel in snaps[h]["channels"],"channel not approved: "+k)
            require(digest(bundle/lp)==snaps[h]["license_sha256"],"license text checksum mismatch: "+k)
            require(snaps[h]["attribution"] in (bundle/np).read_text(encoding="utf-8"),"attribution absent: "+k)
            expected[(k,h)]=snaps[h]["attribution"]
        uri=(bundle/rel).resolve().as_uri()+"?mode=ro&immutable=1"
        with sqlite3.connect(uri,uri=True) as db:
            require(db.execute("PRAGMA integrity_check").fetchall()==[("ok",)],"sqlite integrity failure")
            require(not db.execute("PRAGMA foreign_key_check").fetchall(),"foreign key failure")
            tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            require({"source_document","build_metadata"}.issubset(tables),"missing provenance or release marker")
            require(not any(t.endswith(("_raw","_draft")) or t.startswith(("kaikki_","editorial_")) for t in tables),"staging tables")
            marker=db.execute("SELECT value FROM build_metadata WHERE key='release_status'").fetchall()
            require(marker==[("RELEASE_CANDIDATE",)],"not a release candidate")
            rows=db.execute("SELECT source_key,sha256,license_label,attribution,redistribution_status FROM source_document").fetchall()
            found={}
            for k,h,l,attrib,status in rows:
                require((k,h) not in found,"duplicate DB provenance")
                require((k,h) in expected and l==license and status=="allowed","unapproved DB provenance")
                require(attrib==expected[(k,h)],"DB attribution mismatch")
                found[(k,h)]=attrib
            require(found==expected,"manifest and DB provenance differ")
    require(actual==declared,"uninventoried files: "+str(sorted(actual-declared)))
    return {"metadata_gate_pass":True,"components":len(m["components"]),"channel":channel,
            "limitations":"Metadata and lane checks only; editorial, actual content, dependency, legal and store audits remain mandatory."}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bundle",type=Path,required=True)
    p.add_argument("--registry",type=Path,default=ROOT/"data/licenses/source-registry.json")
    p.add_argument("--channel",choices=["github","direct","google-play","app-store"],required=True)
    args=p.parse_args()
    try:out=check_bundle(args.bundle,read_json(args.registry),args.channel)
    except (ValueError,KeyError,TypeError,OSError,sqlite3.Error) as e:
        print(json.dumps({"metadata_gate_pass":False,"error":str(e)}));raise SystemExit(2)
    print(json.dumps(out,indent=2))
if __name__=="__main__":main()
