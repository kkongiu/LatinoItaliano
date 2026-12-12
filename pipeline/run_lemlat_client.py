#!/usr/bin/env python3
"""Fallback for obsolete embedded MariaDB: isolated disposable database and pinned client."""
import argparse,hashlib,json,os,secrets,subprocess,tarfile,tempfile,time
from pathlib import Path
from unittest.mock import patch
import run_lemlat_engine as engine
from audit_tei_ocr import fetch,metadata

REV=engine.REV
ARCHIVE=f"https://raw.githubusercontent.com/CIRCSE/LEMLAT3/{REV}/bin/linux_client_64.tar.gz"
BLOB="bc70d84dd7991069917ad2967aec6b540377cc16"
SQL=f"https://raw.githubusercontent.com/CIRCSE/LEMLAT3/{REV}/lemlat_db.sql"
SQL_SHA="44e943a5d317f28c4ab1f1c56dccf2c5122738bd27041f9438b30a8f5994ace1"
def cmd(*args,**kw):
    return subprocess.run(args,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,**kw).stdout
def client(folder):
    archive=folder/"client.tar.gz";fetch(ARCHIVE,archive)
    b=archive.read_bytes()
    if hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()!=BLOB:raise ValueError("archive blob mismatch")
    target=folder/"client";target.mkdir()
    with tarfile.open(archive) as tf:tf.extractall(target,filter="data")
    found=[p for p in target.rglob("lemlat_client") if p.is_file() and os.access(p,os.X_OK)]
    if len(found)!=1:raise ValueError("client executable not uniquely found")
    return found[0],metadata(archive)
def main():
    p=argparse.ArgumentParser();p.add_argument("--max-types",type=int,default=3000);p.add_argument("--smoke-only",action="store_true");args=p.parse_args()
    name="latinoitaliano-lemlat-"+secrets.token_hex(6)
    password=secrets.token_hex(16)
    rootpw=secrets.token_hex(16)
    with tempfile.TemporaryDirectory() as d:
        folder=Path(d);sql=folder/"lemlat.sql";fetch(SQL,sql)
        if metadata(sql)["sha256"]!=SQL_SHA:raise ValueError("dump checksum mismatch")
        try:
            cmd("docker","run","-d","--name",name,"-p","127.0.0.1::3306",
                "-e","MARIADB_ROOT_PASSWORD="+rootpw,"-e","MARIADB_DATABASE=lemlat_db",
                "-e","MARIADB_USER=lemlat","-e","MARIADB_PASSWORD="+password,"mariadb:10.11")
            for _ in range(90):
                r=subprocess.run(["docker","exec",name,"mariadb","-h127.0.0.1","-ulemlat","-p"+password,"lemlat_db","-e","SELECT 1"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                if r.returncode==0:break
                time.sleep(1)
            else:raise RuntimeError("database startup timeout")
            # Pinned dump imported only into throwaway database container with DB-local credentials.
            with sql.open("rb") as f:
                r=subprocess.run(["docker","exec","-i",name,"mariadb","-ulemlat","-p"+password,"lemlat_db"],
                    stdin=f,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=180)
            if r.returncode:
                # Avoid logging dump rows or secrets; keep SQL error code only.
                import re
                errors=re.findall(r"ERROR \d+ \([A-Z0-9]+\)(?: at line \d+)?",r.stderr.decode("utf-8","replace"))
                print(json.dumps({"import_errors":errors[:8],"import_returncode":r.returncode,"stderr_bytes":len(r.stderr)}),flush=True)
                raise RuntimeError("isolated dump import failed")
            port=cmd("docker","port",name,"3306/tcp").decode().strip().split(":")[-1]
            def install_with_config(tmp):
                exe,meta=client(tmp)
                (exe.parent/"my.cnf").write_text("[lemlat_CLIENT]\ndefault-character-set=latin1\nhost=127.0.0.1\nuser=lemlat\nport="+port+"\npassword="+password+"\ndatabase=lemlat_db\n")
                return exe,meta
            import sys
            sys.argv=[sys.argv[0],"--max-types",str(args.max_types)]+(["--smoke-only"] if args.smoke_only else [])
            with patch.object(engine,"install",install_with_config):
                engine.main()
        finally:
            subprocess.run(["docker","rm","-f",name],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
if __name__=="__main__":main()
