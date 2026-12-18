"""Private, read-only-input lexical patch. Never a deploy or approved corpus."""
import argparse,hashlib,json,re,shutil,sqlite3,unicodedata
from pathlib import Path
from contextlib import closing
BASE='681b6646053c7d9c2bc17864736b15ccf9d9388f67f7ef839d7ef9f97084796d'
LILA='985b670fc6bf5db43947998784088cb89487539f'
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def norm(s):
 return ''.join(x for x in unicodedata.normalize('NFKD',s.casefold().replace('æ','ae').replace('œ','oe').replace('j','i').replace('v','u')) if not unicodedata.combining(x))
def verify(c):
 assert c.execute('PRAGMA quick_check').fetchall()==[('ok',)]
 assert c.execute('PRAGMA foreign_key_check').fetchall()==[]
def stage(base,rdf,rows,out):
 assert digest(base)==BASE and not out.exists() and out.resolve()!=base.resolve()
 raw=rdf.read_bytes()
 assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==LILA
 lex=raw.decode('utf-8')
 del raw
 with closing(sqlite3.connect(base.resolve().as_uri()+'?mode=ro',uri=True)) as c:
  verify(c)
  entry=c.execute('SELECT count(*) FROM entry').fetchone()[0]
  sos=c.execute('SELECT count(*) FROM source_document').fetchone()[0]
  b={norm(s) for t,m in [('entry','lemma'),('entry','search_key'),('form','surface'),('form','search_key')] for (s,) in c.execute(f'SELECT {m} FROM {t}')}
  b.update(norm(a) for row in c.execute('SELECT surface,search_key FROM alias') for a in row)
 seen=set()
 for l,pos,g,loc,url,att,id in rows:
  k=norm(l);assert k not in b and k not in seen;seen.add(k)
  assert url.startswith('https://ebible.org/') and all((pos,g,loc,att))
  m=re.search(rf'^lilaLemma:{id} a lila:Lemma;\n(.*?)(?=\n\n|\Z)',lex,re.M|re.S)
  assert m and f'rdfs:label "{l}"' in m[1]
  assert not any(norm(x) in b for x in re.findall(r'writtenRep "([^"\\]+)"',m[1]))
 with out.open('xb') as f,base.open('rb') as i:shutil.copyfileobj(i,f)
 try:
  with closing(sqlite3.connect(out)) as c:
   c.execute('PRAGMA foreign_keys=ON')
   with c:
    c.execute('CREATE TABLE local_only_vulgata_pilot(entry_id INTEGER PRIMARY KEY REFERENCES entry(id), locator TEXT, url TEXT, attested TEXT, lila_id INTEGER)')
    for l,pos,g,loc,url,att,id in rows:
     n=c.execute("INSERT INTO entry(lemma,search_key,pos,review_status) VALUES(?,?,?,'draft')",(l,norm(l),pos)).lastrowid
     j=c.execute("INSERT INTO sense(entry_id,sort_order,usage_label,review_status) VALUES(?,1,'latino biblico','draft')",(n,)).lastrowid
     c.execute("INSERT INTO sense_text(sense_id,lang,text,text_role,review_status) VALUES(?,'it',?,'editorial','draft')",(j,g))
     c.execute('INSERT INTO local_only_vulgata_pilot VALUES(?,?,?,?,?)',(n,loc,url,att,id))
     assert c.execute('SELECT lemma FROM entry WHERE search_key=?',(norm(l),)).fetchall()==[(l,)]
     assert c.execute("SELECT e.lemma FROM entry e JOIN sense s ON s.entry_id=e.id JOIN sense_text t ON t.sense_id=s.id WHERE t.lang='it' AND t.text=?",(g,)).fetchall()==[(l,)]
    verify(c)
    assert c.execute('SELECT count(*) FROM entry').fetchone()[0]==entry+len(rows)
    assert c.execute('SELECT count(*) FROM source_document').fetchone()[0]==sos
  assert digest(base)==BASE
  return dict(entries_before=entry,entries_after=entry+len(rows),new_lookup_keys=sorted(seen),direct_sql=len(rows),reverse_exact_sql=len(rows),sha256=digest(out),release=False)
 except BaseException:
  out.unlink();raise
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for a in ('base','rdf','rows','out'):p.add_argument(a,type=Path)
 a=p.parse_args();print(json.dumps(stage(a.base,a.rdf,json.loads(a.rows.read_text()),a.out),indent=2))
