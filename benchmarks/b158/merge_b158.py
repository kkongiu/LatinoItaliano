"""Private trial merge. Preserve all existing lexical rows; reconcile only candidate provenance."""
import hashlib,json,shutil,sqlite3,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'b155'))
from stage_vulgata import digest,verify

def merge(root):
    base=root/'base.sqlite'; bible=root/'biblical.sqlite'; med=root/'medieval.sqlite'; out=root/'b158.sqlite'
    expected={'base.sqlite':'681b6646053c7d9c2bc17864736b15ccf9d9388f67f7ef839d7ef9f97084796d','biblical.sqlite':'fcc7e8420f4ea9fa887e68bffb685e636a59e1b985189d779504c16e426a7b37','medieval.sqlite':'a395abda1e8cc0e8e28b2a466f6de108476d7c63361d982d9f90d8f7cf52e312'}
    for n,h in expected.items():assert digest(root/n)==h,n
    old=root/'imported.xml';good=root/'lat.ls.perseus-eng1.xml'
    old_sha=digest(old);good_sha=digest(good)
    assert old_sha=='421782f2b444f2705077745e7b0455314bb0ebaee3d66acf0110f88e4b5a121c'
    assert good_sha=='3a5847257eca38dcf8ac334efd7b6e7e26f537a28a2949e208774b862bd8542c'
    x,y=[p.read_bytes().split(b'<text>',1) for p in (old,good)]
    assert len(x)==len(y)==2 and x[1]==y[1]
    assert b'Do not use without express permission' in x[0] and b'creativecommons.org/licenses/by-sa/4.0/' in y[0]
    authorship=hashlib.sha256(b'<text>'+x[1]).hexdigest()
    assert authorship=='0155e59ac2472fd17d852299548823897a674aa81be8371b534f9693ae7a5b05'
    assert not out.exists()
    shutil.copyfile(bible,out)
    with sqlite3.connect(out.as_uri()+'?mode=rw',uri=True) as c:
        c.execute('PRAGMA foreign_keys=ON')
        for s,p in [('med',med),('base',base)]:c.execute(f'ATTACH DATABASE ? AS {s}',(p.as_uri()+'?mode=ro',))
        c.execute('CREATE TABLE local_only_magna_pilot(entry_id INTEGER PRIMARY KEY REFERENCES entry(id), locator TEXT, url TEXT, attested TEXT)')
        for rid,l,k,p,loc,url,att in c.execute('SELECT e.id,e.lemma,e.search_key,e.pos,m.locator,m.url,m.attested FROM med.entry e JOIN med.local_only_magna_pilot m ON m.entry_id=e.id ORDER BY e.id').fetchall():
            assert not c.execute('SELECT 1 FROM entry WHERE search_key=?',(k,)).fetchall()
            i=c.execute("INSERT INTO entry(lemma,search_key,pos,review_status) VALUES(?,?,?,'draft')",(l,k,p)).lastrowid
            j=c.execute("INSERT INTO sense(entry_id,sort_order,usage_label,review_status) VALUES(?,1,'latino giuridico medievale','draft')",(i,)).lastrowid
            g,=c.execute('SELECT t.text FROM med.sense_text t JOIN med.sense s ON s.id=t.sense_id WHERE s.entry_id=?',(rid,)).fetchone()
            c.execute("INSERT INTO sense_text(sense_id,lang,text,text_role,review_status) VALUES(?,'it',?,'editorial','draft')",(j,g))
            c.execute('INSERT INTO local_only_magna_pilot VALUES(?,?,?,?)',(i,loc,url,att))
        before=c.execute('SELECT count(*) FROM base.entry').fetchone()[0]
        after=c.execute('SELECT count(*) FROM entry').fetchone()[0]
        assert (before,after)==(60510,60539)
        cols={'entry_source':'locator','sense_source':'locator','sense_text':'locator','form':'source_locator','example':'source_locator','abbreviation':None}
        counts={}
        for t,col in cols.items():
            n=c.execute(f'SELECT count(*) FROM {t} WHERE document_id=1').fetchone()[0]
            counts[t]=n
            if n and col is not None:
                assert not c.execute(f'SELECT 1 FROM {t} WHERE document_id=1 AND ({col} IS NULL OR trim({col})="") LIMIT 1').fetchall()
        assert c.execute("UPDATE source_document SET sha256=?,version_label=?,license_label=?,attribution=? WHERE id=1 AND sha256=? AND redistribution_status='pending'",
                     (good_sha,'XML con licenza esplicita, corpo identico; revisione di distribuzione pendente','CC BY-SA 4.0 (avviso esplicito dello snapshot; migrazione locale)','Perseus Digital Library (Tufts University); Charlton T. Lewis e Charles Short, Oxford, Clarendon Press, 1879. https://www.perseus.tufts.edu/',old_sha)).rowcount==1
        verify(c)
        changes={}
        for t, in c.execute("SELECT name FROM base.sqlite_schema WHERE type='table' ORDER BY name").fetchall():
            ident='"'+t+'"'
            n=c.execute(f'SELECT count(*) FROM (SELECT * FROM main.{ident} EXCEPT SELECT * FROM base.{ident})').fetchone()[0]
            m=c.execute(f'SELECT count(*) FROM (SELECT * FROM base.{ident} EXCEPT SELECT * FROM main.{ident})').fetchone()[0]
            if n or m:changes[t]=[n,m]
        assert changes==dict(entry=[29,0],sense=[31,0],sense_text=[31,0],source_document=[1,1]),changes
        rows=[]
        for table,reg in [('local_only_vulgata_pilot','Biblico'),('local_only_magna_pilot','Medievale')]:
            rows.extend([dict(lemma=l,pos=p,gloss=g,source=loc,url=url,attested=att,register=reg) for l,p,g,loc,url,att in c.execute(f'SELECT e.lemma,e.pos,t.text,m.locator,m.url,m.attested FROM {table} m JOIN entry e ON e.id=m.entry_id JOIN sense s ON s.entry_id=e.id AND s.sort_order=1 JOIN sense_text t ON t.sense_id=s.id ORDER BY e.lemma')])
        assert len(rows)==29
    (root/'trial.json').write_text(json.dumps(rows,ensure_ascii=False)+'\n')
    return dict(before=before,after=after,original_sha=old_sha,authorized_sha=good_sha,shared_body_sha=authorship,source_links=counts,delta=changes,release=False,sha256=digest(out))
if __name__=='__main__':print(json.dumps(merge(Path.cwd()),ensure_ascii=False,indent=2))
