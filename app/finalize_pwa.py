import hashlib,json,sys,base64
from pathlib import Path
root=Path(sys.argv[1])
required=["index.html","manifest.json","flutter_bootstrap.js","main.dart.js","sqlite3.wasm","sqflite_sw.js","assets/assets/learning-demo.sqlite","assets/NOTICES"]
# Flutter versions may compress notices.
for p in required[:-1]:
    if not (root/p).is_file():raise SystemExit("Missing "+p)
if not ((root/"assets/NOTICES").is_file() or (root/"assets/NOTICES.Z").is_file()):raise SystemExit("Missing Flutter notices")
# Embed the small engine as a data URI. Loading the cached script does not
# depend on a worker or a second WASM network request on offline restart.
wasm=base64.b64encode((root/"sqlite3.wasm").read_bytes()).decode("ascii")
(root/"sqlite-wasm-data.js").write_text("globalThis.latinoWasmUri="+json.dumps("data:application/wasm;base64,"+wasm)+";\n")
# Remove generated worker in favor of a versioned full offline cache.
(root/"flutter_service_worker.js").unlink(missing_ok=True)
files=sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and p.name!="offline-sw.js")
h=hashlib.sha256()
for p in files:
    h.update(p.encode());h.update((root/p).read_bytes())
template=Path("app/web/offline-sw.template.js").read_text()
(root/"offline-sw.template.js").unlink(missing_ok=True)
files=[p for p in files if p!="offline-sw.template.js"]
(root/"offline-sw.js").write_text(template.replace("__HASH__",h.hexdigest()[:20]).replace("__FILES__",json.dumps(files)))
print(json.dumps({"offline_files":len(files),"offline_bytes":sum((root/p).stat().st_size for p in files),"version":h.hexdigest()[:20]}))
