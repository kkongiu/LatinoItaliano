const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const {spawn}=require('node:child_process');
const fs=require('node:fs');
const {once}=require('node:events');
const {setTimeout:delay}=require('node:timers/promises');
const site='http://127.0.0.1:8768/LatinoItaliano/';
const asset='site/LatinoItaliano/assets/assets/learning-demo.sqlite';
const target=[['manet',/^maneo verbo/,2],['laborat',/^laboro verbo/,1]];
async function ready(page){
 await page.goto(site);
 await page.locator('flt-semantics-placeholder').dispatchEvent('click',{},{timeout:20000});
 await page.getByRole('textbox',{name:'Cerca una parola latina'}).waitFor({timeout:45000});
}
async function inspect(page){
 const out={};
 for(const [word,name,n] of target){
  const search=page.getByRole('textbox',{name:'Cerca una parola latina'});
  await search.fill(word);await search.press('Enter');
  const matches=page.getByRole('button',{name});
  await matches.first().waitFor({timeout:20000});
  const resultRows=await matches.allTextContents();
  assert.ok(resultRows.length>=n);
  const picks=[];
  for(let i=0;i<n;i++){
   await matches.nth(i).click({force:true});
   await delay(600);
   const desc=await page.locator('body').ariaSnapshot();
   const codes=desc.match(/\b[0-9][A-E][0-9]{3}(?:\.[a-z])?\b/gi)||[];
   picks.push({technicalCodes:codes.length,analysis:desc.includes('Forma riconosciuta'),missingGloss:desc.includes('Nessuna definizione italiana disponibile')});
  }
  out[word]={resultRows,picks};
 }
 return out;
}
async function run(b,file,offline){
 if(fs.existsSync(asset))fs.unlinkSync(asset);
 fs.linkSync(file,asset);
 const srv=spawn('python',['-m','http.server','8768','--bind','127.0.0.1','--directory','site'],{stdio:'ignore'});
 const c=await b.newContext({viewport:{width:1250,height:950}});
 let stopped=false;const stop=async()=>{if(!stopped){stopped=true;if(srv.exitCode===null){const p=once(srv,'exit');srv.kill();await p;}}};
 try{
  for(let i=0;i<50;i++){try{const q=await fetch(site);if(q.ok){await q.text();break;}}catch{}await delay(100);}
  const p=await c.newPage();await ready(p);const online=await inspect(p);
  if(!offline)return {online};
  await p.waitForFunction(()=>navigator.serviceWorker.controller&&document.querySelector('#offline-status')?.dataset.ready==='true',{},{timeout:45000});
  await p.close();await stop();await c.setOffline(true);
  const next=await c.newPage();await ready(next);return {online,offline:await inspect(next)};
 } finally {await c.close();await stop();}
}
(async()=>{const b=await chromium.launch({executablePath:process.env.CHROMIUM,args:['--no-sandbox']});
 try{
  const a=await run(b,'../latb130verify/live.sqlite',false);
  const q=await run(b,'quarantined.sqlite',true);
  assert.deepEqual(q.online,q.offline);
  let flags=0;for(const [w] of target){
    assert.deepEqual(a.online[w].resultRows,q.online[w].resultRows);
    flags+=a.online[w].picks.reduce((v,p)=>v+Number(p.technicalCodes>=3),0);
    for(const p of q.online[w].picks){assert.equal(p.technicalCodes,0);assert.ok(p.analysis);assert.equal(p.missingGloss,false);}
  }
  assert.ok(flags>=1);
  console.log(JSON.stringify({version:b.version(),targetOptionsWithVisibleContamination:flags,baseline:a,quarantine:q},null,2));
 }finally{await b.close();}})().catch(e=>{console.error(e);process.exit(1);});
