const {chromium,webkit}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {spawn,execFileSync}=require('node:child_process');
const {once}=require('node:events');
const {setTimeout:delay}=require('node:timers/promises');
const {performance}=require('node:perf_hooks');
const origin='http://127.0.0.1:8765';
const db='site/LatinoItaliano/assets/assets/learning-demo.sqlite';
const baseline='baseline.sqlite';
const fixture='synthetic.sqlite';
function pss(root){
 const lines=execFileSync('ps',['-eo','pid=,ppid='],{encoding:'utf8'}).trim().split('\n').map(l=>l.trim().split(/\s+/).map(Number));
 const ids=new Set([root]);for(let prev=0;prev!==ids.size;){prev=ids.size;for(const [pid,p] of lines)if(ids.has(p))ids.add(pid);}
 let n=0,value=0;
 for(const pid of ids){try {const s=fs.readFileSync('/proc/'+pid+'/smaps_rollup','utf8');const m=s.match(/^Pss:\s+(\d+) kB/m);if(m){n++;value+=Number(m[1]);}}catch{}}
 return n?value:null;
}
async function start(){
 const s=spawn('python3',['-m','http.server','8765','--bind','127.0.0.1','--directory','site'],{stdio:'ignore'});
 for(let i=0;i<80;i++){if(s.exitCode!==null)break;try{const r=await fetch(origin+'/LatinoItaliano/index.html');if(r.ok){await r.arrayBuffer();return s;}}catch{} await delay(100);}
 s.kill();throw Error('test server not ready');
}
async function stop(s){
 if(s.exitCode===null&&s.signalCode===null){const x=once(s,'exit');s.kill();await x;}
}
async function run(engine,source,kind){
 fs.copyFileSync(source,db);
 const s=await start();
 const bt=engine==='chromium'?chromium:webkit;
 const config={headless:true,...(engine==='chromium'&&process.env.CHROMIUM?{executablePath:process.env.CHROMIUM,args:['--no-sandbox']}:{})};
 let srv,b,timer;
 const times={},errors=[];
 try {
  srv=await bt.launchServer(config);b=await bt.connect(srv.wsEndpoint());
  const c=await b.newContext();
  await c.route('**/*',r=>r.request().url().startsWith(origin+'/')?r.continue():r.abort());
  const root=srv.process().pid;const startKiB=pss(root);
  let peak=startKiB,samples=0;
  timer=setInterval(()=>{try{const k=pss(root);if(k!==null){peak=Math.max(peak||0,k);samples++;}}catch{}},200);
  let fetched=[];
  async function load(phase){
   const page=await c.newPage(),start=performance.now();let importStart=null,importEnd=null,stats=null;
   page.on('pageerror',e=>errors.push(String(e)));
   if(phase==='online')page.on('response',r=>{if(r.url().endsWith('/learning-demo.sqlite'))fetched.push(r.status());});
   page.on('console',m=>{const t=performance.now()-start,v=m.text();if(v.includes('PWA_DB_IMPORT_START'))importStart=t;if(v.includes('PWA_DB_IMPORT_OK'))importEnd=t;if(v.includes('PWA_SMOKE_STATS_OK'))stats=v;});
   const ok=page.waitForEvent('console',{predicate:m=>m.text().includes('PWA_SMOKE_OK'),timeout:85000}).then(()=>performance.now()-start);
   const target=origin+'/LatinoItaliano/?smoke=1'+(phase==='offline'?'&expectSaved=1':'');
   const [smoke]=await Promise.all([ok,page.goto(target,{waitUntil:'domcontentloaded',timeout:85000})]);
   assert.ok(importEnd>=importStart&&importStart!==null&&importEnd!==null);
   assert.ok(stats&&stats.includes(kind==='fixture'?'lemmi: 50000':'lemmi: 4503'),stats);
   if(kind==='fixture')assert.ok(stats.includes('analisi: 1000000')&&stats.includes('accezioni: 150000'),stats);
   return {page,smoke,importMs:importEnd-importStart,stats};
  }
  const {page,...online}=await load('online');
  assert.ok(fetched.includes(200));
  await page.waitForFunction(()=>navigator.serviceWorker.controller&&document.querySelector('#offline-status')?.dataset.ready==='true',{},{timeout:85000});
  const readyDb=await page.evaluate(async()=>{
    for(const n of await caches.keys()){
     if(!n.startsWith('latinoitaliano-pwa-')) continue;
     if(await (await caches.open(n)).match(new URL('assets/assets/learning-demo.sqlite',location.origin+'/LatinoItaliano/'))) return true;
    }
    return false;
  });assert.ok(readyDb);
  await page.close();
  await stop(s);
  await assert.rejects(fetch(origin+'/LatinoItaliano/index.html',{signal:AbortSignal.timeout(2500)}));
  if(engine==='chromium') await c.setOffline(true);
  const {page:second,...offline}=await load('offline');await second.close();
  assert.deepEqual(errors,[]);
  return {engine,version:b.version(),kind,bytes:fs.statSync(source).size,online,offline,startKiB,sampledPeakKiB:peak,samples};
 }finally{if(timer)clearInterval(timer);if(b)await b.close();if(srv)await srv.close();await stop(s);}
}
(async()=>{
 const engine=process.argv[2];if(!['chromium','webkit'].includes(engine))throw Error('pass chromium or webkit');
 for(const [kind,f] of [['baseline',baseline],['fixture',fixture]])console.log(JSON.stringify(await run(engine,f,kind)));
})().catch(e=>{console.error(e);process.exit(1);});
