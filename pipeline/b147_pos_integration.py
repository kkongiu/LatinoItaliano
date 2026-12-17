#!/usr/bin/env python3
"""B147: apply pinned B130 POS classifier to B146 staging with preservation checks."""
import argparse, json, sqlite3, hashlib, subprocess, sys
from pathlib import Path
from b097_b102_pos import digest

QUERIES={
 'entry_non_pos': 'SELECT id,lemma,search_key,review_status FROM entry ORDER BY id',
 'sense': 'SELECT * FROM sense ORDER BY id',
 'sense_text': 'SELECT * FROM sense_text ORDER BY id',
 'visible_text': 'SELECT * FROM b143_visible_sense_text ORDER BY id',
 'quarantine': 'SELECT * FROM b143_quarantine ORDER BY id',
 'form': 'SELECT * FROM form ORDER BY id',
 'morphology_form': 'SELECT * FROM morphology_form ORDER BY id',
 'form_provenance': 'SELECT * FROM b144_form_provenance ORDER BY form_id',
}
def snapshot(db):
 return {name:digest(db,q) for name,q in QUERIES.items()}
def main():
 p=argparse.ArgumentParser()
 for k in ('db','evidence','baseline','report','pos-report'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args()
 baseline=json.loads(a.baseline.read_text())
 with sqlite3.connect(a.db) as db:
  before=snapshot(db)
  old={r[0]:r[1] for r in db.execute('SELECT id,pos FROM entry')}
  assert db.execute('SELECT count(*) FROM b143_quarantine').fetchone()[0]==567
  assert db.execute('SELECT count(*) FROM b144_form_provenance').fetchone()[0]==96
 subprocess.run([sys.executable,str(Path(__file__).with_name('b097_b102_pos.py')),'--db',str(a.db),'--evidence',str(a.evidence),'--report',str(a.pos_report)],check=True)
 result=json.loads(a.pos_report.read_text())
 with sqlite3.connect(a.db) as db:
  assert before==snapshot(db), 'non-POS tables changed'
  assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
  assert not db.execute('PRAGMA foreign_key_check').fetchall()
  new=dict(db.execute('SELECT id,pos FROM entry'))
  changed={k for k in old if old[k]!=new[k]}
  proven={r[0] for r in db.execute('SELECT entry_id FROM pos_enrichment')}
  assert changed==proven
  assert all(not old[k] or old[k].strip().lower() in ('','unknown') for k in changed)
  for key in ('unknown_before','unknown_after','methods'):
   assert result[key]==baseline[key], (key,result[key],baseline[key])
  assert {x['entry_id'] for x in result['unresolved']}=={x['entry_id'] for x in baseline['unresolved']}
  assert len(changed)==41928
  db.execute("UPDATE build_metadata SET value='b147-pos-staging' WHERE key='demo_version'")
  db.commit()
 report={'status':'staging_only','changed_pos':len(changed),'unknown_before':result['unknown_before'],'unknown_after':result['unknown_after'],'methods_match_b130':True,'unresolved_ids_match_b130':True,'all_selected_non_pos_digests_preserved':True,'preservation_digests':before,'quarantined_preserved':567,'new_morphological_analyses_preserved':96,'integrity':'ok','foreign_key_violations':0,'limitations':['B130 classification reconstructed from pinned inputs; aggregate methods and unresolved IDs checked, not original per-entry POS digest','No historical reverse-index import','No independent linguistic validation'],'release_allowed':False}
 a.report.parent.mkdir(parents=True,exist_ok=True)
 a.report.write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({k:v for k,v in report.items() if k!='preservation_digests'},indent=2))
if __name__=='__main__':main()
