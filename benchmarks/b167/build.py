"""Generate a read-only static B167 preview and standalone CC BY-SA data ZIP."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import zipfile

PIN='1ee18ec69a2ccc9fc008a878422a00e96fd058d8c735371250d7b212edba53a4'
MAX=256*1024

def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def bucket(key):
    h=0
    for c in key:
        h=(31*h+ord(c))%512
    return f'{h:03x}'

def dump(data):
    return json.dumps(data,ensure_ascii=False,separators=(',',':')).encode()+b'\n'

def build(package,out):
    dbpath=package/'lessico-storico.sqlite'
    if digest(dbpath)!=PIN:
        raise ValueError('B166 snapshot mismatch')
    out.mkdir(exist_ok=False)
    d=out/'dati'
    (d/'indice').mkdir(parents=True)
    (d/'voci').mkdir()
    with sqlite3.connect(dbpath.resolve().as_uri()+'?mode=ro',uri=True) as db:
        rows={}
        entries=dict(db.execute('select id,lemma from entries order by id'))
        for i,path,text in db.execute('select id,path,text from segments order by id,seq'):
            item=text if text is not None else json.loads(path)
            rows.setdefault(i,[]).append(item)
        assert set(rows)==set(entries) and len(rows)==51596
        groups={}
        chunk={}; current=0; size=3
        def flush():
            (d/'voci'/f'{current:04x}.json').write_bytes(dump(chunk))
        for i,lemma in entries.items():
            value=[lemma,rows[i]]
            piece=len(dump({i:value}))-3
            if piece+3>MAX:
                raise ValueError(f'One entry exceeds cap: {i}')
            if chunk and size+piece+1>MAX:
                flush()
                current+=1
                chunk={}; size=3
            size+=piece+bool(chunk)
            chunk[i]=value
            groups[i]=f'{current:04x}'
        if chunk:
            flush()
        index=defaultdict(dict)
        count=0
        for key,i in db.execute('select k.key,e.id from keys k join entries e using(id) order by k.key,e.lemma,e.id'):
            index[bucket(key)].setdefault(key,[]).append([i,entries[i],groups[i]])
            count+=1
        assert count==69322
        for b in range(512):
            name=f'{b:03x}'
            (d/'indice'/f'{name}.json').write_bytes(dump(index[name]))
    for name in ('NOTICE.txt','CC-BY-SA-4.0.txt'):
        shutil.copyfile(package/name,d/name)
    with (d/'NOTICE.txt').open('a') as f:
        f.write('B167: suddivisione in blocchi JSON di indice e voci. I dati modificati sono scaricabili integralmente in questo archivio.\n')
    files={p.relative_to(d).as_posix():[p.stat().st_size,digest(p)] for p in sorted(d.rglob('*')) if p.is_file()}
    assert max(n for n,_ in files.values())<=MAX
    (d/'manifest.json').write_bytes(dump({'version':'B167','language':'la→en','entries':len(entries),'lookup_pairs':count,
        'source_db_sha256':PIN,'source_tei_sha256':json.loads((package/'MANIFEST.json').read_text())['source_tei_sha256'],
        'license':'CC BY-SA 4.0','files':files}))
    archive=out/'lessico-storico-dati.zip'
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for p in sorted(d.rglob('*')):
            if p.is_file():
                info=zipfile.ZipInfo(p.relative_to(d).as_posix());info.compress_type=zipfile.ZIP_DEFLATED
                with p.open('rb') as f,z.open(info,'w') as dest:
                    shutil.copyfileobj(f,dest)
    assert archive.stat().st_size < 24*1024*1024
    for name in ('index.html','app.js'):
        shutil.copyfile(Path(__file__).with_name(name),out/name)
    print(json.dumps({'entries':len(entries),'keys':count,'shards':len(files)-2,'max_bytes':max(n for n,_ in files.values()),
        'zip_bytes':archive.stat().st_size,'zip_sha256':digest(archive)}))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('package',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args();build(a.package,a.out)
