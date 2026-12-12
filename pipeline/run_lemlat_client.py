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
def build_client(folder):
    src=folder/"upstream"
    cmd("git","init","-q",str(src))
    cmd("git","-C",str(src),"fetch","--depth=1","https://github.com/CIRCSE/LEMLAT3.git",REV)
    cmd("git","-C",str(src),"checkout","--detach","FETCH_HEAD")
    if cmd("git","-C",str(src),"rev-parse","HEAD").decode().strip()!=REV:
        raise ValueError("unexpected upstream revision")
    ws=src/"lemlat_workspace"
    # Compatibility patch applied only to the disposable upstream checkout.
    # Upstream tabLES_dtn.c uses sprintf(dest,"%s ...",dest,...) which is undefined.
    # Preserve the initial SELECT in a separate immutable buffer.
    q=ws/"LemLatDB/LemLatDB/tabLES_dtn.c"
    s=q.read_text()
    old="char selectRec[MAX_Q_LEN*2];"
    if s.count(old)!=1 or s.count("selectRec, LESSARIO,")!=4 or s.count("switch (q_mode)")!=1:
        raise ValueError("unexpected upstream query builder")
    s=s.replace(old,old+"\n\tchar selectPrefix[MAX_Q_LEN*2];")
    s=s.replace("switch (q_mode)","strcpy(selectPrefix,selectRec);\n\tswitch (q_mode)",1)
    s=s.replace("selectRec, LESSARIO,","selectPrefix, LESSARIO,")
    q.write_text(s)
    # Other builders append to their own buffer using overlapping sprintf.
    # Replace the leading self-copy with bounded append in the temporary checkout.
    import re
    for relative,buf,expected in [
        ("LemLatDB/LemLatDB/tabSF.c","selectRec",8),
        ("LemLatLIB/LemLatLIB/sillib.c","condition",4),
    ]:
        q=ws/relative
        s=q.read_text()
        pat=r'sprintf\(\s*'+buf+r'\s*,\s*"%s([^"]*)"\s*,\s*'+buf+r'\s*,'
        def append(m):
            return ('snprintf('+buf+'+strlen('+buf+'), sizeof('+buf+')-strlen('+buf+'),"'+m.group(1)+'",')
        s,n=re.subn(pat,append,s)
        if n!=expected:raise ValueError("unexpected overlapping append count: "+relative+" "+str(n))
        q.write_text(s)
    target=folder/"compiled";target.mkdir()
    exe=target/"lemlat_client"
    parts=["mysqlUtil","LemLatDB","LemLatLIB","LemLat_client"]
    sources=[str(p) for part in parts for p in sorted((ws/part/part).glob("*.c")) if p.name!="tabLES.c"]
    inc=["-I"+str(ws/part/"include") for part in parts]
    flags=cmd("mariadb_config","--cflags").decode().split()
    libs=cmd("mariadb_config","--libs").decode().split()
    proc=subprocess.run(["gcc","-std=gnu99","-fcommon","-O2",*inc,*flags,*sources,"-o",str(exe),*libs,"-lm"],
        stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=120)
    if proc.returncode:
        # Compiler output concerns only public upstream code, never database contents.
        print(proc.stderr.decode("utf-8","replace")[-6000:],flush=True)
        raise RuntimeError("modern client compilation failed")
    return exe,{"upstream_revision":REV,"compiled":True,"compiler":"gcc","bytes":exe.stat().st_size,"sha256":metadata(exe)["sha256"]}
def main():
    p=argparse.ArgumentParser();p.add_argument("--max-types",type=int,default=3000);p.add_argument("--smoke-only",action="store_true");p.add_argument("--compare-policies",action="store_true");p.add_argument("--compare-adapters",action="store_true");p.add_argument("--corpus-set",choices=("development","udante"),default="development");p.add_argument("--compile",action="store_true");args=p.parse_args()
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
                exe,meta=build_client(tmp) if args.compile else client(tmp)
                (exe.parent/"my.cnf").write_text("[lemlat_CLIENT]\ndefault-character-set=latin1\nhost=127.0.0.1\nuser=lemlat\nport="+port+"\npassword="+password+"\ndatabase=lemlat_db\n")
                return exe,meta
            import sys
            sys.argv=[sys.argv[0],"--max-types",str(args.max_types)]+(["--smoke-only"] if args.smoke_only else [])+(["--compare-policies"] if args.compare_policies else [])+(["--compare-adapters"] if args.compare_adapters else [])+["--corpus-set",args.corpus_set]
            with patch.object(engine,"install",install_with_config):
                engine.main()
        finally:
            subprocess.run(["docker","rm","-f",name],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
if __name__=="__main__":main()
