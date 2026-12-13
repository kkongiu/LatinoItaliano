"""Generate a local-only copy of this benchmark from the pinned test databases."""
import argparse, shutil, subprocess, sys
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
for name in ("baseline","fixture","output"): p.add_argument(name,type=Path)
a=p.parse_args()
here=Path(__file__).resolve().parent
def run(*args): subprocess.run([sys.executable,*map(str,args)],check=True)
run(here.parent/"pwa-opfs"/"setup.py",a.baseline,a.fixture,a.output)
for name in ("index.html","ui.mjs","sw.js","store.mjs"):
    shutil.copyfile(here/"site"/name,a.output/"site"/name)
shutil.copyfile(here.parent/"pwa-gzip"/"reader.mjs",a.output/"site"/"reader.mjs")
shutil.copyfile(here/"run_opfs.cjs",a.output/"run_opfs.cjs")
for label,db in (("baseline",a.baseline),("fixture",a.fixture)):
    run(here.parent/"pwa-gzip"/"pack.py",db,a.output/"site"/label,"--block-kib","128")
    (a.output/"site"/(label+".sqlite")).unlink()
