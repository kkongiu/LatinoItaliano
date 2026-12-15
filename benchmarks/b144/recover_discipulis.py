#!/usr/bin/env python3
"""B144: exact, source-gated recovery on a new private SQLite copy only."""
import argparse,csv,hashlib,json,re,shutil,sqlite3,unicodedata
from pathlib import Path

PINS={'lexemes':'0b0a019be79c60414630df6ea42bd4e0d8259acd','forms':'45f2105da5e157d14ab90f76f932d2271629a442','cells':'22726719342ce866db6f5f2c447773eff56d65ed','lila':'985b670fc6bf5db43947998784088cb89487539f'}
LS='421782f2b444f2705077745e7b0455314bb0ebaee3d66acf0110f88e4b5a121c'
DB='681b6646053c7d9c2bc17864736b15ccf9d9388f67f7ef839d7ef9f97084796d'
ENTRIES=[('discipula','99612','n1','feminine','f.', 'ae','n14170'),('discipulus','99613','n2','masculine','m.','i','n14173')]
TARGET='discipulis'
CONTROLS=['discipula','discipulus','discipuli','discipulas','discipulos','disciplina','condiscipulis','puellis','amicis','servis','rosīs','fabulam','narrat','pueri','magistra','laeti','audiunt','malis','MALIS','discipuliss','discipulix','']
def sha(p,kind='sha256'):
 h=hashlib.new(kind)
 if kind=='sha1': h.update(f'blob {p.stat().st_size}\0'.encode())
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1<<20),b''): h.update(b)
 return h.hexdigest()
def norm(s):return ''.join(c for c in unicodedata.normalize('NFD',s.lower()) if not unicodedata.combining(c)).replace('j','i').replace('v','u')
def records(db,k):
 return [
 db.execute('select id,lemma from entry where search_key=? order by id',(k,)).fetchall(),
 db.execute('select entry_id,analysis_code from form where search_key=? order by entry_id,analysis_code',(k,)).fetchall(),
 db.execute('select entry_id,analysis_code from app_morphology_lookup where search_key=? order by entry_id,analysis_code',(k,)).fetchall()]
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['baseline','out','source-dir','ls']:p.add_argument('--'+name,required=True,type=Path)
 a=p.parse_args()
 assert not a.out.exists() and sha(a.baseline)==DB and sha(a.ls)==LS
 paths={k:a.source_dir/(k+('.ttl' if k=='lila' else '.csv')) for k in PINS}
 assert all(sha(paths[k],'sha1')==v for k,v in PINS.items())
 def source_rows(k):
  with paths[k].open(encoding='utf-8-sig',newline='') as f: yield from csv.DictReader(f)
 assert not any(norm(r['lexeme_id'].rsplit('_',1)[0]) in {e[0] for e in ENTRIES} for r in source_rows('lexemes'))
 assert not any(norm(r['orth_form'])==TARGET for r in source_rows('forms'))
 ttl=paths['lila'].read_text();xml=a.ls.read_text()
 for lemma,ident,typ,gender,g,end,eid in ENTRIES:
  block=re.search(rf'^lilaLemma:{ident} a lila:Lemma;\n(?:  .*\n)+',ttl,re.M)[0]
  assert all(s in block for s in (f'rdfs:label "{lemma}"','lila:hasPOS lila:noun',f'lila:hasInflectionType lila:{typ}',f'lila:hasGender lila:{gender}'))
  block=re.search(rf'<entryFree id="{eid}"[^>]+key="{lemma}">(.+?)</entryFree>',xml,re.S)[1]
  assert re.search(rf'<itype>\s*{end}\s*</itype>\s*,?\s*<gen>{re.escape(g)}</gen>',block)
 shutil.copyfile(a.baseline,a.out)
 with sqlite3.connect(a.out) as db:
  db.execute('PRAGMA foreign_keys=ON')
  before={k:records(db,norm(k)) for k in CONTROLS}
  assert records(db,TARGET)==[[],[],[]]
  doc=db.execute("select id from source_document where source_key='perseus-ls' and sha256=?",(LS,)).fetchone()[0]
  inserted=[]
  for lemma,ident,typ,gender,g,end,eid in ENTRIES:
   [(entry,)] = db.execute("select id from entry where search_key=? and pos='sostantivo'",(lemma,)).fetchall()
   for code,label in [('dat','Dativo'),('abl','Ablativo')]:
    locator=f'TEI:{eid}; LiLa:lemma/{ident}; inferred:{typ}/plural/{code}'
    note=f'{label} plurale (candidato, da paradigma)'
    f=db.execute('insert into form(entry_id,surface,search_key,analysis_code,analysis_it,document_id,source_locator) values(?,?,?,?,?,?,?)',(entry,TARGET,TARGET,'b144.'+code+'.pl',note,doc,locator)).lastrowid
    db.execute("insert into form_review values(?,'draft')",(f,))
    inserted.append((lemma,code))
  after=records(db,TARGET)
  assert len(after[1])==4 and after[0]==after[2]==[]
  assert all(records(db,norm(k))==v for k,v in before.items())
  assert db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall()
 assert sha(a.baseline)==DB
 with sqlite3.connect(a.out) as db, sqlite3.connect(a.baseline) as origin:
  # Strong row-level check: all tables except form and form_review are byte-value identical in row order.
  ts=[r[0] for r in origin.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'")]
  for table in ts:
   n='"'+table.replace('"','""')+'"'
   cond=" where search_key<>'discipulis'" if table=='form' else (" where form_id not in (select id from form where search_key='discipulis')" if table=='form_review' else '')
   from itertools import zip_longest
   assert all(x==y for x,y in zip_longest(db.execute('select * from '+n+cond+' order by rowid'),origin.execute('select * from '+n+' order by rowid'))),table
 print(json.dumps({'baseline_sha256':DB,'staging_sha256':sha(a.out),'latinf_lexemes':0,'latinf_target_forms':0,'lila_sha1':PINS['lila'],'inserted':inserted,'sql_controls':len(before),'tables_unchanged_except_4_forms_and_4_reviews':len(ts),'integrity':'ok'},indent=2))
if __name__=='__main__':main()
