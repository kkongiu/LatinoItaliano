"""Verify B166 package and exercise the real HTTP entrypoint."""
import argparse
from hashlib import file_digest
import io
import json
from pathlib import Path
import random
import socket
import sqlite3
import subprocess
import sys
import time
from urllib.parse import urlencode
from urllib.request import urlopen
from zipfile import ZipFile

from structured import sha, BASE

def check(out, prior):
    assert sha(prior)==BASE
    dbpath=out/'lessico-storico.sqlite'
    expected=json.loads((out/'MANIFEST.json').read_text())
    for name,digest in expected['files'].items():
        assert sha(out/name)==digest,name
    with sqlite3.connect(dbpath.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.execute('attach database ? as prior',(prior.resolve().as_uri()+'?mode=ro',))
        for table in ('entries','keys'):
            for first,second in (('main','prior'),('prior','main')):
                assert db.execute(f'select * from {first}.{table} except select * from {second}.{table} limit 1').fetchone() is None
        # Holdout seeded from the stable baseline, excluding small hand-worked examples.
        ids=[i for (i,) in db.execute("select id from entries where lower(lemma) not in ('amo','sum','amare') order by id")]
        chosen=random.Random('B166 structure holdout v1').sample(ids,64)
        for i in chosen:
            assert db.execute('select 1 from segments where id=? and text is not null',(i,)).fetchone()
            for p, in db.execute('select path from segments where id=? and text is null',(i,)):
                assert json.loads(p),i
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        port=s.getsockname()[1]
    run=subprocess.Popen([sys.executable,str(Path(__file__).with_name('structured.py')),'serve',str(out),'--port',str(port)],
                         stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        root=f'http://127.0.0.1:{port}/'
        for _ in range(50):
            try:
                with urlopen(root,timeout=2) as r:
                    assert 'Nessuna glossa italiana automatica' in r.read().decode()
                break
            except OSError:
                time.sleep(.05)
        else:
            raise TimeoutError('No HTTP response')
        def page(**params):
            with urlopen(root+'?'+urlencode(params),timeout=3) as r:
                return r.read().decode()
        assert 'Voci trovate' in page(q='amō')
        assert page(q='sum').count('<small>')==3
        assert 'Nessun lemma esatto' in page(q='zzzzzz-lat')
        assert 'Voce non trovata' in page(id='not-an-id')
        chapters=0
        for i in chosen:
            detail=page(id=i)
            assert f'<code>{i}</code>' in detail and 'lang="en"' in detail
            chapters+= 'Senso ' in detail
        with urlopen(root+'lessico-storico-b166.zip',timeout=6) as r:
            assert r.headers.get_content_type()=='application/zip'
            assert 'attachment' in r.headers['Content-Disposition']
            archive=r.read()
        assert archive==(out/'lessico-storico-b166.zip').read_bytes()
        with ZipFile(io.BytesIO(archive)) as z:
            assert z.testzip() is None
            assert set(z.namelist())=={*expected['files'],'MANIFEST.json'}
            for name,digest in expected['files'].items():
                with z.open(name) as f:
                    assert file_digest(f,'sha256').hexdigest()==digest
        return {'holdout_entries':len(chosen),'holdout_tei_sense_entries':chapters,
                'zip_bytes':len(archive),'zip_sha256':sha(out/'lessico-storico-b166.zip')}
    finally:
        run.terminate()
        run.wait(5)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    p.add_argument('baseline',type=Path)
    args=p.parse_args()
    print(json.dumps(check(args.out,args.baseline)))
