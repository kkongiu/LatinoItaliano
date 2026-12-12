const {chromium,webkit}=require('playwright');
const assert=require('node:assert/strict');
const {spawn}=require('node:child_process');
const {once}=require('node:events');
const {setTimeout:delay}=require('node:timers/promises');
const origin='http://127.0.0.1:8765';
const url=origin+'/LatinoItaliano/?smoke=1';
async function startServer(){
 const server=spawn('python3',['-m','http.server','8765','--bind','127.0.0.1','--directory','../site'],{stdio:['ignore','ignore','inherit']});
 for(let i=0;i<100;i++){
   if(server.exitCode!==null)throw Error('HTTP server exited');
   try{const r=await fetch(origin+'/LatinoItaliano/index.html');if(r.ok){await r.arrayBuffer();return server;}}catch{}
   await delay(100);
 }
 server.kill();throw Error('HTTP server not ready');
}
async function stopServer(server){
 if(server.exitCode===null&&server.signalCode===null){
  const done=once(server,'exit');server.kill('SIGTERM');await done;
 }
 await assert.rejects(fetch(origin+'/LatinoItaliano/index.html',{cache:'no-store',signal:AbortSignal.timeout(3000)}));
 console.log('ORIGIN_UNREACHABLE_CONFIRMED');
}
(async()=>{
 for(const [name,type] of [['chromium',chromium],['webkit',webkit]]){
  const server=await startServer();
  const browser=await type.launch({headless:true});
  try{
   const context=await browser.newContext();
   // Only the local origin is allowed in the test. The origin itself is
   // physically stopped before the offline navigation. WebKit's synthetic
   // offline switch can abort navigation before a service worker handles it.
   await context.route('**/*',route=>route.request().url().startsWith(origin+'/')?route.continue():route.abort());
   const errors=[];
   async function load(phase){
     const page=await context.newPage();
     page.on('console',m=>console.log(name,phase,'console',m.type(),m.text().slice(0,1200)));
     page.on('pageerror',e=>{errors.push(String(e));console.log(name,phase,'pageerror',e.stack||String(e))});
     page.on('requestfailed',q=>console.log(name,phase,'requestfailed',q.url(),q.failure()?.errorText));
     page.on('response',q=>{if(q.status()>=400)console.log(name,phase,'HTTP',q.status(),q.url())});
     const ok=page.waitForEvent('console',{predicate:m=>m.text().includes('PWA_SMOKE_OK'),timeout:60000});
     const target=phase==='online'?url:url+'&expectSaved=1';
     await Promise.all([ok,page.goto(target,{waitUntil:'load',timeout:60000})]);
     console.log(name,phase,'LOOKUP_OK');
     return page;
   }
   const page=await load('online');
   await page.waitForFunction(()=>navigator.serviceWorker.controller!==null,{},{timeout:120000});
   await page.waitForFunction(()=>document.querySelector('#offline-status')?.dataset.ready==='true',{},{timeout:120000});
   const cache=await page.evaluate(async()=>{const names=await caches.keys();return Promise.all(names.map(async n=>[n,(await (await caches.open(n)).keys()).length]))});
   assert.ok(cache.some(([n,count])=>n.startsWith('latinoitaliano-pwa-')&&count>20));
   console.log(name,'cached',cache);
   await page.close();
   await stopServer(server);
   if(name==='chromium')await context.setOffline(true);
   const second=await load('offline-new-page');
   await second.close();
   assert.deepEqual(errors,[]);
   console.log(name+' PWA_OFFLINE_RESTART_OK');
  }finally{await browser.close();if(server.exitCode===null&&server.signalCode===null){const done=once(server,'exit');server.kill('SIGTERM');await done;}}
 }
})().catch(e=>{console.error(e);process.exit(1);});
