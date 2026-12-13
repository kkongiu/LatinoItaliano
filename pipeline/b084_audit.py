#!/usr/bin/env python3
"""Measure lossless compression and source-specific duplicates, without changing the app."""
import argparse,sqlite3,json,gzip,hashlib,time
from pathlib import Path
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--db",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    a=p.parse_args()
    with sqlite3.connect(a.db.resolve().as_uri()+"?mode=ro",uri=True) as db:
        scalar=lambda q:db.execute(q).fetchone()[0]
        sizes=[dict(name=n,bytes=b) for n,b in db.execute("SELECT name,sum(pgsize) FROM dbstat GROUP BY name ORDER BY sum(pgsize) DESC")]
        missing=scalar("SELECT count(*) FROM sense s WHERE NOT EXISTS (SELECT 1 FROM sense_text t WHERE t.sense_id=s.id AND t.lang='it' AND trim(t.text)<>'')")
        counts={}
        for name,table,cols in [("original","form","entry_id,search_key,analysis_code"),("latinf lexi","morphology_form","lexeme,search_key,cell")]:
            total=scalar("SELECT count(*) FROM "+table)
            distinct=scalar("SELECT count(*) FROM (SELECT DISTINCT "+cols+" FROM "+table+")")
            counts[name]={"rows":total,"distinct_normalized_source_tuples":distinct,"duplicate_rows":total-distinct}
        missing_by_pos=[dict(pos=p,count=n) for p,n in db.execute("SELECT e.pos,count(*) FROM sense s JOIN entry e ON e.id=s.entry_id WHERE NOT EXISTS (SELECT 1 FROM sense_text t WHERE t.sense_id=s.id AND t.lang='it' AND trim(t.text)<>'') GROUP BY e.pos ORDER BY count(*) DESC")]
    tmp=a.report.with_suffix(".sqlite.gz")
    original=hashlib.sha256();restored=hashlib.sha256()
    start=time.perf_counter()
    try:
        with a.db.open("rb") as src,gzip.open(tmp,"wb",compresslevel=6) as dst:
            for block in iter(lambda:src.read(1048576),b""):
                original.update(block);dst.write(block)
        compress_seconds=time.perf_counter()-start
        start=time.perf_counter()
        with gzip.open(tmp,"rb") as src:
            for block in iter(lambda:src.read(1048576),b""):restored.update(block)
        if original.digest()!=restored.digest():raise ValueError("Lossless roundtrip failed")
        result={"status":"EXPERIMENTAL_AUDIT","database_bytes":a.db.stat().st_size,"gzip_bytes":tmp.stat().st_size,"gzip_seconds":compress_seconds,"inflate_hash_seconds":time.perf_counter()-start,"sha256":original.hexdigest(),"roundtrip":"ok","storage_by_object":sizes,"missing_italian":missing,"missing_by_pos":missing_by_pos,"source_specific_counts":counts,"limitations":["Source-specific tuples are not cross-source semantic deduplication.","Runner timing is not device timing.","Compression is a transport experiment, not yet integrated in PWA."]}
        a.report.write_text(json.dumps(result,indent=2)+"\n")
        print(json.dumps(result,indent=2))
    finally:tmp.unlink(missing_ok=True)
if __name__=="__main__":main()
