"""Audit legacy lineage and extract one independently licensed lane locally.
Inputs: exact live.sqlite, b070.sqlite and pinned LatInfLexi files in cwd.
No network, no release side effects; never put the SQLite output in Git.
"""
import csv, hashlib, json, sqlite3, unicodedata
from pathlib import Path

def sha(path):
    with open(path,'rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
def blob(path):
    h=hashlib.sha1(f'blob {Path(path).stat().st_size}\0'.encode())
    with open(path,'rb') as f:
        for chunk in iter(lambda:f.read(1048576),b''):
            h.update(chunk)
    return h.hexdigest()
def key(s):
    k=''.join(c for c in unicodedata.normalize('NFD',s.casefold()) if unicodedata.category(c)!='Mn').strip().replace('j','i').replace('v','u')
    return k if k.isalpha() else None
def rows(name):
    with open(f'LatInfLexi-{name}.csv',encoding='utf-8-sig',newline='') as f:
        yield from csv.DictReader(f)

def main():
    hashes={'LICENSE':'c0338f7a5f59e3bbcbc6f144d164d4f61b32fc62','LatInfLexi-cells.csv':'22726719342ce866db6f5f2c447773eff56d65ed','LatInfLexi-forms.csv':'45f2105da5e157d14ab90f76f932d2271629a442','LatInfLexi-lexemes.csv':'0b0a019be79c60414630df6ea42bd4e0d8259acd'}
    assert all(blob(p)==v for p,v in hashes.items())
    pinned={'live.sqlite':'681b6646053c7d9c2bc17864736b15ccf9d9388f67f7ef839d7ef9f97084796d','b070.sqlite':'227537bf45f6016391866f24308a604459954781b6a28027a2224f5213f2f08c'}
    assert all(sha(p)==v for p,v in pinned.items())
    out=Path('latinflexi-b159.sqlite')
    if out.exists(): raise FileExistsError(out)
    with sqlite3.connect(out.resolve().as_uri(),uri=True) as db:
        db.execute('pragma foreign_keys=on')
        db.execute('attach ? as live',(Path('live.sqlite').resolve().as_uri()+'?mode=ro',))
        db.execute('attach ? as old',(Path('b070.sqlite').resolve().as_uri()+'?mode=ro',))
        def n(sql): return db.execute(sql).fetchone()[0]
        def compare(a,b):
            return [n(f'SELECT count(*) FROM ({a} EXCEPT {b})'),n(f'SELECT count(*) FROM ({b} EXCEPT {a})')]
        legacy={}
        for tab in ['entry','sense','sense_text','form','form_review','form_topic','draft_identity','editorial_sense_queue']:
            scope=' where document_id is null' if tab in ('form','sense_text') else ''
            left=f'SELECT * FROM old.{tab}'
            right=f'SELECT * FROM live.{tab}{scope}'
            diff=compare(left,right)
            assert diff[0]==0 and (tab in ('entry','sense') or diff[1]==0), (tab,diff)
            legacy[tab]={'old':n(f'SELECT count(*) FROM old.{tab}'), 'differences':diff}
        partition={}
        for name,query in {
          'original_b070':'SELECT count(*) FROM old.entry',
          'perseus_linked':'SELECT count(DISTINCT entry_id) FROM live.entry_source',
          'latinflexi_synthetic_entries':'SELECT count(*) FROM live.app_morphology_entry',
          'unmatched_or_overlap':"""SELECT count(*) FROM live.entry e LEFT JOIN old.entry o USING(id)
            LEFT JOIN live.entry_source s ON s.entry_id=e.id
            LEFT JOIN live.app_morphology_entry m ON m.entry_id=e.id
            WHERE (o.id IS NOT NULL)+(s.entry_id IS NOT NULL)+(m.entry_id IS NOT NULL)<>1""",
          'latinflexi_app_keys_differ':"""SELECT count(*) FROM live.app_morphology_entry m
            JOIN live.morphology_lexeme l ON l.id=m.lexeme JOIN live.entry e ON e.id=m.entry_id
            WHERE l.search_key IS NOT e.search_key OR l.lemma_candidate IS NOT e.lemma""",
        }.items(): partition[name]=n(query)
        assert partition['unmatched_or_overlap']==0
        assert sum(partition[k] for k in ('original_b070','perseus_linked','latinflexi_synthetic_entries'))==n('SELECT count(*) FROM live.entry')
        for tab in ['morphology_lexeme','morphology_cell','morphology_form']:
            db.execute(db.execute('SELECT sql FROM live.sqlite_master WHERE type=? AND name=?',('table',tab)).fetchone()[0])
        db.executemany('INSERT INTO morphology_lexeme VALUES(?,?,?,?)',((r['lexeme_id'],r['lexeme_id'].rsplit('_',1)[0],key(r['lexeme_id'].rsplit('_',1)[0]),r['POS']) for r in rows('lexemes')))
        db.executemany('INSERT INTO morphology_cell VALUES(?,?,?,?)',((r['cell_id'],r['ud'],r['unimorph'],r['POS']) for r in rows('cells')))
        db.executemany('INSERT INTO morphology_form VALUES(?,?,?,?,?,?)',((r['form_id'],r['lexeme'],r['cell'],r['orth_form'],k,int(r['frequency']) if r['frequency'].isdigit() else None) for r in rows('forms') if r['orth_form'] not in ('','#DEF#') and (k:=key(r['orth_form']))))
        db.execute('CREATE INDEX latinflexi_lookup ON morphology_form(search_key)')
        db.execute('CREATE INDEX latinflexi_paradigm ON morphology_form(lexeme,cell)')
        morphology={}
        for tab in ['morphology_lexeme','morphology_cell','morphology_form']:
            diff=compare(f'SELECT * FROM main.{tab}',f'SELECT * FROM live.{tab}')
            assert diff==[0,0],(tab,diff)
            morphology[tab]=n(f'SELECT count(*) FROM main.{tab}')
        assert db.execute('PRAGMA main.quick_check').fetchall()==[('ok',)]
        assert db.execute('PRAGMA main.foreign_key_check').fetchall()==[]
        queries={}
        for token in ('abaliēnō','amabāmus','fūerunt','nonexistent'):
            q='SELECT count(*) FROM main.morphology_form WHERE search_key=?'
            queries[token]=db.execute(q,(key(token),)).fetchone()[0]
        assert all(queries[k]>0 for k in ('abaliēnō','amabāmus','fūerunt')) and queries['nonexistent']==0
    print(json.dumps({'base_sha256':pinned,'source_git_blobs':hashes,'legacy_b070':legacy,'public_entry_partition':partition,'standalone_morphology_exact_match':morphology,'lookup':queries,'export_sha256':sha(out), 'export_bytes':out.stat().st_size},ensure_ascii=False,indent=2))
if __name__=='__main__': main()
