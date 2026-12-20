const fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync(process.argv[2],'utf8'), data=JSON.parse(fs.readFileSync(process.argv[3]));
const fixture=JSON.parse(fs.readFileSync(process.argv[4]));
const old="hits.some(g=>g.includes(word))?2:0";
const revised="hits.some(g=>g.includes(word))?(hits.some(g=>whole(g,word))?3:2):0";
const helper="const whole=(text,word)=>{const letter=c=>!!c&&/[\\p{L}\\p{N}]/u.test(c);for(let i=text.indexOf(word);i!==-1;i=text.indexOf(word,i+1))if(!letter(text[i-1])&&!letter(text[i+word.length]))return true;return false;};\n";
if(source.split(old).length!==2)throw Error('Reverse path changed');
class Node{constructor(t){this.t=t;this.children=[];this.value='';this.textContent='';}append(...ns){this.children.push(...ns)} replaceChildren(){this.children=[]}addEventListener(){}}
async function run(candidate,cap,dir,terms){
 const nodes=Object.fromEntries(['#q','#dir','#status','#results','#form','#new'].map(k=>[k,new Node(k)]));
 let script=candidate?helper+source.replace(old,revised):source;
 if(!cap){if(script.split('found.slice(0,60)').length!==2)throw Error('Cap changed');script=script.replace('found.slice(0,60)','found');}
 const ctx=vm.createContext({document:{querySelector:k=>nodes[k],querySelectorAll:()=>[],createElement:t=>new Node(t)},fetch:async file=>{if(file==='vocabolario-originale.json')return {ok:true,json:async()=>data};if(file==='forme-originali.json')return {ok:true,json:async()=>({})};throw Error(file);}});
 vm.runInContext(script,ctx);
 const results={};
 for(const term of terms){nodes['#q'].value=term;nodes['#dir'].value=dir;await vm.runInContext('show()',ctx);if(nodes['#status'].textContent.startsWith('Dati non'))throw Error(term);results[term]=nodes['#results'].children.map(c=>c.children[0].textContent);}
 return results;
}
(async()=>{const terms=[...Object.keys(fixture.holdout),...Object.keys(fixture.dev),'cane','can','zzzqxxx','feudo','osanna'];const a=await run(false,false,'it',terms),b=await run(true,false,'it',terms),c=await run(false,true,'it',terms),d=await run(true,true,'it',terms);
 for(const t of terms){if(JSON.stringify(a[t].slice(0,60))!==JSON.stringify(c[t])||JSON.stringify(b[t].slice(0,60))!==JSON.stringify(d[t])||JSON.stringify(a[t].slice().sort())!==JSON.stringify(b[t].slice().sort()))throw Error('Inventory or UI cap mismatch: '+t);}
 const forward=['quidditas','scutagium','hosanna','feodum'];if(JSON.stringify(await run(false,true,'la',forward))!==JSON.stringify(await run(true,true,'la',forward)))throw Error('Forward regression');
 process.stdout.write(JSON.stringify({base:a,variant:b}));})().catch(e=>{console.error(e);process.exit(1)});
