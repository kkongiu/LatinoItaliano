'use strict';
const {chromium,webkit}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const {spawn}=require('node:child_process');
const {once}=require('node:events');
const {setTimeout:wait}=require('node:timers/promises');
const site='http://127.0.0.1:8797/LatinoItaliano/', asset=new URL('assets/assets/learning-demo.sqlite',site).href;
const fixture=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const reverse=Object.fromEntries(fixture.map(r=>[r[0],r[2]]));
Object.assign(reverse,{seraphim:'serafini',cherubim:'cherubini',mammona:'ricchezza materiale',samaritanus:'samaritano',nazarenus:'nazareno'});
const enable=async p=>{
 const t=p.getByRole('textbox',{name:/Cerca (una parola latina|in italiano)/,exact:true});
 const access=p.getByRole('button',{name:'Enable accessibility',exact:true});
 for(let i=0;i<30;i++){
  if(await t.count())return;
  if(await access.count()){
   await access.evaluate(e=>Object.assign(e.style,{left:'10px',top:'10px',width:'30px',height:'30px',zIndex:'99999'})).catch(()=>{});
   await access.click({force:true,timeout:1000}).catch(()=>{});
  }
  await wait(1000);
 }
 throw new Error('Flutter search field not accessible');
};
const find=async(p,row,isReverse)=>{
 const [lemma,,gloss]=row;
 const field=p.getByRole('textbox',{name:isReverse?'Cerca in italiano':'Cerca una parola latina',exact:true});
 if(!(await field.count()))await p.getByRole('checkbox',{name:isReverse?'Italiano–latino':'Latino–italiano',exact:true}).click();
 await p.getByRole('button',{name:'Cancella ricerca',exact:true}).click();await field.click();await wait(180);await field.click();await p.keyboard.insertText(isReverse?reverse[lemma]:lemma);await p.keyboard.press('Enter');
 const found=p.getByRole('button',{name:new RegExp('^'+lemma+' '+(isReverse?'.*':'.*Lemma esatto'))});
 await found.first().click({timeout:isReverse?2200:15000});
 await p.getByRole('banner',{name:lemma,exact:true}).waitFor({timeout:15000});
 await p.getByText('1. '+gloss,{exact:true}).waitFor({timeout:15000});
};
(async()=>{
 const engine=process.argv[2];assert.ok(['chromium','webkit'].includes(engine));
 const bt=engine==='chromium'?chromium:webkit;
 const conf={headless:true,viewport:{width:1250,height:950},...(process.env.B155_BROWSER?{executablePath:process.env.B155_BROWSER}:{}),...(engine==='chromium'?{args:['--no-sandbox','--force-renderer-accessibility']}: {})};
 const profile=fs.mkdtempSync(path.join(os.tmpdir(),'b155-'));
 const srv=spawn('python3',['-m','http.server','8797','--bind','127.0.0.1','--directory',process.argv[4]],{stdio:'ignore'});
 let ctx,empty;const stop=async()=>{if(srv.exitCode===null&&srv.signalCode===null){const p=once(srv,'exit');srv.kill();await p;}};
 const checks={online:[],onlineReverse:[],offline:[],offlineReverse:[],failures:{}};
 try{
  for(let i=0;i<60;i++){try{const r=await fetch(site);if(r.ok){await r.text();break;}}catch{}await wait(100);}
  ctx=await bt.launchPersistentContext(profile,conf);let page=ctx.pages()[0]||await ctx.newPage();
  const version=ctx.browser()?.version();
  await page.goto(site,{waitUntil:'domcontentloaded'});await enable(page);
  for(const z of fixture){await find(page,z,false);checks.online.push(z[0]);}
  if(process.env.B155_REVERSE==='1')for(const z of fixture){try{await find(page,z,true);checks.onlineReverse.push(z[0]);}catch(e){(checks.reverseMissing??=[]).push(z[0]);checks.failures[z[0]]=await page.locator('body').ariaSnapshot().then(s=>s.slice(0,2500));}}
  await page.waitForFunction(()=>navigator.serviceWorker.controller&&document.querySelector('#offline-status')?.dataset.ready==='true',{},{timeout:65000});
  assert.ok(await page.evaluate(async u=>!!(await caches.match(u)),asset));
  console.error(JSON.stringify({cache:await page.evaluate(async()=>Promise.all((await caches.keys()).map(async n=>[n,(await (await caches.open(n)).keys()).length])))}));
  await page.getByRole('checkbox',{name:'Latino–italiano',exact:true}).click().catch(()=>{});
  await page.getByRole('button',{name:'Cancella ricerca',exact:true}).click();
  await wait(400);
  await ctx.close();ctx=null;
  await stop();await assert.rejects(fetch(site,{signal:AbortSignal.timeout(2500)}));
  empty=await bt.launch(conf);const fresh=await empty.newPage();await assert.rejects(fresh.goto(site,{timeout:8000}));
  await empty.close();empty=null;
  ctx=await bt.launchPersistentContext(profile,conf);page=ctx.pages()[0]||await ctx.newPage();
  await page.goto(site,{waitUntil:'domcontentloaded'});
  await enable(page);
  const forward=page.getByRole('checkbox',{name:'Latino–italiano',exact:true});
  if(!(await page.getByRole('textbox',{name:'Cerca una parola latina',exact:true}).count()))await forward.click({timeout:5000});
  for(const z of fixture){await find(page,z,false);checks.offline.push(z[0]);}
  if(process.env.B156_OFFLINE_REVERSE==='1')for(const z of fixture){await find(page,z,true);checks.offlineReverse.push(z[0]);}
  console.log(JSON.stringify({engine,version,serverStopped:true,negativeFreshProfile:true,lookup:checks,release:false}));
 }catch(e){if(ctx){const p=ctx.pages()[0];if(p)console.error(await p.locator('body').ariaSnapshot().catch(()=>''));}console.error(checks);throw e;}
 finally{if(ctx)await ctx.close();if(empty)await empty.close();await stop();fs.rmSync(profile,{recursive:true,force:true});}
})().catch(e=>{console.error(e);process.exit(1)});
