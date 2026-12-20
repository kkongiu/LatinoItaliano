#!/usr/bin/env python3
"""B166: exact B163 lookup plus a separately licensed, structured historical package."""
import argparse
from collections import Counter
import hashlib
from html import escape
import json
from pathlib import Path
import shutil
import sqlite3
import sys
from urllib.parse import quote
import xml.etree.ElementTree as ET
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'b163'))
import historical as base

BASE='951429f5da0a795e6881f9a5fce3ab8822443daf9b471a5009ab41c1c07e8b42'
NOTICE=('Charlton T. Lewis e Charles Short, A Latin Dictionary, Oxford, Clarendon Press (1879). '
        'Edizione digitale Perseus Digital Library, Tufts University. Modifiche: testo reso lineare, '
        'note escluse, suddivisione secondo i tag TEI di senso e indicizzazione di lemmi e varianti. '
        'Nessuna traduzione italiana. I titoli di senso riflettono la struttura della fonte, non una revisione.')
TRACE='https://www.perseus.tufts.edu/hopper/text?doc=Perseus:text:1999.04.0059:entry='

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def walk(entry):
    """Emit raw text and opening sense markers, keeping tails and document order."""
    def visit(node, parents):
        tag=base.tag(node)
        if tag=='sense':
            ident=node.get(base.XML_ID) or node.get('id') or ''
            parents=(*parents,(ident,node.get('n') or '',node.get('level') or ''))
            yield parents,None
        if node.text:
            yield parents,node.text
        for child in node:
            if base.tag(child)!='note':
                yield from visit(child,parents)
            if child.tail:
                yield parents,child.tail
    return visit(entry,())

def spans(entry):
    path=None
    buf=[]
    for current,raw in walk(entry):
        if raw is None or current!=path:
            if buf:
                yield path,''.join(buf)
                buf=[]
            path=current
            if raw is None:
                yield path,None
        if raw is not None:
            buf.append(raw)
    if buf:
        yield path,''.join(buf)

def build(xml, baseline, license_file, out):
    if sha(xml)!=base.XML_SHA or sha(baseline)!=BASE:
        raise ValueError('Snapshot inatteso')
    if not license_file.read_text().startswith('Attribution-ShareAlike 4.0 International'):
        raise ValueError('Licenza integrale inattesa')
    out.mkdir(exist_ok=False)
    dbpath=out/'lessico-storico.sqlite'
    shutil.copyfile(baseline,dbpath)
    stats=Counter()
    try:
        with sqlite3.connect(dbpath) as db:
            db.execute('pragma foreign_keys=on')
            db.execute('''create table segments (
              id text references entries(id), seq integer, path text not null,
              text text, primary key(id,seq)) without rowid''')
            for _,node in ET.iterparse(xml,events=('end',)):
                if base.tag(node) not in ('entry','entryFree'):
                    continue
                ident=node.get(base.XML_ID) or node.get('id')
                raw=list(spans(node))
                old=db.execute('select source_text from entries where id=?',(ident,)).fetchone()
                if not old or old[0]!=' '.join(''.join(t for _,t in raw if t is not None).split()):
                    raise ValueError(f'Flat-text mismatch: {ident}')
                for i,(p,t) in enumerate(raw):
                    if t is not None and not t.strip():
                        continue
                    db.execute('insert into segments values(?,?,?,?)',
                               (ident,i,json.dumps(p,ensure_ascii=False),None if t is None else ' '.join(t.split())))
                    stats['markers' if t is None else 'text_segments']+=1
                stats['entries']+=1
                node.clear()
            if stats['entries']!=51596 or db.execute('pragma foreign_key_check').fetchone():
                raise ValueError('Incomplete extract')
            if db.execute('pragma quick_check').fetchone()!=('ok',):
                raise ValueError('Invalid extract')
            stats['keys']=db.execute('select count(*) from keys').fetchone()[0]
            db.execute('update metadata set value=? where name=?',(NOTICE,'notice'))
        (out/'NOTICE.txt').write_text(NOTICE+'\n'+base.SOURCE+'\n'+base.LICENSE+'\n'+
            'Questo archivio contiene la copia modificata; nessun dato italiano, modello o indice aggregato.\n'+
            'Tracciabilità: ID della voce, percorsi/ID TEI e rimandi a Perseus in consultazione.\n')
        shutil.copyfile(license_file,out/'CC-BY-SA-4.0.txt')
        manifest={'language':'la→en','source_tei_sha256':base.XML_SHA,'b163_sha256':BASE,'license':base.LICENSE,
                  'files':{p.name:sha(p) for p in sorted(out.iterdir())},**stats}
        (out/'MANIFEST.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
        with zipfile.ZipFile(out/'lessico-storico-b166.zip','x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for p in sorted(out.iterdir()):
                if p.suffix=='.zip':
                    continue
                info=zipfile.ZipInfo(p.name)
                info.compress_type=zipfile.ZIP_DEFLATED
                with p.open('rb') as f,z.open(info,'w') as dest:
                    shutil.copyfileobj(f,dest)
        return manifest
    except BaseException:
        shutil.rmtree(out)
        raise

def page(db,q='',ident=''):
    # Keep B163 search and escaping, replace only detail and footer.
    template=base.markup(db,q,'' if not ident else '!')
    if ident:
        row=db.execute('select lemma from entries where id=?',(ident,)).fetchone()
        if row:
            lemma=row[0]
            sections=[f'<article><h2 lang="la">{escape(lemma)}</h2><p>ID Perseus: <code>{escape(ident)}</code>'
                      f' · <a href="{escape(TRACE+quote(lemma,safe=""),quote=True)}">Cerca il lemma su Perseus</a></p>']
            for p,t in db.execute('select path,text from segments where id=? order by seq',(ident,)):
                parts=json.loads(p)
                depth=len(parts)
                if t is None:
                    path=' › '.join(label or source or '?' for source,label,_ in parts)
                    local_id=parts[-1][0]
                    heading=min(6,depth+2)
                    sections.append(f'<h{heading}>Senso {escape(path)}'
                                    f'<small> {escape(local_id)}</small></h{heading}>')
                else:
                    sections.append(f'<p lang="en">{escape(t)}</p>')
            template=template.replace('<p>Voce non trovata.</p>',''.join(sections)+'</article>',1)
    style='<style>body{font:1.04rem/1.6 system-ui;margin:1rem auto;max-width:48rem;padding:0 1rem}a{overflow-wrap:anywhere}input,button{font:inherit;margin:.25rem;max-width:90%}small{font-weight:normal}</style>'
    # html parser supplies head implicitly in the inherited compact template.
    return template.replace('<main>',style+'<main>',1).replace(escape(base.NOTICE),escape(NOTICE),1).replace(
        '</footer>','<p><a href="/lessico-storico-b166.zip">Scarica il componente storico (CC BY-SA 4.0)</a></p></footer>',1)

def serve(out,port):
    from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
    from urllib.parse import urlsplit, parse_qs
    dbpath=out/'lessico-storico.sqlite'
    archive=out/'lessico-storico-b166.zip'
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            path=urlsplit(self.path)
            if path.path=='/'+archive.name:
                self.send_response(200)
                self.send_header('Content-Type','application/zip')
                self.send_header('Content-Length',str(archive.stat().st_size))
                self.send_header('Content-Disposition',f'attachment; filename="{archive.name}"')
                self.end_headers()
                with archive.open('rb') as f:
                    shutil.copyfileobj(f,self.wfile)
                return
            if path.path!='/':
                return self.send_error(404)
            try:
                fields=parse_qs(path.query,max_num_fields=4)
            except ValueError:
                return self.send_error(400)
            with sqlite3.connect(dbpath.resolve().as_uri()+'?mode=ro',uri=True) as db:
                data=page(db,fields.get('q',[''])[0][:160],fields.get('id',[''])[0][:100]).encode()
            self.send_response(200)
            self.send_header('Content-Type','text/html; charset=utf-8')
            self.send_header('Content-Length',str(len(data)))
            self.end_headers()
            self.wfile.write(data)
    ThreadingHTTPServer(('127.0.0.1',port),Handler).serve_forever()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='mode',required=True)
    b=sub.add_parser('build')
    for s in ('xml','baseline','license','out'):
        b.add_argument(s,type=Path)
    s=sub.add_parser('serve');s.add_argument('out',type=Path);s.add_argument('--port',type=int,default=8766)
    args=p.parse_args()
    if args.mode=='build':
        print(json.dumps(build(args.xml,args.baseline,args.license,args.out)))
    else:
        serve(args.out,args.port)
