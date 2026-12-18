'use strict';
const {chromium,webkit}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const {spawn}=require('node:child_process');
const {once}=require('node:events');
const {setTimeout:delay}=require('node:timers/promises');

async function phase(page,site,integration,restarted=false){
  const messages=[];
  page.on('console',m=>{if(m.text().startsWith('PWA_'))messages.push(m.text().split(':')[0]);});
  const done=page.waitForEvent('console',{predicate:m=>m.text()==='PWA_SMOKE_OK',timeout:120000});
  try{
    await Promise.all([done,page.goto(site+'?smoke=1'+(restarted?'&expectSaved=1':''),{waitUntil:'domcontentloaded',timeout:45000})]);
  }catch(e){console.error({restarted,messages});throw e;}
  const markers=['PWA_SMOKE_OPEN','PWA_SMOKE_LOOKUP','PWA_SMOKE_PREFS','PWA_SMOKE_STATS_OK'];
  if(integration)markers.push('PWA_B146_INTEGRATION_OK');
  for(const name of markers)assert.ok(messages.includes(name),name);
  assert.ok(!messages.includes('PWA_OPEN_ERROR'));
  return messages.filter(x=>x.startsWith('PWA_SMOKE_')||x==='PWA_B146_INTEGRATION_OK');
}

(async()=>{
  const [engine,rootArg,flag,...extra]=process.argv.slice(2);
  assert.ok(['chromium','webkit'].includes(engine)&&rootArg&&[undefined,'--staging'].includes(flag)&&!extra.length);
  const integration=flag==='--staging';
  const root=path.resolve(rootArg),assetPath='assets/assets/learning-demo.sqlite';
  const bytes=fs.statSync(path.join(root,'LatinoItaliano',assetPath)).size;
  const bt=engine==='chromium'?chromium:webkit;
  const config={headless:true,viewport:{width:1250,height:950},...(engine==='chromium'&&process.env.CHROMIUM?{executablePath:process.env.CHROMIUM,args:['--no-sandbox']}:{})};
  const profile=fs.mkdtempSync(path.join(os.tmpdir(),'latin-b153-'));
  const srv=spawn('python3',['-u','-m','http.server','0','--bind','127.0.0.1','--directory',root],{stdio:['ignore','pipe','inherit']});
  let output='',ctx,empty;
  srv.stdout.on('data',d=>output+=d.toString());
  const stop=async()=>{if(srv.exitCode===null&&srv.signalCode===null){const p=once(srv,'exit');srv.kill();await p;}};
  try{
    let port;
    for(let i=0;i<100&&!port&&srv.exitCode===null;i++){port=output.match(/port (\d+)/)?.[1];if(!port)await delay(60);}
    assert.ok(port&&Number(port)>0,'dedicated origin did not start');
    const site='http://127.0.0.1:'+port+'/LatinoItaliano/';
    const asset=new URL(assetPath,site).href;
    const init=await fetch(site,{signal:AbortSignal.timeout(6000)});
    assert.ok(init.ok);await init.text();
    ctx=await bt.launchPersistentContext(profile,config);
    const first=ctx.pages()[0]||await ctx.newPage();
    const online=await phase(first,site,integration);
    await first.waitForFunction(()=>navigator.serviceWorker.controller&&document.querySelector('#offline-status')?.dataset.ready==='true',{},{timeout:120000});
    const cachedBytes=await first.evaluate(async u=>Number((await caches.match(u))?.headers.get('content-length')),asset);
    assert.equal(cachedBytes,bytes,'cached database bytes do not match test asset');
    const version=ctx.browser()?.version()??'not reported';
    await ctx.close();ctx=null;
    await stop();
    await assert.rejects(fetch(site,{signal:AbortSignal.timeout(2500)}));
    empty=await bt.launch(config);
    const control=await empty.newPage();
    await assert.rejects(control.goto(site,{timeout:10000}));
    await empty.close();empty=null;
    ctx=await bt.launchPersistentContext(profile,config);
    const second=ctx.pages()[0]||await ctx.newPage();
    const offline=await phase(second,site,integration,true);
    assert.deepEqual(online,offline);
    assert.ok(await second.evaluate(()=>!!navigator.serviceWorker.controller),'no active worker after reopen');
    console.log(JSON.stringify({engine,version,serverStopped:true,negativeFreshProfile:true,databaseBytes:bytes,matchedSmokeStages:online,preferenceRestored:true,stagingIntegration:integration}));
  }finally{if(ctx)await ctx.close();if(empty)await empty.close();await stop();fs.rmSync(profile,{recursive:true,force:true});}
})().catch(e=>{console.error(e);process.exit(1);});
