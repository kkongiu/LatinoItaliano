"""Prepare the local-only OPFS benchmark. No build, vendor or DB is committed."""
import argparse, base64, hashlib, io, json, shutil, sqlite3, tarfile, urllib.request
from pathlib import Path
VERSION="3.55.0-build1"
INTEGRITY="2ajHNbyUy2uYQRSRJzHOV/AofeV2Cf0EuXg/3oCvlvJa7QXurx2BEn5YiDsCpnUcilXbtc178Tf5um1ZpYZ5BA=="
FILES={"index.mjs","node.mjs","sqlite3-bundler-friendly-CKJF5XEn.mjs","sqlite3-worker1-promiser.mjs","sqlite3-worker1.mjs","sqlite3-opfs-async-proxy.js","sqlite3.wasm","LICENSE.md"}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("baseline",type=Path);p.add_argument("fixture",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
 a.output.mkdir()  # Never overwrite existing files.
 root=a.output/"site";root.mkdir();v=root/"vendor";v.mkdir()
 src=Path(__file__).parent
 for f in ["index.html","store.mjs","ui.mjs","sw.js"]:shutil.copyfile(src/"site"/f,root/f)
 with urllib.request.urlopen(f"https://registry.npmjs.org/@sqlite.org/sqlite-wasm/-/sqlite-wasm-{VERSION}.tgz",timeout=30) as resp:
  raw=resp.read(8*1024*1024+1)
 assert len(raw)<=8*1024*1024
 assert base64.b64encode(hashlib.sha512(raw).digest()).decode()==INTEGRITY
 with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
  for name in sorted(FILES):
   f=archive.extractfile("package/dist/"+name)
   assert f
   (v/name).write_bytes(f.read())
 data={}
 for variant,db in [("baseline",a.baseline),("fixture",a.fixture)]:
  with db.open("rb") as f: digest=hashlib.file_digest(f,"sha256").hexdigest()
  if variant=="baseline":assert digest=="227537bf45f6016391866f24308a604459954781b6a28027a2224f5213f2f08c"
  else:assert digest=="2b59b02da9535fa98ac98fa6ca995b3787c858577af68b1e06262bdab65141a2", "Use the pinned benchmark fixture"
  (root/(variant+".sqlite")).symlink_to(db.resolve())
  conn=sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True)
  data[variant]={"exact":conn.execute("select lemma from entry where search_key=? order by id",("amo",)).fetchall(),
  "form":conn.execute("select surface from form where search_key=? order by id limit 20",("amabo",)).fetchall(),
  "prefix":conn.execute("select search_key from entry where search_key>=? and search_key<? order by search_key limit 20",("zzqbench0001","zzqbench0002")).fetchall() if variant=="fixture" else []}
  conn.close()
  assert data[variant]["exact"] and data[variant]["form"]
  if variant=="fixture":assert len(data[variant]["prefix"])==20
 (a.output/"expected.json").write_text(json.dumps(data,indent=2)+"\n")
if __name__=="__main__":main()
