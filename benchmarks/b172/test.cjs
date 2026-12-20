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
 const C=bind(candidate,{1:['zexact','x',['terrore']],
 2:['zfirst','x',['terrore, spavento']],3:['zsecond','x',['paura, terrore']],
 4:['aphrase','x',['terrore improvviso']],5:['acontext','x',['un rumore, terrore improvviso']],
 6:['aparens','x',['paura (terrore, spavento)']],7:['asemicolon','x',['paura, terrore; figurato']],
 8:['along','x',['paura, timore, panico, spavento, terrore']],9:['acontiguous','x',['antiterrore']],
 10:['anested','x',['timore (paura, terrore), spavento']]});
 assert.deepEqual(headings(await C('terrore')).slice(0,4),['zexact','zfirst','zsecond','aphrase']);
 assert.deepEqual(headings(await C('terrori')),[]);
 const D=bind(candidate,{1:['aequitas','x',['giustizia, equità']],2:['test','x',['equità morale']]});
 assert.deepEqual(headings(await D('equità')),['aequitas','test']);
 assert.deepEqual(headings(await D('equita')),['aequitas','test']);
 console.log('4 fixture assertions passed');
})().catch(err=>{console.error(err);process.exit(1)});
