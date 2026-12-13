"""Grow a local DEMONSTRATION_ONLY snapshot using only artificial records."""
import argparse, hashlib, json, sqlite3
from pathlib import Path
KEYS, SENSES, FORMS = 50_000, 150_000, 1_000_000

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument("baseline",type=Path);p.add_argument("fixture",type=Path);a=p.parse_args()
 if a.fixture.exists() or a.baseline.resolve()==a.fixture.resolve(): raise SystemExit("use a new fixture path")
 src=sqlite3.connect(a.baseline.resolve().as_uri()+"?mode=ro",uri=True)
 assert src.execute("select value from build_metadata where key='release_status'").fetchone()==("DEMONSTRATION_ONLY",)
 assert not src.execute("select count(*) from entry where search_key like 'zzqbench%'").fetchone()[0]
 out=sqlite3.connect(a.fixture);src.backup(out);src.close()
 out.execute("pragma foreign_keys=on");out.execute("pragma journal_mode=delete")
 def maximum(table):return out.execute(f"select coalesce(max(id),0) from {table}").fetchone()[0]
 def n(table):return out.execute(f"select count(*) from {table}").fetchone()[0]
 e,s,t,f=map(maximum,("entry","sense","sense_text","form"))
 nk=KEYS-out.execute("select count(distinct search_key) from entry").fetchone()[0]
 ns=SENSES-n("sense");nf=FORMS-n("form");assert nk>0 and ns>=nk and nf>=nk
 tag=lambda i:f"zzqbench{i:06d}"
 with out:
  out.executemany("insert into entry(id,lemma,search_key,pos,review_status) values (?,?,?,'BENCHMARK','draft')",((e+i+1,tag(i),tag(i)) for i in range(nk)))
  out.executemany("insert into sense(id,entry_id,sort_order,review_status) values (?,?,?,'draft')",((s+i+1,e+i%nk+1,i//nk) for i in range(ns)))
  out.executemany("insert into sense_text(id,sense_id,lang,text,text_role,review_status) values (?,?,'it',?,'editorial','draft')",((t+i+1,s+i+1,f"Zzq sintetico {i:06d} lorem ipsum sequenza numerica fittizia.") for i in range(ns)))
  def forms():
   for i in range(nf):
    k=f"{tag(i%nk)}x{i//nk:02d}"
    yield (f+i+1,e+i%nk+1,k,k,"BENCHMARK",f"Forma artificiale {i//nk:02d}")
  out.executemany("insert into form(id,entry_id,surface,search_key,analysis_code,analysis_it) values(?,?,?,?,?,?)",forms())
  out.executemany("insert into form_review(form_id,status) values(?,'draft')",((f+i+1,) for i in range(nf)))
  out.execute("insert into build_metadata(key,value) values ('benchmark_fixture','synthetic-only additions; do not distribute')")
 assert out.execute("pragma quick_check").fetchall()==[("ok",)]
 assert not out.execute("pragma foreign_key_check").fetchall()
 got=[out.execute("select count(distinct search_key) from entry").fetchone()[0],n("sense"),n("form")]
 assert got==[KEYS,SENSES,FORMS];out.close()
 with a.fixture.open("rb") as f: digest=hashlib.file_digest(f,"sha256").hexdigest()
 print(json.dumps(dict(keys=got[0],senses=got[1],forms=got[2],bytes=a.fixture.stat().st_size,sha256=digest)))
if __name__=="__main__":main()
