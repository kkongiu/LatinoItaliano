#!/usr/bin/env python3
"""B144: staged, editorially proposed regular noun paradigms. No mass inference."""
import argparse, json, shutil, sqlite3, zipfile
from pathlib import Path
MANIFEST=[(18703,'discipulus','2m','discipuli'),(18700,'discipula','1','discipulae'),(32133,'magistra','1','magistrae'),(32728,'matertera','1','materterae'),(12932,'cista','1','cistae'),(11218,'capsula','1','capsulae'),(34477,'mulus','2m','muli'),(34343,'mula','1','mulae')]
CASES=['NOM','GEN','DAT','ACC','ABL','VOC']
IT=dict(zip(CASES,['nominativo','genitivo','dativo','accusativo','ablativo','vocativo']))
ENDINGS={'1':{'SG':['a','ae','ae','am','a','a'],'PL':['ae','arum','is','as','is','ae']},'2m':{'SG':['us','i','o','um','o','e'],'PL':['i','orum','is','os','is','i']}}
def key(s):return s.lower().replace('v','u').replace('j','i')
def paradigm(lemma,kind):
 stem=lemma[:-1] if kind=='1' else lemma[:-2]
 return [(stem+end,f'N;{case};{num}',f'Candidato B144 · {IT[case]} {"singolare" if num=="SG" else "plurale"}') for num,ends in ENDINGS[kind].items() for case,end in zip(CASES,ends)]
def hits(db,q):
 q=key(q)
 return {r[0] for r in db.execute('''SELECT id FROM entry WHERE search_key=? UNION SELECT entry_id FROM form WHERE search_key=? UNION SELECT entry_id FROM app_morphology_lookup WHERE search_key=? UNION SELECT l.entry_id FROM app_morphology_lookup f JOIN app_morphology_link l ON l.paradigm_id=f.entry_id WHERE f.search_key=?''',(q,q,q,q))}
def usable(db,eid):return bool(db.execute("SELECT 1 FROM sense s JOIN b143_visible_sense_text t ON t.sense_id=s.id WHERE s.entry_id=? AND t.lang='it' AND length(trim(t.text))>0 LIMIT 1",(eid,)).fetchone())
def probes(db,targets):
 out=[]
 for x in targets:
  ids=hits(db,x['token']); expected={r[0] for r in db.execute('SELECT id FROM entry WHERE search_key=?',(key(x['expected']),))}; match=ids&expected
  out.append({**x,'found':bool(match),'found_with_gloss':any(usable(db,i) for i in match),'candidate_count':len(ids)})
 return out
def main():
 p=argparse.ArgumentParser();p.add_argument('--db',required=True);p.add_argument('--benchmark',required=True);p.add_argument('--out',required=True);a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
 source=Path(a.db);dest=out/'staging.sqlite';assert source.resolve()!=dest.resolve();shutil.copyfile(source,dest)
 with zipfile.ZipFile(a.benchmark) as z:cases=json.loads(z.read('student-lab-evidence.json'));bench=json.loads(z.read('benchmark-results.json'))
 targets=[{'case':c['id'],'token':x['token'],'expected':x['expected']} for c in cases for x in c['targets']]
 fixed=[('discipulis','discipulus'),('discipulorum','discipulus'),('discipule','discipulus'),('discipularum','discipula'),('discipulas','discipula'),('magistrarum','magistra'),('magistrae','magistra'),('materteris','matertera'),('materteram','matertera'),('cistarum','cista'),('cistam','cista'),('capsulis','capsula'),('capsulae','capsula'),('mulos','mulus'),('mulorum','mulus'),('mularum','mula'),('mulam','mula')]
 fixed=[{'token':t,'expected':e} for t,e in fixed]
 with sqlite3.connect(dest) as db:
  db.execute('PRAGMA foreign_keys=ON')
  baseline=db.execute('SELECT count(*) FROM form').fetchone()[0]
  before=probes(db,targets); fixed_before=probes(db,fixed)
  bench_before={x['query']:hits(db,x['query']) for x in bench if not x['reverse']}
  pairs=[]; entries=[]
  for eid,lemma,kind,gen in MANIFEST:
   assert db.execute('SELECT search_key FROM entry WHERE id=?',(eid,)).fetchone()==(key(lemma),)
   assert db.execute('SELECT count(*) FROM form WHERE entry_id=?',(eid,)).fetchone()[0]==0
   assert db.execute('SELECT count(*) FROM app_morphology_link WHERE entry_id=?',(eid,)).fetchone()[0]==0
   forms=paradigm(lemma,kind); assert len(forms)==12 and any(s==gen and c=='N;GEN;SG' for s,c,_ in forms)
   entries.append({'entry_id':eid,'lemma':lemma,'declension':kind,'genitive':gen,'has_gloss':usable(db,eid),'status':'editorial_candidate_not_independently_reviewed'})
   for surface,code,label in forms:pairs.append((eid,surface,key(surface),code,label))
  new_keys={r[2] for r in pairs}; absent_before=sum(not hits(db,k) for k in new_keys)
  db.execute('CREATE TABLE b144_form_provenance(form_id INTEGER PRIMARY KEY REFERENCES form(id),rule TEXT NOT NULL,status TEXT NOT NULL)')
  for row in pairs:
   cur=db.execute('INSERT INTO form(entry_id,surface,search_key,analysis_code,analysis_it) VALUES(?,?,?,?,?)',row)
   db.execute('INSERT INTO b144_form_provenance VALUES(?,?,?)',(cur.lastrowid,'manual_regular_noun_paradigm','candidate'))
  after=probes(db,targets); fixed_after=probes(db,fixed)
  assert all(not x['found'] or y['found'] for x,y in zip(before,after)); assert all(x['found'] for x in fixed_after)
  assert all(ids<=hits(db,q) for q,ids in bench_before.items())
  assert db.execute('SELECT count(*) FROM form').fetchone()[0]==baseline+len(pairs)
  assert db.execute('PRAGMA quick_check').fetchone()[0]=='ok';assert not db.execute('PRAGMA foreign_key_check').fetchall()
  db.execute('SAVEPOINT reversal');ids=[r[0] for r in db.execute('SELECT form_id FROM b144_form_provenance')];db.execute('DELETE FROM b144_form_provenance');db.executemany('DELETE FROM form WHERE id=?',[(i,) for i in ids]);assert db.execute('SELECT count(*) FROM form').fetchone()[0]==baseline;assert probes(db,targets)==before;db.execute('ROLLBACK TO reversal');db.execute('RELEASE reversal')
  report={'status':'staging_candidates_only','baseline_form_rows':baseline,'added_form_rows':len(pairs),'distinct_surface_keys':len(new_keys),'previously_unrecognized_surface_keys':absent_before,'entries':entries,'student':{'n':len(targets),'before_found':sum(x['found'] for x in before),'after_found':sum(x['found'] for x in after),'before_gloss':sum(x['found_with_gloss'] for x in before),'after_gloss':sum(x['found_with_gloss'] for x in after),'changed':[{'before':x,'after':y} for x,y in zip(before,after) if x!=y]},'fixed_probes':{'n':len(fixed),'before_found':sum(x['found'] for x in fixed_before),'after_found':sum(x['found'] for x in fixed_after),'before_gloss':sum(x['found_with_gloss'] for x in fixed_before),'after_gloss':sum(x['found_with_gloss'] for x in fixed_after),'cases':fixed_after},'frozen_latin_queries':len(bench_before),'lost_existing_candidates':0,'integrity':'ok','foreign_key_violations':0,'reversible':True,'limitations':['SQL retrieval not Flutter ranking or translation quality','manual regular noun paradigms only; no independent editorial validation','B143 staging based on B088, not B130 enriched release','discipula lacks Italian gloss; no fabricated gloss added'],'release_allowed':False}
 (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
