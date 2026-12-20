const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict'),path=require('node:path');
const [baseFile,candidateFile,dist,protocolFile]=process.argv.slice(2);
const config=JSON.parse(fs.readFileSync(protocolFile));
const base=fs.readFileSync(baseFile,'utf8'),candidate=fs.readFileSync(candidateFile,'utf8');
const read=f=>JSON.parse(fs.readFileSync(path.join(dist,f)));
const vocab=read('vocabolario-originale.json'),forms=read('forme-originali.json'),mf=read('latinflexi/manifest.json'),morph=read('latinflexi/am.json');
class Node{constructor(t){this.t=t;this.children=[];this.value='';this.textContent='';}append(...ns){this.children.push(...ns)} replaceChildren(){this.children=[]}addEventListener(){}}
function bind(source,data=vocab){
 const nodes=Object.fromEntries(['#q','#dir','#status','#results','#form','#new'].map(k=>[k,new Node(k)]));
 const files={'vocabolario-originale.json':data,'forme-originali.json':forms,'latinflexi/manifest.json':mf,'latinflexi/am.json':morph};
 const c=vm.createContext({document:{querySelector:k=>nodes[k],querySelectorAll:()=>[],createElement:t=>new Node(t)},fetch:async f=>{if(!Object.hasOwn(files,f))throw Error(f);return {ok:true,json:async()=>files[f]};}});
 vm.runInContext(source,c);
 return async (query,dir='it',onlyNew=false)=>{
  nodes['#q'].value=query;nodes['#dir'].value=dir;await vm.runInContext('show('+onlyNew+')',c);
  assert(!nodes['#status'].textContent.startsWith('Dati non'));
  return JSON.parse(JSON.stringify(nodes['#results'].children));
 };
}
const headings=nodes=>nodes.map(x=>x.children[0].textContent);
(async()=>{
 const A=bind(base),B=bind(candidate),result={development:{},controls:{},forward:{},synthetic:[]};
 for(const [q,target] of Object.entries(config.positive_development)){
  const prior=await A(q),a=headings(prior),b=await B(q),h=headings(b);
  assert(h.indexOf(target)>=0&&h.indexOf(target)<5);assert(!a.includes(target)||h.indexOf(target)<a.indexOf(target),q);assert.equal(h.filter(x=>x===target).length,1);
  assert.deepEqual(b.filter((_,idx)=>h[idx]!==target),prior.filter((_,idx)=>a[idx]!==target).slice(0,59));
  assert(b[h.indexOf(target)].children.some(n=>n.textContent.startsWith('Rinvio: ')));
  result.development[q]={baseline:a.length,before_rank:a.includes(target)?a.indexOf(target)+1:null,candidate:h.length,rank:h.indexOf(target)+1};
 }
 for(const q of [...config.novel_query_controls,...config.prior_regressions,'']){
  const old=await A(q),next=await B(q);assert.deepEqual(old,next,q);if(config.must_be_nonempty.includes(q)) assert(old.length,q);result.controls[q]=next.length;
 }
 for(const q of config.forward){const old=await A(q,'la'),next=await B(q,'la');assert.deepEqual(old,next,q);result.forward[q]=next.length;}
 const m=await B('amabamus','morph'),newRows=await B('','it',true);
 assert.deepEqual(await A('amabamus','morph'),m);assert(m.length>0);
 assert.deepEqual(await A('','it',true),newRows);assert.equal(newRows.length,35);result.morph=m.length;result.novita=newRows.length;
 const testData={'2053':['nubes','sostantivo',['nube']],1:['testexact','x',['nuvola']],2:['testprefix','x',['nuvola torbida']],3:['testsubstring','x',['una nuvola']],'487':['ars','sostantivo',['arte, abilità','un mestiere']]};
 const C=bind(candidate,testData);
 const wanted=['testexact','testprefix','nubes','testsubstring'];
 assert.deepEqual(headings(await C('nuvola')),wanted);
 assert.deepEqual(headings(await C('mestiere')),['ars']);
 const E=bind(candidate,{2053:['nubes','sostantivo',['nuvola']]});
 const exactRow=(await E('nuvola'))[0];assert(exactRow.children.every(n=>!n.textContent.startsWith('Rinvio: ')));
 result.synthetic=wanted;console.log(JSON.stringify(result,null,2));
})().catch(err=>{console.error(err);process.exit(1)});
