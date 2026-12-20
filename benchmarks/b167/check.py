"""Reconcile every static key, detail segment and ZIP member against B166."""
import argparse
import json
from pathlib import Path
import sqlite3
from zipfile import ZipFile
from build import bucket,digest

def verify(dbpath, root):
    d=root/'dati'
    m=json.loads((d/'manifest.json').read_text())
    archive=root/'lessico-storico-dati.zip'
    with ZipFile(archive) as z:
        assert set(z.namelist()) == {*m['files'],'manifest.json'}
        assert z.testzip() is None
        for name,(size,sha) in m['files'].items():
            f=d/name
            assert f.stat().st_size==size and digest(f)==sha
            assert z.read(name)==f.read_bytes()
    pairs=set(); details={}
    for p in (d/'indice').glob('*.json'):
        for k,r in json.loads(p.read_bytes()).items():
            assert bucket(k)==p.stem
            for i,lemma,shard in r:
                assert (k,i) not in pairs
                pairs.add((k,i))
                if i not in details:
                    details[i]=(lemma,shard)
                assert details[i]==(lemma,shard)
    with sqlite3.connect(dbpath.resolve().as_uri()+'?mode=ro',uri=True) as db:
        assert pairs==set(db.execute('select key,id from keys'))
        seen=set()
        for p in (d/'voci').glob('*.json'):
            for i,(lemma,segments) in json.loads(p.read_bytes()).items():
                assert i not in seen and details[i]==(lemma,p.stem)
                assert segments==[t if t is not None else json.loads(path) for path,t in
                    db.execute('select path,text from segments where id=? order by seq',(i,))]
                seen.add(i)
        assert seen==set(details)
    print(f'{len(seen)} detailed entries and {len(pairs)} lookup pairs match B166 exactly')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('db',type=Path);p.add_argument('dist',type=Path)
    a=p.parse_args();verify(a.db,a.dist)
