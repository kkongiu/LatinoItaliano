'use strict';
const {chromium,webkit}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const {spawn}=require('node:child_process');
const {once}=require('node:events');
const {setTimeout:delay}=require('node:timers/promises');
const site='http://127.0.0.1:8799/LatinoItaliano/';
const asset=new URL('assets/assets/learning-demo.sqlite',site).href;
const phase=async (page,restarted=false)=>{
 const messages=[];
 page.on('console',m=>{if(m.text().startsWith('PWA_'))messages.push(m.text().split(':')[0]);});
 const ok=page.waitForEvent('console',{predicate:m=>m.text()==='PWA_SMOKE_OK',timeout:85000});
 try{
  await Promise.all([ok,page.goto(site+'?smoke=1'+(restarted?'&expectSaved=1':''),{waitUntil:'domcontentloaded',timeout:45000})]);
 }catch(e){console.error(restarted,messages);throw e;}
 for(const name of ['PWA_SMOKE_LOOKUP','PWA_SMOKE_PREFS','PWA_SMOKE_STATS_OK'])assert.ok(messages.includes(name),name);
 return messages.filter(x=>x.startsWith('PWA_SMOKE_'));
};
(async()=>{
 const engine=process.argv[2];assert.ok(['chromium','webkit'].includes(engine));
 const bt=engine==='chromium'?chromium:webkit;
 const config={headless:true,viewport:{width:1250,height:950},...(engine==='chromium'&&process.env.CHROMIUM?{executablePath:process.env.CHROMIUM,args:['--no-sandbox']}:{})};
 const profile=fs.mkdtempSync(path.join(os.tmpdir(),'lat-b152-'));
 const srv=spawn('python3',['-m','http.server','8799','--bind','127.0.0.1','--directory','site'],{stdio:'ignore'});
 let ctx,empty;const stop=async()=>{if(srv.exitCode===null&&srv.signalCode===null){const p=once(srv,'exit');srv.kill();await p;}};
 const open=()=>bt.launchPersistentContext(profile,config);
 try{
  let live=false;for(let i=0;i<60;i++){try{const r=await fetch(site);if(r.ok){await r.text();live=true;break;}}catch{}await delay(100);}assert.ok(live);
  ctx=await open();
  const first=ctx.pages()[0]||await ctx.newPage();
  const online=await phase(first);
  await first.waitForFunction(()=>navigator.serviceWorker.controller&&document.querySelector('#offline-status')?.dataset.ready==='true',{},{timeout:60000});
  console.log(JSON.stringify({version:ctx.browser()?.version(),onlineSmoke:online,cache:await first.evaluate(async u=>({
    sw:!!navigator.serviceWorker.controller,fromGlobal:!!await caches.match(u),caches:await Promise.all((await caches.keys()).map(async n=>{
      const c=await caches.open(n);const keys=await c.keys();return {name:n,count:keys.length,hasDb:keys.some(k=>k.url===u),hasIndex:keys.some(k=>k.url.endsWith('/index.html')),byName:!!await c.match(u)};
    }))
  }),asset)}));
  const version=ctx.browser()?.version()??'not reported';
  await ctx.close();ctx=null;
  await stop();
  await assert.rejects(fetch(site,{signal:AbortSignal.timeout(2500)}));
  empty=await bt.launch(config);
  const control=await empty.newPage();
  await assert.rejects(control.goto(site,{timeout:10000}));
  await empty.close();empty=null;
  ctx=await open();
  const second=ctx.pages()[0]||await ctx.newPage();
  const offline=await phase(second,true);
  assert.deepEqual(online,offline);
  console.log(JSON.stringify({engine,version,serverStopped:true,negativeFreshProfile:true,matchedSmokeStages:online,preferenceRestored:true}));
 }finally{if(ctx)await ctx.close();if(empty)await empty.close();await stop();fs.rmSync(profile,{recursive:true,force:true});}
})().catch(e=>{console.error(e);process.exit(1);});
