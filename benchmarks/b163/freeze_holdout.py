#!/usr/bin/env python3
"""Freeze B163 sample, excluding every TEI entry previously seen in B162."""
import argparse
import json
from pathlib import Path
import sqlite3
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'b162'))
from sample_glosses import choose, digest

PREVIOUS = Path(__file__).resolve().parents[2] / 'reports/b162-gloss-audit.json'
SEED = 'B163-confirmation-v1'
SIZE = 12

def freeze(db, xml, previous=PREVIOUS):
    b162 = json.loads(previous.read_text(encoding='utf-8'))
    ids = {int(i) for cohort in b162['review'].values() for i in cohort['by_row_id']}
    if len(ids) != 36:
        raise ValueError('B162 population of reviewed rows changed')
    placeholders = ','.join('?' for _ in ids)
    with sqlite3.connect(db.resolve().as_uri()+'?mode=ro', uri=True) as conn:
        old = conn.execute(f'select id,locator from sense_text where id in ({placeholders})', tuple(sorted(ids))).fetchall()
    if {i for i, _ in old} != ids:
        raise ValueError('Some B162 IDs did not resolve')
    excluded = {loc.split('/')[1] for _, loc in old}
    sample = choose(db, xml, SIZE, seed=SEED, excluded_entries=excluded)
    selected = {r['id'] for rows in sample['rows'].values() for r in rows}
    if selected & ids or len(selected) != SIZE * 3:
        raise ValueError('Sample overlap or duplicate')
    sample['exclusion'] = {'previous_report_sha256': digest(previous), 'entry_count': len(excluded)}
    return sample

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('db', type=Path)
    p.add_argument('xml', type=Path)
    p.add_argument('worksheet', type=Path)
    a = p.parse_args()
    sample = freeze(a.db, a.xml)
    with a.worksheet.open('x', encoding='utf-8') as f:
        json.dump(sample, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(json.dumps({'seed': SEED, 'excluded_entries': sample['exclusion']['entry_count'],
                      'sha256': digest(a.worksheet)}))
