/* Exercise the unmodified beta search code and rendered cards in a DOM stub. */
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const [js,base,staged,forms]=process.argv.slice(2);
const read=p=>JSON.parse(fs.readFileSync(p,'utf8'));
const candidates=read(staged+'/sources-b164.json');
const beta=read(base);
const candidate=read(staged+'/vocabolario-originale.json');
const originalForms=read(forms);
function engine(data){
  class Element {
    constructor(){this.textContent='';this.value='la';this.children=[];}
    append(...x){this.children.push(...x);}
    replaceChildren(...x){this.children=x;}
    addEventListener(){}
  }
  const dom=Object.fromEntries(['q','dir','results','status','form','new'].map(k=>['#'+k,new Element()]));
  const sources={'vocabolario-originale.json':data,'forme-originali.json':originalForms};
  const ctx=vm.createContext({document:{querySelector:s=>dom[s],querySelectorAll:()=>[],createElement:()=>new Element()},
    fetch:async p=>{assert(Object.hasOwn(sources,p),p);return {ok:true,json:async()=>sources[p]}}});
  vm.runInContext(fs.readFileSync(js,'utf8'),ctx);
  return async (query,dir='la',onlyNew=false)=>{
    dom['#q'].value=query;dom['#dir'].value=dir;
    await vm.runInContext(`show(${onlyNew})`,ctx);
    assert(!dom['#status'].textContent.includes('Dati non caricati'));
    return dom['#results'].children.map(el=>({
      lemma:el.children[0].textContent,
      source:el.children.at(-1).children.at(-1)?.href??null
    }));
  };
}
(async()=>{
  const before=engine(beta), after=engine(candidate);
  for(const [id,row] of Object.entries(beta))assert.deepEqual(candidate[id],row);
  for(const row of Object.values(candidates)){
    assert.deepEqual((await after(row.lemma))[0],{lemma:row.lemma,source:row.source});
    assert.deepEqual((await after(row.it[0],'it'))[0],{lemma:row.lemma,source:row.source});
  }
  for(const [Q,dir] of [['amo','la'],['sum','la'],['scutagium','la'],['feudo','it'],['osanna','it'],['qzxnonterm','la']])
    assert.deepEqual(await after(Q,dir),await before(Q,dir),Q);
  assert.equal((await before('','la',true)).length,29);
  assert.equal((await after('','la',true)).length,35);
  console.log('Banco JS beta: 12 lookup nuovi in testa, 6 regressioni identiche, pannello 29→35, fonti visibili.');
})().catch(err=>{console.error(err);process.exitCode=1;});
