const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {spawn}=require('node:child_process');
const fs=require('node:fs');
const {once}=require('node:events');
const {setTimeout:delay}=require('node:timers/promises');
const site='http://127.0.0.1:8784/LatinoItaliano/';
const asset='site/LatinoItaliano/assets/assets/learning-demo.sqlite';
const target='discipulis';
const controls=['fabulam','narrat','magistra','malis','discipulus','discipula'];
async function ready(page){
 await page.goto(site);
 await page.locator('flt-semantics-placeholder').dispatchEvent('click',{},{timeout:20000});
 await page.getByRole('textbox',{name:'Cerca una parola latina'}).waitFor({timeout:45000});
}
async function inspect(page,yes){
 const out={};
 await delay(800);
 for(const word of [target,...controls]){
  const search=page.getByRole('textbox',{name:'Cerca una parola latina'});
  await search.fill(word);await search.press('Enter');
  await delay(700);
  const matched=page.getByRole('button',{name:word===target?/^(discipulus|discipula)(?: |$)/i:/^(?:fabula|narro|magistra|malus|malum|malis|discipulus|discipula)(?: |$)/i});
  if(word===target&&yes){
   await page.getByRole('button',{name:/^discipulus(?: |$)/i}).first().waitFor({timeout:20000});
   await page.getByRole('button',{name:/^discipula(?: |$)/i}).first().waitFor({timeout:20000});
  }else await delay(1100);
  out[word]={rows:await matched.allTextContents()};
  if(word===target&&yes){
   out[word].labels={};
   for(const lem of ['discipulus','discipula']){
    await page.getByRole('button',{name:new RegExp('^'+lem+'(?: |$)','i')}).first().click({force:true});
    await page.getByText('Dativo plurale (candidato, da paradigma)',{exact:false}).first().waitFor();
    await page.getByText('Ablativo plurale (candidato, da paradigma)',{exact:false}).first().waitFor();
    out[word].labels[lem]=['Dativo plurale','Ablativo plurale'];
   }
  }
 }
 return out;
}
async function run(b,file,yes){
 if(fs.existsSync(asset))fs.unlinkSync(asset);
 fs.linkSync(file,asset);
 const srv=spawn('python',['-m','http.server','8784','--bind','127.0.0.1','--directory','site'],{stdio:'ignore'});
 const c=await b.newContext({viewport:{width:1250,height:950}});
 let stopped=false;const stop=async()=>{if(!stopped){stopped=true;if(srv.exitCode===null){const p=once(srv,'exit');srv.kill();await p;}}};
 try{
  for(let i=0;i<50;i++){try{const q=await fetch(site);if(q.ok){await q.text();break;}}catch{}await delay(100);}
  const p=await c.newPage();await ready(p);const online=await inspect(p,yes);
  if(!yes)return {online};
  await p.waitForFunction(()=>navigator.serviceWorker.controller&&document.querySelector('#offline-status')?.dataset.ready==='true',{},{timeout:50000});
  await delay(1800);
  await p.close();await stop();await c.setOffline(true);
  const next=await c.newPage();await ready(next);try{return {online,offline:await inspect(next,yes)};}catch(e){console.error((await next.locator('body').ariaSnapshot()).split('\n').filter(l=>/discipul|errore|nessun/i.test(l)).slice(0,20).join('\n'));throw e;}
 } finally {await c.close();await stop();}
}
(async()=>{const b=await chromium.launch({executablePath:process.env.CHROMIUM,args:['--no-sandbox']});
 try{
  const a=await run(b,'../latb130verify/live.sqlite',false);
  const q=await run(b,'staging.sqlite',true);
  assert.deepEqual(q.online,q.offline);
  assert.ok(a.online[target].rows.every(s=>!s.includes('Forma riconosciuta')),JSON.stringify(a.online[target]));
  assert.equal(q.online[target].rows.filter(s=>s.includes('Forma riconosciuta')).length,2);
  for(const k of controls)assert.deepEqual(a.online[k],q.online[k],k);
  // Archive only counts and labels, never gloss text from the staged DB.
  const redact=o=>Object.fromEntries(Object.entries(o).map(([k,v])=>[k,{rows:v.rows.length,recognized:v.rows.filter(s=>s.includes("Forma riconosciuta")).length,labels:v.labels}]));
  console.log(JSON.stringify({version:b.version(),baseline:redact(a.online),staged:redact(q.online),offline_identical:true,controls_equal:controls.length},null,2));
 }finally{await b.close();}})().catch(e=>{console.error(e);process.exit(1);});
