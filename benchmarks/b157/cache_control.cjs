const {webkit,chromium}=require('playwright');
const {mkdtempSync,rmSync}=require('node:fs');
const {spawn}=require('node:child_process');
const {once}=require('node:events');
const {setTimeout:wait}=require('node:timers/promises');
const start=()=>spawn('python3',['-m','http.server','8798','--bind','127.0.0.1','--directory','probe'],{stdio:'ignore'});
const url='http://127.0.0.1:8798/';
const packs={small:['small.bin'],chunked:Array.from({length:8},(_,i)=>'part'+i+'.bin'),whole:['whole.bin']};
const bt=process.env.CHROMIUM?chromium:webkit, opts=process.env.CHROMIUM?{headless:true,executablePath:process.env.CHROMIUM,args:['--no-sandbox']}:{headless:true};
(async()=>{
 for(const [name,files] of Object.entries(packs)){
  if(process.env.ONLY && name!==process.env.ONLY) continue;
  const profile=mkdtempSync('/tmp/b157-probe-'); const srv=start(); let ctx;
  const item={name,files:files.length};
  try{
   for(let i=0;i<60;i++){try{if((await fetch(url)).ok)break;}catch{}await wait(100);}
   ctx=await bt.launchPersistentContext(profile,opts);
   const page=ctx.pages()[0]||await ctx.newPage();
   await page.goto(url+'index.html');
   item.online=await page.evaluate(async files=>{
    await navigator.serviceWorker.register('sw.js');
    await navigator.serviceWorker.ready;
    if(!navigator.serviceWorker.controller)await new Promise(r=>navigator.serviceWorker.addEventListener('controllerchange',r,{once:true}));
    const cache=await caches.open('b157-probe');
    const errors=[];
    for(const f of ['index.html',...files]){
     try{const r=await fetch(f,{cache:'reload'});if(!r.ok)throw Error('HTTP '+r.status);await cache.put(f,r);}
     catch(e){errors.push([f,e.name,e.message]);}
    }
    return {keys:(await cache.keys()).length,errors};
   },files);
   await ctx.close();ctx=null;
   const done=once(srv,'exit');srv.kill();await done;
   ctx=await bt.launchPersistentContext(profile,opts);
   const p=ctx.pages()[0]||await ctx.newPage();
   await p.goto(url+'index.html',{timeout:15000});
   item.offline=await p.evaluate(async files=>{
    const cache=await caches.open('b157-probe');
    const delivered=[];
    for(const f of files){try{const r=await fetch(f);delivered.push(r.ok?(await r.blob()).size:0);}catch{delivered.push(0);}}
    return {keys:(await cache.keys()).length,delivered};
   },files);
  }catch(e){item.error=String(e);}
  finally{if(srv.exitCode===null&&srv.signalCode===null){const done=once(srv,'exit');srv.kill();await done;}if(ctx)await ctx.close();rmSync(profile,{recursive:true,force:true});}
  console.log(JSON.stringify(item));
 }
})().catch(e=>{console.error(e);process.exit(1);});
