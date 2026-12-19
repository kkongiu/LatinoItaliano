#!/usr/bin/env python3
"""Build a standalone, source-only Lewis & Short lookup from pinned authorized TEI."""
import argparse
from hashlib import file_digest
from html import escape
from pathlib import Path
import re
import sqlite3
import sys
import unicodedata
from urllib.parse import parse_qs, urlencode, urlsplit
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'b160'))
from verify_authorized_tei import XML_SHA, tag

XML_ID = '{http://www.w3.org/XML/1998/namespace}id'
LICENSE = 'https://creativecommons.org/licenses/by-sa/4.0/'
SOURCE = 'https://www.perseus.tufts.edu/'
NOTICE = ('Charlton T. Lewis e Charles Short, A Latin Dictionary (1879). '
          'Edizione digitale Perseus Digital Library, Tufts University. '
          'Modifiche: testo reso lineare con spazi normalizzati, esclusione delle note editoriali, '
          'indicizzazione di lemmi e varianti grafiche. Non è una traduzione italiana.')

def key(value):
    return ''.join(c for c in unicodedata.normalize('NFD', value.casefold().strip())
                   if not unicodedata.combining(c))

def fragments(node):
    if node.text:
        yield node.text
    for child in node:
        if tag(child) != 'note':
            yield from fragments(child)
        if child.tail:
            yield child.tail

def records(xml):
    for _, node in ET.iterparse(xml, events=('end',)):
        if tag(node) not in ('entry', 'entryFree'):
            continue
        xml_id = node.get(XML_ID) or node.get('id')
        orths = [' '.join(''.join(n.itertext()).split()) for n in node
                 if tag(n) == 'orth']
        lemma = re.sub(r'\d+$', '', node.get('key', '')).strip()
        lemma = lemma or next((o for o in orths if o), '')
        if not (xml_id and lemma):
            raise ValueError('Entry has no source ID or lemma')
        body = ' '.join(''.join(fragments(node)).split())
        yield xml_id, lemma, body, sorted({key(o) for o in [lemma, *orths] if key(o)})
        node.clear()

def build(xml, target):
    with xml.open('rb') as f:
        if file_digest(f, 'sha256').hexdigest() != XML_SHA:
            raise ValueError('Unexpected authorized TEI snapshot')
    # Exclusive creation; clean up only the file created by this invocation.
    with target.open('xb'):
        pass
    try:
        with sqlite3.connect(target) as db:
            db.execute('pragma foreign_keys=on')
            db.executescript('''
                create table entries (id text primary key, lemma text not null, source_text text not null);
                create table keys (key text, id text references entries(id), primary key (key, id)) without rowid;
                create table metadata (name text primary key, value text not null) without rowid;
            ''')
            count = 0
            for xml_id, lemma, body, keys in records(xml):
                db.execute('insert into entries values(?,?,?)', (xml_id, lemma, body))
                db.executemany('insert into keys values(?,?)', ((k, xml_id) for k in keys))
                count += 1
            if count != 51596 or db.execute('pragma foreign_key_check').fetchone():
                raise ValueError(f'Unexpected extract: {count} entries')
            db.executemany('insert into metadata values(?,?)',
                           [('notice', NOTICE), ('license', LICENSE), ('source', SOURCE), ('tei_sha256', XML_SHA)])
            if db.execute('pragma quick_check').fetchone() != ('ok',):
                raise ValueError('Invalid database')
    except BaseException:
        target.unlink()
        raise

def lookup(db, query):
    return db.execute('''select e.id, e.lemma from keys k join entries e using(id)
                          where k.key=? order by e.lemma, e.id limit 100''', (key(query),)).fetchall()

def markup(db, query='', xml_id=''):
    intro = ('<!doctype html><html lang="it"><meta charset="utf-8">'
             '<meta name="viewport" content="width=device-width, initial-scale=1">'
             '<title>Lessico storico latino–inglese</title>'
             '<main><h1>Lessico storico latino–inglese</h1>'
             '<p>Fonte storica separata dal dizionario italiano. Testo originale, '
             'con citazioni latine e greche. Nessuna glossa italiana automatica.</p>'
             '<form action="/" method="get" role="search"><label for="q">Lemma latino</label> '
             '<input id="q" name="q" maxlength="160" value="' + escape(query, quote=True) +
             '"> <button>Cerca</button></form>')
    if xml_id:
        row = db.execute('select lemma,source_text from entries where id=?', (xml_id,)).fetchone()
        result = ('<article><h2 lang="la">' + escape(row[0]) + '</h2><p>ID Perseus: <code>' +
                  escape(xml_id) + '</code></p><p lang="en">' + escape(row[1]) + '</p></article>'
                  if row else '<p>Voce non trovata.</p>')
    elif query:
        links = ['<li><a href="/?' + escape(urlencode({'id': i, 'q': query}), quote=True) + '"><span lang="la">' +
                 escape(l) + '</span> <small>' + escape(i) + '</small></a></li>' for i, l in lookup(db, query)]
        result = '<h2>Voci trovate</h2><ul>' + ''.join(links) + '</ul>' if links else '<p>Nessun lemma esatto.</p>'
    else:
        result = ''
    return intro + result + '<footer><p>' + escape(NOTICE) + (
        f' <a href="{SOURCE}">Perseus</a> · <a href="{LICENSE}">CC BY-SA 4.0</a></p></footer></main></html>')

def serve(database, port):
    uri = database.resolve().as_uri() + '?mode=ro'
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            path = urlsplit(self.path)
            if path.path != '/':
                self.send_error(404)
                return
            try:
                fields = parse_qs(path.query, max_num_fields=4)
            except ValueError:
                self.send_error(400)
                return
            with sqlite3.connect(uri, uri=True) as db:
                page = markup(db, fields.get('q', [''])[0][:160], fields.get('id', [''])[0][:100]).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.send_header('Content-Length', str(len(page)))
            self.end_headers()
            self.wfile.write(page)
    ThreadingHTTPServer(('127.0.0.1', port), Handler).serve_forever()

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='mode', required=True)
    b = modes.add_parser('build')
    b.add_argument('xml', type=Path)
    b.add_argument('db', type=Path)
    s = modes.add_parser('serve')
    s.add_argument('db', type=Path)
    s.add_argument('--port', type=int, default=8763)
    args = parser.parse_args()
    build(args.xml, args.db) if args.mode == 'build' else serve(args.db, args.port)
