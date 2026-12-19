"""Private offline preview of new editorial lemmas, never wholesale export."""
import json
from pathlib import Path
out=Path('LatinoItaliano_29_nuove_voci_B158.html')
rows=json.loads(Path('trial.json').read_text())
bible={r[0]:r[2] for r in json.loads(Path('vulgata.json').read_text())}
for r in rows:
 if r['lemma'] in ('hosanna','maranatha'):r['note']=bible[r['lemma']]
rows.sort(key=lambda r:r['lemma'])
data=json.dumps(rows,ensure_ascii=False).replace('<','\\u003c')
out.write_text('''<!doctype html>
<html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>LatinoItaliano · 29 nuove voci</title>
<style>
:root{color-scheme:light;--ink:#172e2a;--muted:#415a55;--line:#cbd9d1;--bg:#f4f6ef;--accent:#12584b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:1rem/1.6 system-ui,sans-serif}
main{width:min(100% - 2rem,48rem);margin:2.2rem auto 3rem}h1{font:700 clamp(2rem,7vw,3rem)/1.1 Georgia,serif;margin:.3rem 0 .7rem}p{margin:.25rem 0 .7rem}
.eyebrow{display:block;color:var(--accent);font-weight:750;letter-spacing:.09em;font-size:.81rem}.muted{color:var(--muted)}
.search{background:white;border:1px solid var(--line);border-radius:1rem;padding:1rem;margin:1.3rem 0}
label{display:block;font-weight:650}input,select{width:100%;margin:.3rem 0 .6rem;padding:.7rem;font:inherit;border:1px solid #718a81;border-radius:.45rem;background:white;color:var(--ink)}
.controls{display:grid;grid-template-columns:2fr 1fr;gap:1rem}.row{background:#fff;border:1px solid var(--line);border-radius:.7rem;padding:1rem 1.15rem;margin:.7rem 0;overflow-wrap:anywhere}
h2{font:700 1.45rem/1.15 Georgia,serif;margin:0 0 .35rem}.pos{font-size:.87rem;font-weight:620}.ref{font-size:.88rem}a{color:var(--accent);text-underline-offset:.2em}
@media(max-width:35rem){main{margin-top:1.2rem}.controls{grid-template-columns:1fr;gap:0}}
</style></head>
<body><main><header><span class="eyebrow">LATINOITALIANO · B158</span><h1>29 nuove voci</h1>
<p>Anteprima privata del nuovo lotto: sette voci bibliche e ventidue medievali. Non è il dizionario completo e non modifica la versione pubblica.</p></header>
<section class="search" aria-label="Ricerca"><div class="controls"><div><label for="q">Cerca in latino o in italiano</label><input id="q" type="search" autocomplete="off" placeholder="es. scutagium, feudo, osanna"></div>
<div><label for="reg">Registro</label><select id="reg"><option value="">Tutti</option><option>Biblico</option><option>Medievale</option></select></div></div>
<p class="muted" id="status" role="status"></p></section><div id="results"></div><footer><p class="muted">Glosse originali in revisione. Puoi aprire questo file anche senza rete; i collegamenti alle fonti richiedono internet.</p></footer></main>
<script type="application/json" id="data">'''+data+'''</script>
<script>
const data=JSON.parse(document.querySelector('#data').textContent);
const q=document.querySelector('#q'),reg=document.querySelector('#reg'),results=document.querySelector('#results'),status=document.querySelector('#status');
const key=s=>s.toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').replace(/æ/g,'ae').replace(/œ/g,'oe').trim();
const lat=s=>key(s).replace(/j/g,'i').replace(/v/g,'u');
function el(tag,txt,cls){const n=document.createElement(tag);n.textContent=txt;if(cls)n.className=cls;return n}
function show(){
 const a=key(q.value),l=lat(q.value);
 const found=data.filter(x=>(!reg.value||reg.value===x.register)&&(!a||lat(x.lemma).includes(l)||lat(x.attested).includes(l)||key(x.gloss).includes(a)||key(x.note||'').includes(a)));
 results.replaceChildren();
 for(const x of found){
  const card=el('article','','row');
  card.append(el('h2',x.lemma),el('p',x.pos+' · '+x.register,'pos muted'),el('p',x.gloss));
  if(x.note)card.append(el('p',x.note,'muted'));
  const r=el('p','Forma attestata: '+x.attested+' · ','ref muted');
  const link=el('a',x.source);link.href=x.url;link.rel='noopener noreferrer';
  r.append(link);card.append(r);results.append(card);
 }
 status.textContent=found.length===1?'1 voce':found.length+' voci';
}
q.addEventListener('input',show);reg.addEventListener('change',show);show();
</script></body></html>''',encoding='utf-8')
