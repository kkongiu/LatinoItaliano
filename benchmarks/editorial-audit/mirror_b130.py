from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib,json,re,subprocess
root=Path("site/LatinoItaliano")
base_url="https://kkongiu.github.io/LatinoItaliano/"
root.mkdir(parents=True,exist_ok=True)
worker=root/"offline-sw.js"
subprocess.run(["curl","-fsSL","--max-time","25",base_url+"offline-sw.js","-o",str(worker)],check=True)
pins={"offline-sw.js":"03c423e21250f8fb6614a42a2c5440b3a22ade9f0c021a1bab4ce53276bd1e72","main.dart.js":"f191e0c7ed7a8a2ecd494e1713a0ecacce645b3c5ad97bab82516a980d282ffa"}
def check(path):
 with (root/path).open("rb") as f:
  if hashlib.file_digest(f,"sha256").hexdigest()!=pins[path]: raise SystemExit("fixture release changed: "+path)
paths=json.loads(re.search(r"^const FILES = (\[.*\]);$", (root/"offline-sw.js").read_text(),re.M)[1])
assert all(not Path(p).is_absolute() and ".." not in Path(p).parts for p in paths)
def get(p):
 if p == "assets/assets/learning-demo.sqlite": return 0
 f=root/p
 f.parent.mkdir(parents=True,exist_ok=True)
 subprocess.run(["curl","-fsSL","--retry","2","--max-time","60",base_url+p,"-o",str(f)],check=True)
 return f.stat().st_size
with ThreadPoolExecutor(max_workers=10) as pool:
 print(len(paths),sum(pool.map(get,paths)))

for path in pins: check(path)
