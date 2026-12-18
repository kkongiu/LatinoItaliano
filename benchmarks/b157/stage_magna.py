"""Generate a local-only, attestation-level medieval draft from the verified B130."""
import csv,hashlib,html,json,re,shutil,sqlite3,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'b155'))
from stage_vulgata import norm,verify,digest,BASE
URL='https://www.ancienttexts.org/library/latinlibrary/magnacarta.html'
def stage(base,text,tsv,out):
 assert not out.exists() and digest(base)==BASE
 content=html.unescape(re.sub('<[^>]*>',' ',text.read_bytes().decode('latin-1')))
 cl={int(a):b for a,b in re.findall(r'(?ms)^\s*(\d{1,2})\.\s*(.*?)(?=^\s*\d{1,2}\.\s|\Z)',content)}
 pick=list(csv.reader(tsv.open(),delimiter='\t'))
 shutil.copyfile(base,out)
 added=[]; skipped={}
 try:
  with sqlite3.connect(out) as c:
   c.execute('PRAGMA foreign_keys=ON')
   keys={norm(x) for t,cols in [('entry',['lemma','search_key']),('form',['surface','search_key']),('alias',['surface','search_key'])] for row in c.execute('SELECT '+','.join(cols)+' FROM '+t) for x in row}
   before=c.execute('SELECT count(*) FROM entry').fetchone()[0]
   c.execute('CREATE TABLE local_only_magna_pilot(entry_id INTEGER PRIMARY KEY REFERENCES entry(id), locator TEXT, url TEXT, attested TEXT)')
   new=set()
   for l,p,g,sec,s,vs in pick:
    assert re.search(r'\b'+re.escape(s)+r'\b',cl[int(sec)],re.I),(l,sec,s)
    alt={norm(x) for x in [l,s,*vs.split(',')]}
    coll=alt&(keys|new)
    if coll:skipped[l]=sorted(coll);continue
    new|=alt
    i=c.execute("INSERT INTO entry(lemma,search_key,pos,review_status) VALUES(?,?,?,'draft')",(l,norm(l),{'noun':'sostantivo','verb':'verbo'}[p])).lastrowid
    j=c.execute("INSERT INTO sense(entry_id,sort_order,usage_label,review_status) VALUES(?,1,'latino giuridico medievale','draft')",(i,)).lastrowid
    c.execute("INSERT INTO sense_text(sense_id,lang,text,text_role,review_status) VALUES(?,'it',?,'editorial','draft')",(j,g))
    c.execute("INSERT INTO local_only_magna_pilot VALUES(?,?,?,?)",(i,'Magna Carta (1215), §'+sec,URL,s))
    assert c.execute('SELECT lemma FROM entry WHERE search_key=?',(norm(l),)).fetchall()==[(l,)]
    assert c.execute('SELECT e.id,t.text FROM entry e JOIN sense s ON s.entry_id=e.id JOIN sense_text t ON t.sense_id=s.id WHERE e.id=?',(i,)).fetchall()==[(i,g)]
    added.append([l,p,g])
   assert c.execute('SELECT count(*) FROM entry').fetchone()[0]==before+len(added)
   verify(c)
  return dict(before=before,after=before+len(added),queries=added,excluded=skipped,source_sha256=digest(text),db_sha256=digest(out),release=False)
 except BaseException:
  out.unlink();raise
if __name__=='__main__':print(json.dumps(stage(*(Path(p) for p in sys.argv[1:])),ensure_ascii=False,indent=2))
