"""Generate a local, self-contained B130 editorial coverage view, not app code."""
import argparse, hashlib, html, json, sqlite3
from pathlib import Path

BASE='681b6646053c7d9c2bc17864736b15ccf9d9388f67f7ef839d7ef9f97084796d'
TRIAL='e6649aef4cf493378ff66c6c31ee90d8dd7327f6ae6e65ad7556399437108ffc'

def connect(path, expected):
    with path.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=expected:
            raise ValueError(f'Unexpected database checksum: {path.name}')
    return sqlite3.connect(path.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)

def build(db):
    present="""SELECT DISTINCT s.id,s.entry_id FROM {schema}.sense_text t
      JOIN {schema}.sense s ON s.id=t.sense_id
      WHERE t.lang='it' AND length(trim(t.text))>0 AND t.review_status<>'rejected'"""
    have=dict(db.execute(present.format(schema='main')))
    had=dict(db.execute(present.format(schema='baseline')))
    covered=set(have.values())
    rows=[]
    for sid in sorted(had.keys()-have.keys()):
        row=db.execute("""SELECT e.id,e.lemma,e.pos,s.id,e.search_key,s.sort_order,
          EXISTS(SELECT 1 FROM sense_text t WHERE t.sense_id=s.id AND t.text_role='source'
             AND t.lang NOT IN ('it','x-audit-quarantine') AND t.review_status<>'rejected'),
          EXISTS(SELECT 1 FROM sense_source ss WHERE ss.sense_id=s.id) OR
          EXISTS(SELECT 1 FROM sense_text st WHERE st.sense_id=s.id AND st.document_id IS NOT NULL AND st.locator IS NOT NULL)
          FROM sense s JOIN entry e ON e.id=s.entry_id WHERE s.id=?""",(sid,)).fetchone()
        if row is None or row[0]!=had[sid]: raise ValueError(f'Sense identity changed: {sid}')
        rows.append(((row[4],row[0],row[5],sid),(*row[:4],row[0] in covered,row[6],row[7])))
    return [r for _,r in sorted(rows)]

def render(rows):
    e=html.escape
    rendered=[]
    for entry,lemma,pos,sense,other,source,trace in rows:
        rendered.append(f'<tr><th scope="row">{e(lemma)}</th><td>{e(pos)}</td><td>{entry}</td><td>{sense}</td>'
          f'<td>{"Altre accezioni con glossa" if other else "Nessuna glossa italiana nella voce"}</td>'
          f'<td>{"Sì" if source else "No"}</td><td>{"Sì" if trace else "No"}</td></tr>')
    return """<!doctype html><html lang="it"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Copertura italiana B130 · verifica editoriale</title>
<style>body{font:1rem/1.6 system-ui,sans-serif;margin:1.5rem;color:#16232c;background:white}
.wrap{overflow:auto}td,th{padding:.35rem .65rem;text-align:left;border-bottom:1px solid #87939b}
:focus-visible{outline:3px solid #0654a3;outline-offset:3px}</style></head>
<body><main><h1>Accezioni senza glossa italiana</h1>
<p>Verifica editoriale B130. L’assenza di una glossa non invalida il lemma, la forma o le altre accezioni.
La presenza del testo fonte non equivale a una traduzione italiana.</p>
<div class="wrap" role="region" aria-label="Elenco editoriale" tabindex="0"><table>
<caption>Accezioni che perdono l’ultima glossa italiana dopo l’isolamento delle bozze</caption>
<thead><tr><th scope="col">Lemma</th><th scope="col">Categoria</th><th scope="col">Voce</th><th scope="col">Accezione</th>
<th scope="col">Copertura della voce</th><th scope="col">Testo fonte presente</th><th scope="col">Riferimento alla fonte</th></tr></thead><tbody>
"""+'\n'.join(rendered)+"""</tbody></table></div></main></body></html>"""

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('baseline','trial','output'):p.add_argument(name,type=Path)
    a=p.parse_args()
    with connect(a.baseline,BASE),connect(a.trial,TRIAL) as t:
        t.execute('attach database ? as baseline',(a.baseline.resolve().as_uri()+'?mode=ro&immutable=1',))
        rows=build(t)
    dead=sorted({(r[0],r[1],r[2]) for r in rows if not r[4]})
    with a.output.open('x') as f:f.write(render(rows))
    print(json.dumps(dict(affected_senses=len(rows),affected_entries=len({r[0] for r in rows}),
      source_present=sum(r[5] for r in rows), source_reference=sum(r[6] for r in rows),entries_without_italian=dead,
      never_exports_gloss_text=True),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
