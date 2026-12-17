#!/usr/bin/env python3
"""B143: reversible quarantine of explicit machine-output contamination on a staging copy."""
import argparse, sqlite3, json, hashlib, re, shutil
from pathlib import Path
from collections import Counter
COLS='id,sense_id,lang,text,text_role,review_status,document_id,locator'
RULES={
 'machine_ui':re.compile(r'unit synonyms for matching user input',re.I),
 'technical_regulation':re.compile(r'software.{0,80}appositamente progettato o modificato',re.I|re.S),
}
CODE=re.compile(r'\b9A004\b',re.I)
REPEAT=re.compile(r'\b(\w{3,}(?: \w{2,}){0,3})\s*[,;]\s*\1\s*[,;]\s*\1\b',re.I)
def rule(t):
 if RULES['machine_ui'].search(t):return 'machine_ui'
 if RULES['technical_regulation'].search(t) and CODE.search(t):return 'technical_regulation'
 return None
def digest(rows):
 h=hashlib.sha256()
 for r in rows:h.update((json.dumps(list(r),ensure_ascii=False,separators=(',',':'))+'\n').encode())
 return h.hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--db',required=True);p.add_argument('--out',required=True);a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
 target=out/'staging.sqlite';assert Path(a.db).resolve()!=target.resolve();shutil.copyfile(a.db,target)
 with sqlite3.connect(target) as db:
  db.execute('PRAGMA foreign_keys=ON')
  allrows=lambda:db.execute('SELECT '+COLS+' FROM sense_text ORDER BY id')
  rows=list(allrows());before=digest(rows);counts=Counter();flagged=[];repeated=0
  for r in rows:
   if r[2]!='it' or r[5]!='draft':continue
   why=rule(r[3]);repeated+=bool(REPEAT.search(r[3]))
   if why:counts[why]+=1;flagged.append((*r,why))
  db.execute('CREATE TABLE b143_quarantine AS SELECT '+COLS+', CAST(NULL AS TEXT) AS reason FROM sense_text WHERE 0')
  db.execute('CREATE UNIQUE INDEX b143_quarantine_id ON b143_quarantine(id)')
  db.executemany('INSERT INTO b143_quarantine VALUES(?,?,?,?,?,?,?,?,?)',flagged)
  db.execute('CREATE VIEW b143_visible_sense_text AS SELECT t.* FROM sense_text t WHERE NOT EXISTS (SELECT 1 FROM b143_quarantine q WHERE q.id=t.id)')
  visible=lambda:db.execute('SELECT '+COLS+' FROM b143_visible_sense_text ORDER BY id')
  after=len(list(visible()));assert len(rows)-after==len(flagged)
  empty=db.execute("SELECT count(DISTINCT q.sense_id) FROM b143_quarantine q WHERE NOT EXISTS (SELECT 1 FROM b143_visible_sense_text t WHERE t.sense_id=q.sense_id AND t.lang='it')").fetchone()[0]
  affected=db.execute('SELECT count(DISTINCT s.entry_id) FROM b143_quarantine q JOIN sense s ON s.id=q.sense_id').fetchone()[0]
  checks={'quick_check':db.execute('PRAGMA quick_check').fetchone()[0],'foreign_key_violations':len(db.execute('PRAGMA foreign_key_check').fetchall())}
  assert checks=={'quick_check':'ok','foreign_key_violations':0}
  assert not any(rule(r[3]) for r in visible() if r[2]=='it' and r[5]=='draft')
  db.execute('SAVEPOINT restore_test')
  db.execute('DELETE FROM b143_quarantine')
  restored=digest(visible());assert restored==before
  db.execute('ROLLBACK TO restore_test');db.execute('RELEASE restore_test')
  assert len(list(visible()))==after
  assert digest(allrows())==before
  examples={}
  for lemma in ('laboro','saepe'):
   examples[lemma]={'quarantined':db.execute('SELECT count(*) FROM b143_quarantine q JOIN sense s ON q.sense_id=s.id JOIN entry e ON e.id=s.entry_id WHERE e.lemma=?',(lemma,)).fetchone()[0],'remaining':db.execute("SELECT count(*) FROM b143_visible_sense_text t JOIN sense s ON t.sense_id=s.id JOIN entry e ON e.id=s.entry_id WHERE e.lemma=? AND t.lang='it'",(lemma,)).fetchone()[0]}
  report={'status':'staging_view_only_not_release','physical_rows_deleted':0,'baseline_rows':len(rows),'quarantined':len(flagged),'rules':dict(counts),'remaining_rows':after,'affected_entries':affected,'senses_without_it_after':empty,'repetition_flags_before':repeated,'repetitions_not_auto_corrected':True,'distinct_flagged_texts':len({r[3] for r in flagged}),'restoration_digest_verified':restored==before,'baseline_rows_sha256':before,'checks':checks,'examples':examples}
 (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
