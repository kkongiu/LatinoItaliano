const {chromium,webkit}=require('playwright');
const assert=require('node:assert/strict');
(async()=>{
 for(const [name,type] of [['chromium',chromium],['webkit',webkit]]){
  const browser=await type.launch({headless:true});
  try{
   const context=await browser.newContext();
   const errors=[];
   const url='http://127.0.0.1:8765/LatinoItaliano/?smoke=1';
   async function load(phase){
     const page=await context.newPage();
     page.on('console',m=>console.log(name,phase,'console',m.type(),m.text().slice(0,1200)));
     page.on('pageerror',e=>{errors.push(String(e));console.log(name,phase,'pageerror',e.stack||String(e))});
     page.on('requestfailed',q=>console.log(name,phase,'requestfailed',q.url(),q.failure()?.errorText));
     page.on('response',q=>{if(q.status()>=400)console.log(name,phase,'HTTP',q.status(),q.url())});
     const ok=page.waitForEvent('console',{predicate:m=>m.text().includes('PWA_SMOKE_OK'),timeout:60000});
     await page.goto(phase==='online'?url:url+'&expectSaved=1',{waitUntil:'load'});
     await ok;
     console.log(name,phase,'LOOKUP_OK');
     return page;
   }
   const page=await load('online');
   await page.waitForFunction(()=>navigator.serviceWorker.controller!==null,{},{timeout:120000});
   await page.waitForFunction(()=>document.querySelector('#offline-status')?.dataset.ready==='true',{},{timeout:120000});
   console.log(name,'cached',await page.evaluate(async()=>{const names=await caches.keys();return Promise.all(names.map(async n=>[n,(await (await caches.open(n)).keys()).length]))}));
   await page.close();
   await context.setOffline(true);
   const second=await load('offline-new-page');
   await second.close();
   assert.deepEqual(errors,[]);
   console.log(name+' PWA_OFFLINE_RESTART_OK');
  }finally{await browser.close();}
 }
})().catch(e=>{console.error(e);process.exit(1);});
