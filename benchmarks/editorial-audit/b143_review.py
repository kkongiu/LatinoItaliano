"""Audit overblocking on B130 and verify reversible isolation; never change public assets."""
import argparse, collections, hashlib, json, sqlite3
from pathlib import Path
BASE='681b6646053c7d9c2bc17864736b15ccf9d9388f67f7ef839d7ef9f97084796d'
TAG='x-audit-quarantine'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
def freeze(db,stage):
    blocked={x[0] for x in stage.execute('select row_id from candidate')}
    assert len(blocked)==1016
    groups=collections.defaultdict(dict)
    for i,lemma,t,flags in db.execute("""select t.id,e.lemma,t.text,r.flags from sense_text t
      join sense s on s.id=t.sense_id join entry e on e.id=s.entry_id
      join source_document d on d.id=t.document_id join machine_translation_review r on r.sense_text_id=t.id
      where t.lang='it' and t.review_status='draft' and t.text_role='translation' and d.source_key='perseus-ls' order by t.id"""):
        if i in blocked or not t.strip():continue
        flag='flagged_outside_quarantine' if 'LENGTH_OUTLIER' in (flags or '').split(',') else 'without_length_flag'
        groups[flag].setdefault(digest(t),(i,lemma,t))
    data={}
    for flag,n in [('flagged_outside_quarantine',20),('without_length_flag',10)]:
        keys=sorted(groups[flag],key=lambda h:digest('B143-control-20261215:'+h))[:n]
        data[flag]=[dict(id=groups[flag][h][0],sha256=h) for h in keys]
    assert len({x['sha256'] for s in data.values() for x in s})==30
    return data
def verify(db,stage,trial,copy):
    ideal={i for i, in stage.execute('select row_id from candidate')}
    assert trial.execute('pragma quick_check').fetchall()==[('ok',)]
    assert not trial.execute('pragma foreign_key_check').fetchall()
    trial.execute('attach database ? as base',(db.resolve().as_uri()+'?mode=ro',))
    actual=dict(trial.execute('select t.id,t.lang from main.sense_text t join base.sense_text b on b.id=t.id where t.lang!=b.lang'))
    assert actual==dict.fromkeys(ideal,TAG)
    def equal(c, tables):
        for t in tables:
            for a,b in [('main','base'),('base','main')]:
                assert c.execute(f'select * from {a}."{t}" except select * from {b}."{t}" limit 1').fetchone() is None,t
    tables=[t for t, in trial.execute("select name from main.sqlite_schema where type='table' and name not like 'sqlite_%'")]
    equal(trial,[t for t in tables if t!='sense_text'])
    trial.execute('detach database base')
    copy.touch(exist_ok=False);c=sqlite3.connect(copy.resolve().as_uri()+'?mode=rw',uri=True)
    trial.backup(c);c.execute('pragma foreign_keys=on')
    with c:
        u=c.executemany("update sense_text set lang='it' where id=? and lang=?",[(i,TAG) for i in sorted(ideal)])
        assert u.rowcount==1016
    c.execute('attach database ? as base',(db.resolve().as_uri()+'?mode=ro',));equal(c,tables)
    assert c.execute('pragma quick_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall()
    return dict(rows_isolated_and_restored=len(ideal),restored_tables_equal=len(tables),integrity=True)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['freeze','inspect','verify'])
    for k in ('baseline','manifest','panel'):p.add_argument(k,type=Path)
    p.add_argument('--judgments',type=Path);p.add_argument('--trial',type=Path);p.add_argument('--restored',type=Path)
    a=p.parse_args();assert sha(a.baseline)==BASE
    b=ro(a.baseline);m=ro(a.manifest);assert m.execute('select * from metadata').fetchall()==[(BASE,'REVIEW_ONLY')]
    panel=freeze(b,m)
    if a.mode=='freeze':
        with a.panel.open('x') as f:json.dump(panel,f,indent=2)
        return
    assert panel==json.loads(a.panel.read_text())
    if a.mode=='inspect':
        for k,selected in panel.items():
            for it in selected:
                lemma,t=b.execute('select e.lemma,t.text from sense_text t join sense s on s.id=t.sense_id join entry e on e.id=s.entry_id where t.id=?',(it['id'],)).fetchone()
                assert digest(t)==it['sha256']
                print(json.dumps([k,it['id'],lemma,t],ensure_ascii=False))
        return
    verdict=json.loads(a.judgments.read_text());assert set(verdict)=={str(x['id']) for items in panel.values() for x in items}
    assert set(verdict.values())<={'plausible_not_validated','uncertain','clear_contamination'}
    report={k:dict(collections.Counter(verdict[str(x['id'])] for x in items)) for k,items in panel.items()}
    for items in panel.values():
        for x in items:assert b.execute('select lang from sense_text where id=?',(x['id'],)).fetchone()==('it',)
    trial=ro(a.trial)
    check=verify(a.baseline,m,trial,a.restored)
    for items in panel.values():
        for x in items:assert trial.execute('select lang from sense_text where id=?',(x['id'],)).fetchone()==('it',)
    # Candidate discovery only: a literal marker is not a license to delete its prefix.
    b.execute("attach database ? as st",(a.manifest.resolve().as_uri()+'?mode=ro',))
    suffix='City name (optional, probably does not need a translation)'
    impact=b.execute("""select count(*),sum(q.row_id is null),count(distinct t.text),count(distinct s.entry_id)
      from sense_text t join sense s on s.id=t.sense_id join source_document d on d.id=t.document_id
      join machine_translation_review r on r.sense_text_id=t.id left join st.candidate q on q.row_id=t.id
      where t.lang='it' and t.review_status='draft' and t.text_role='translation' and d.source_key='perseus-ls'
      and substr(t.text,-?)=?""",(len(suffix),suffix)).fetchone()
    check['literal_marker']=dict(zip(('rows','outside_prior_isolation','outputs','entries'),impact))
    # Exercise next isolation only for reviewed IDs, inside a rolled-back staging transaction.
    chosen=sorted(int(i) for i,label in verdict.items() if label=='clear_contamination')
    sdb=sqlite3.connect(a.restored.resolve().as_uri()+'?mode=rw',uri=True)
    sdb.execute('pragma foreign_keys=on');sdb.execute('begin')
    sent=sdb.executemany("update sense_text set lang=? where id=? and lang='it' and review_status='draft' and text_role='translation'",[(TAG,i) for i in chosen])
    assert sent.rowcount==len(chosen)
    applied=[i for i, in sdb.execute('select id from sense_text where lang=? order by id',(TAG,))]
    assert applied==chosen and not sdb.execute('pragma foreign_key_check').fetchall()
    sdb.rollback()
    assert not sdb.execute('select id from sense_text where lang=?',(TAG,)).fetchall()
    check['new_reviewed_rows_trial_only']=len(chosen)
    assert sha(a.baseline)==BASE
    print(json.dumps(dict(baseline=BASE,panel_sha256=sha(a.panel),judgments_sha256=sha(a.judgments),controls=report,**check,release_allowed=False),sort_keys=True,indent=2))
if __name__=='__main__':main()
