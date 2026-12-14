"""Reproduce the exact B130 output-group review and a reversible trial copy."""
import argparse, collections, hashlib, json, sqlite3
from pathlib import Path
from guard_preflight import BASE, build_index, effects, file_hash, hash_text, open_ro

CLASSES={'repetition','ui_fragment','unrelated_domain'}
def select(manifest, records):
    seen=collections.defaultdict(list)
    previous=set()
    for i,reason,want,source,text in records:
        if hash_text(text)!=want: raise ValueError(f'output hash mismatch: {i}')
        if reason=='INCIDENT_CONFIRMED': previous.add(i)
        elif reason=='NEEDS_EDITORIAL_REVIEW': seen[want].append((i,source))
        else: raise ValueError(f'unknown reason: {reason}')
    labels={x['sha256']:x for x in manifest}
    if set(labels)!=set(seen) or len(labels)!=len(manifest): raise ValueError('reviewed hash scope mismatch')
    for h,items in seen.items():
        n=len(items)
        if labels[h]['category'] not in CLASSES or labels[h]['rows']!=n or len({s for _,s in items})!=1:
            raise ValueError(f'group scope mismatch: {h}')
    return previous, {i for group in seen.values() for i,_ in group}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('baseline','staging','judgments','sandbox'):p.add_argument(n,type=Path)
    a=p.parse_args()
    assert file_hash(a.baseline)==BASE
    b=open_ro(a.baseline)
    b.execute('attach database ? as stage',(a.staging.resolve().as_uri()+'?mode=ro',))
    assert b.execute('select * from stage.metadata').fetchall()==[(BASE,'REVIEW_ONLY')]
    manifest=json.loads(a.judgments.read_text())
    rows=b.execute("""select q.row_id,q.reason,q.output_hash,q.source_hash,t.text
      from stage.candidate q join sense_text t on t.id=q.row_id
      join machine_translation_review r on r.sense_text_id=t.id and r.source_hash=q.source_hash
      join source_document d on d.id=t.document_id
      where t.lang='it' and t.review_status='draft' and t.text_role='translation' and d.source_key='perseus-ls'""").fetchall()
    assert len(rows)==len({r[0] for r in rows})==1016
    prior,new=select(manifest,rows)
    assert (len(prior),len(new),len(manifest))==(428,588,29) and not prior&new
    all_ids=prior|new
    index=build_index(b.execute("select t.id,t.sense_id,s.entry_id from sense_text t join sense s on s.id=t.sense_id where t.lang='it' and length(trim(t.text))>0"))
    owners,_,ec=index
    loss=collections.Counter(owners[i][1] for i in all_ids)
    empty_entries=sorted(i for i,n in loss.items() if n==ec[i])
    assert len(empty_entries)==1
    entry_id=empty_entries[0]
    entry=b.execute('select id,lemma,pos from entry where id=?',(entry_id,)).fetchone()
    a.sandbox.touch(exist_ok=False)
    c=sqlite3.connect(a.sandbox.resolve().as_uri()+'?mode=rw',uri=True)
    b.backup(c);c.execute('pragma foreign_keys=on')
    with c:
        cur=c.executemany("update sense_text set lang='x-audit-quarantine' where id=? and lang='it' and review_status='draft' and text_role='translation'",((i,) for i in sorted(all_ids)))
        assert cur.rowcount==len(all_ids)
    c.execute('attach database ? as base',(a.baseline.resolve().as_uri()+'?mode=ro',))
    cols='id,sense_id,text,text_role,review_status,document_id,locator'
    for left,right in [('main','base'),('base','main')]:
        assert c.execute(f'select {cols} from {left}.sense_text except select {cols} from {right}.sense_text limit 1').fetchone() is None
    diff=dict(c.execute("select m.id,m.lang from main.sense_text m join base.sense_text b on b.id=m.id where m.lang!=b.lang"))
    assert diff==dict.fromkeys(all_ids,'x-audit-quarantine')
    assert c.execute('pragma quick_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall()
    c.close()
    assert file_hash(a.baseline)==BASE
    totals=collections.Counter()
    for x in manifest: totals[x['category']]+=x['rows']
    print(json.dumps(dict(baseline_sha256=BASE,trial_sha256=file_hash(a.sandbox),new_groups=len(manifest),
        new_rows=len(new),category_rows=dict(sorted(totals.items())),prior=effects(index,prior),
        combined=effects(index,all_ids),entry_losing_last_italian=dict(zip(('id','lemma','pos'),entry)),
        unchanged_non_language_payload=True,product_changed=False),indent=2))
if __name__=='__main__':main()
