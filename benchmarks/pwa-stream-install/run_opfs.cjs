const {chromium,webkit}=require('playwright');
const fs=require('node:fs'),assert=require('node:assert/strict');
const {spawn,execFileSync}=require('node:child_process'),{once}=require('node:events');
const os=require('node:os'),path=require('node:path');
const {setTimeout:delay}=require('node:timers/promises');
const spec=JSON.parse(fs.readFileSync('expected.json')),base='http://127.0.0.1:8769';
function pss(root){
 const jobs=execFileSync('ps',['-eo','pid=,ppid='],{encoding:'utf8'}).trim().split('\n').map(l=>l.trim().split(/\s+/).map(Number));
 const ids=new Set([root]);for(let prev=0;prev!==ids.size;){prev=ids.size;for(const [pid,p] of jobs)if(ids.has(p))ids.add(pid);}
 let n=0,value=0;
 for(const pid of ids){try{const m=fs.readFileSync('/proc/'+pid+'/smaps_rollup','utf8').match(/^Pss:\s+(\d+) kB/m);if(m){n++;value+=Number(m[1]);}}catch{}}
 return n?value:null;
}
async function start(){
 const s=spawn('python3',['-m','http.server','8769','--bind','127.0.0.1','--directory','site'],{stdio:'ignore'});
 for(let i=0;i<60;i++){if(s.exitCode!==null)break;try{const r=await fetch(base);if(r.ok){await r.arrayBuffer();return s;}}catch{}await delay(100);}
 s.kill();throw Error('test server not ready');
}
async function stop(s){
 if(s.exitCode===null&&s.signalCode===null){const x=once(s,'exit');s.kill();await x;}
}
async function run(engine,v){
 const bt=engine==='chromium'?chromium:webkit;
 const config={headless:true,...(engine==='chromium'&&process.env.CHROMIUM?{executablePath:process.env.CHROMIUM,args:['--no-sandbox']}:{})};
 const persistent=process.argv.includes('--persistent');
 const profile=persistent?fs.mkdtempSync(path.join(os.tmpdir(),'latino-opfs-')):null;
 const s=await start();let bs,b,c,sample;
 try{
  async function openContext(){
    if(persistent)c=await bt.launchPersistentContext(profile,config);
    else{bs=await bt.launchServer(config);b=await bt.connect(bs.wsEndpoint());c=await b.newContext();}
    await c.route('**/*',r=>r.request().url().startsWith(base+'/')?r.continue():r.abort());
  }
  await openContext();
  const root=bs?.process().pid,startKiB=root?pss(root):null;let sampledPeakKiB=startKiB,samples=0;
  if(root)sample=setInterval(()=>{try{const k=pss(root);if(k!==null){sampledPeakKiB=Math.max(sampledPeakKiB||0,k);samples++;}}catch{}},200);
  const errors=[];
  async function load(offline) {
   const page=await c.newPage();page.on('pageerror',e=>errors.push(String(e)));
   await page.goto(base+'/?variant='+v+(offline?'&offline=1':''));await page.waitForFunction(()=>window.benchResult||window.problem,{},{timeout:85000});
   const r=await page.evaluate(()=>window.benchResult??window.problem);
   assert.equal(typeof r,'object',String(r));
   for(const [k,a] of Object.entries(spec[v]))assert.deepEqual(r.query[k],a);
   await page.getByRole('button',{name:'Repeat lookup'}).click();await page.waitForFunction(()=>window.lookupResult);
   const again=await page.evaluate(()=>window.lookupResult);
   for(const [k,a] of Object.entries(spec[v]))assert.deepEqual(again[k],a);
   const cache=await page.evaluate(async()=>{let paths=[];for(const n of await caches.keys())paths.push(...(await (await caches.open(n)).keys()).map(q=>new URL(q.url).pathname));return paths;});
   assert.ok(cache.includes('/store.mjs')&&!cache.some(p=>/\.(sqlite|bin|json)$/.test(p)));
   if(offline){assert.equal(r.dbFetches,0);assert.equal(r.streamed,0);}
   else{assert.equal(r.dbFetches,1);assert.equal(r.streamed,JSON.parse(fs.readFileSync('site/'+v+'/manifest.json')).bytes);assert.ok(r.maxChunk<=131072 && r.downloaded===fs.statSync('site/'+v+'/packed.bin').size&&r.chunks>1);}
   await page.evaluate(()=>window.closeStore());await page.close();
   return {...r,queryRows:[r.query.exact.length,r.query.form.length,r.query.prefix.length],queryMs:r.query.queryMs,warmQueryMs:again.queryMs,query:undefined};
  }
  let rollback=false;
  if(process.argv.includes('--fault')&&v==='baseline'){
   const bin=fs.readFileSync('site/baseline/packed.bin');bin[bin.length-300]^=1;
   await c.route('**/baseline/packed.bin',r=>r.fulfill({status:200,body:bin,headers:{'content-type':'application/octet-stream'}}));
   const bad=await c.newPage();await bad.goto(base+'/?variant=baseline');
   await bad.waitForFunction(()=>window.problem||window.benchResult);
   const problem=await bad.evaluate(()=>window.problem);
   assert.match(problem,/checksum|decompress|inflate|integrity|invalid|gzip|incorrect data check/i);
   await bad.close();await c.unroute('**/baseline/packed.bin');
   const missing=await c.newPage();await missing.goto(base+'/?variant=baseline&offline=1');
   await missing.waitForFunction(()=>window.problem||window.benchResult);
   assert.match(await missing.evaluate(()=>window.problem),/No verified offline database/);
   await missing.close();rollback=true;
  }
  const fresh=await load(false);
  const version=c.browser()?.version()??null;
  if(persistent){await c.close();c=null;}
  await stop(s);
  await assert.rejects(fetch(base,{signal:AbortSignal.timeout(2500)}));
  if(persistent)await openContext();
  if(engine==='chromium')await c.setOffline(true);
  const offline=await load(true);
  const missing=await c.newPage();await missing.goto(base+'/?offline=1&variant='+(v==='fixture'?'baseline':'fixture'));
  await missing.waitForFunction(()=>window.problem);assert.match(await missing.evaluate(()=>window.problem),/No verified offline database/);
  await missing.close();assert.deepEqual(errors,[]);
  return {engine,version,persistent,rollback,variant:v,fresh,offline,startKiB,sampledPeakKiB,samples};
 }finally{if(sample)clearInterval(sample);if(persistent&&c)await c.close();if(b)await b.close();if(bs)await bs.close();await stop(s);if(profile)fs.rmSync(profile,{recursive:true,force:true});}
}
(async()=>{
 const engine=process.argv[2];if(!['chromium','webkit'].includes(engine))throw Error('pass chromium or webkit');
 for(const v of ['baseline','fixture'])console.log(JSON.stringify(await run(engine,v)));
})().catch(err=>{console.error(err);process.exit(1);});
