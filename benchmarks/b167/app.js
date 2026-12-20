'use strict';
const q=document.querySelector('#q'), status=document.querySelector('#status'), results=document.querySelector('#results');
let generation=0, controller;
function key(s){return s.trim().toLowerCase().replace(/ß/g,'ss').replace(/ς/g,'σ').normalize('NFD').replace(/\p{M}/gu,'');}
function bucket(s){let h=0; for(const c of s)h=(31*h+c.codePointAt(0))%512;return h.toString(16).padStart(3,'0');}
function el(tag,txt){const e=document.createElement(tag);if(txt!==undefined)e.textContent=txt;return e;}
function start(msg){controller?.abort();controller=new AbortController();status.textContent=msg;results.replaceChildren();return [++generation,controller.signal];}
async function load(url,signal){const r=await fetch(url,{signal});if(!r.ok)throw Error(r.status);return r.json();}
function failure(n){if(n===generation)status.textContent='Impossibile caricare i dati. Riprova.';}
async function open([id,lemma,shard]){
  const [n,signal]=start('Caricamento della voce…');
  try {
    const data=await load('dati/voci/'+shard+'.json',signal);
    if(n!==generation)return;
    const row=data[id];if(!row)throw Error('missing');
    const card=el('article'),title=el('h2',row[0]);title.lang='la';title.tabIndex=-1;
    const source=el('p','ID Perseus: '+id+' · '),link=el('a','Cerca il lemma su Perseus');
    link.href='https://www.perseus.tufts.edu/hopper/text?doc=Perseus:text:1999.04.0059:entry='+encodeURIComponent(lemma);
    const back=el('button','Torna ai risultati');back.type='button';back.addEventListener('click',()=>search(lemma===q.value?lemma:q.value,true));
    source.append(link);card.append(title,source);
    for(const segment of row[1]){
      if(typeof segment==='string'){const p=el('p',segment);p.lang='en';card.append(p);}
      else {
        const path=segment.map(([source,label])=>label||source||'?').join(' › ');
        const h=el('h'+Math.min(6,2+segment.length),'Senso '+path);
        if(segment.at(-1)[0])h.append(el('small',' · '+segment.at(-1)[0]));
        card.append(h);
      }
    }
    results.append(back,card);status.textContent='Voce aperta';title.focus();
  } catch(e){failure(n);}
}
async function search(term,focus=false){
  const k=key(term),[n,signal]=start('Ricerca…');
  if(!k){status.textContent='Inserisci un lemma latino.';return;}
  try{
    const index=await load('dati/indice/'+bucket(k)+'.json',signal);
    if(n!==generation)return;
    const items=Object.hasOwn(index,k)?index[k]:[];
    status.textContent=items.length===1?'1 voce trovata':items.length?items.length+' voci trovate':'Nessun lemma esatto.';
    const list=el('ul');
    for(const item of items){
      const li=el('li'),b=el('button',item[1]+' · '+item[0]);b.type='button';
      b.addEventListener('click',()=>open(item));li.append(b);list.append(li);
    }
    if(items.length)results.append(list);
    if(focus)(list.querySelector('button')||q).focus();
  }catch(e){failure(n);}
}
document.querySelector('#search').addEventListener('submit',e=>{e.preventDefault();search(q.value);});
