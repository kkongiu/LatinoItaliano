/* Explicit, local-only B161 pilot. No change to legacy search or analytics. */
function perseusBucket(key){
 let h=2166136261;
 for(const b of new TextEncoder().encode(key))h=Math.imul(h^b,16777619)>>>0;
 return (h&127).toString(16).padStart(2,'0');
}
const perseusShards=new Map();
async function perseusShard(file){
 if(perseusShards.has(file)){
  const existing=perseusShards.get(file);perseusShards.delete(file);perseusShards.set(file,existing);return existing;
 }
 const next=fetch('perseus/'+file).then(r=>{if(!r.ok)throw Error(r.status);return r.json()});
 perseusShards.set(file,next);
 if(perseusShards.size>8)perseusShards.delete(perseusShards.keys().next().value);
 try{return await next}catch(e){if(perseusShards.get(file)===next)perseusShards.delete(file);throw e}
}
async function showPerseus(dir,word,key,current){
 const lookup=dir==='pla'?key:word;
 if(!lookup){status.textContent='Inserisci un lemma o una glossa esatta.';return}
 const file=(dir==='pla'?'la-':'it-')+perseusBucket(lookup)+'.json';
 const m=await json('perseus/manifest.json');
 const rows=own(m.files,file)?own(await perseusShard(file),lookup)||[]:[];
 if(!current())return;
 for(const [lemma, glosses, id, path, url] of rows.slice(0,40)){
  const c=el('article','','card');
  c.append(el('h3',lemma),el('p','Perseus · Lewis & Short · Traduzione automatica in bozza','meta'));
  if(!glosses.length)c.append(el('p','Nessuna glossa italiana è disponibile per questa voce.'));
  else {
   const l=el('ul','');for(const g of glosses.slice(0,12))l.append(el('li',g));
   c.append(l);
   if(glosses.length>12){
    const details=el('details','');details.append(el('summary','Altre glosse ('+(glosses.length-12)+')'));
    const other=el('ul','');for(const g of glosses.slice(12))other.append(el('li',g));
    details.append(other);c.append(details);
   }
  }
  const link=el('a','Consulta Perseus');link.href=url;
  c.append(link,el('p','Riferimento TEI: '+id+' · '+path,'meta'));
  res.append(c);
 }
 status.textContent=rows.length?((rows.length===1?'1 voce Perseus':rows.length+' voci Perseus')+(rows.length>40?' (mostrate le prime 40)':'')):'Nessuna corrispondenza esatta in Perseus.';
}
