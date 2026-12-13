from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib,json,re,subprocess
root=Path("site/LatinoItaliano")
base_url="https://kkongiu.github.io/LatinoItaliano/"
root.mkdir(parents=True,exist_ok=True)
worker=root/"offline-sw.js"
subprocess.run(["curl","-fsSL","--max-time","25",base_url+"offline-sw.js","-o",str(worker)],check=True)
pins={"offline-sw.js":"ab7fa378e351fdd03d985e21204a2a0f1f6a6e0aaa8a56d0a8c4037247133ea9","main.dart.js":"4fd79da512f206eb55eed172148f573a7d0ed26c88d5996dd33ed5edd8440f03","assets/assets/learning-demo.sqlite":"227537bf45f6016391866f24308a604459954781b6a28027a2224f5213f2f08c"}
def check(path):
 with (root/path).open("rb") as f:
  if hashlib.file_digest(f,"sha256").hexdigest()!=pins[path]: raise SystemExit("fixture release changed: "+path)
check("offline-sw.js")
paths=json.loads(re.search(r"^const FILES = (\[.*\]);$", (root/"offline-sw.js").read_text(),re.M)[1])
assert all(not Path(p).is_absolute() and ".." not in Path(p).parts for p in paths)
def get(p):
 f=root/p
 f.parent.mkdir(parents=True,exist_ok=True)
 subprocess.run(["curl","-fsSL","--retry","2","--max-time","60",base_url+p,"-o",str(f)],check=True)
 return f.stat().st_size
with ThreadPoolExecutor(max_workers=10) as pool:
 print(len(paths),sum(pool.map(get,paths)))

for path in pins: check(path)
