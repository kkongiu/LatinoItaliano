const {chromium,webkit}=require('playwright');
const assert=require('node:assert/strict');
(async()=>{
 for(const [name,type] of [['chromium',chromium],['webkit',webkit]]){
  const browser=await type.launch({headless:true});
  try{
   const context=await browser.newContext();
   const page=await context.newPage();
   const errors=[];
   page.on('pageerror',e=>errors.push(String(e)));
   const url='http://localhost:8765/LatinoItaliano/?smoke=1';
   async function load(){
     const ok=page.waitForEvent('console',{predicate:m=>m.text().includes('PWA_SMOKE_OK'),timeout:120000});
     await page.goto(url,{waitUntil:'load'});
     await ok;
   }
   await load();
   await page.waitForFunction(()=>navigator.serviceWorker.controller!==null,{},{timeout:120000});
   await page.waitForFunction(()=>document.querySelector('#offline-status')?.dataset.ready==='true',{},{timeout:120000});
   await context.setOffline(true);
   // Restart, not merely a lookup in an already running document.
   await load();
   assert.deepEqual(errors,[]);
   console.log(name+' PWA_OFFLINE_RESTART_OK');
  }finally{await browser.close();}
 }
})().catch(e=>{console.error(e);process.exit(1);});
