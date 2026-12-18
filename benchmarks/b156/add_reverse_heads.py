"""Add two Italian head glosses to a private B155 test copy only."""
import argparse, json, sqlite3
from pathlib import Path

HEADS = {"hosanna": "osanna", "maranatha": "maranathà"}

def patch(db, fixture, output):
    rows = json.loads(fixture.read_text())
    with sqlite3.connect(db) as c:
        c.execute('PRAGMA foreign_keys=ON')
        for row in rows:
            if row[0] not in HEADS:
                continue
            lemma, _, old = row[:3]
            entry, status, sense = c.execute(
                """SELECT e.id,e.review_status,s.id FROM local_only_vulgata_pilot p
                   JOIN entry e ON e.id=p.entry_id JOIN sense s ON s.entry_id=e.id
                   JOIN sense_text t ON t.sense_id=s.id AND t.lang='it'
                   WHERE e.lemma=? AND s.sort_order=1 AND t.text=?""", (lemma, old)).fetchone()
            assert status=='draft'
            c.execute('UPDATE sense SET sort_order=2 WHERE id=?',(sense,))
            new=c.execute("INSERT INTO sense(entry_id,sort_order,usage_label,review_status) VALUES(?,1,'latino biblico','draft')",(entry,)).lastrowid
            c.execute("INSERT INTO sense_text(sense_id,lang,text,text_role,review_status) VALUES(?,'it',?,'editorial','draft')",(new,HEADS[lemma]))
            row[2]=HEADS[lemma]
        assert c.execute('PRAGMA quick_check').fetchall()==[('ok',)]
        assert not c.execute('PRAGMA foreign_key_check').fetchall()
    output.write_text(json.dumps(rows,ensure_ascii=False)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for a in ('db','fixture','output'):p.add_argument(a,type=Path)
    a=p.parse_args()
    patch(a.db,a.fixture,a.output)
