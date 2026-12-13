const assert=require('node:assert/strict'),http=require('node:http'),fs=require('node:fs'),path=require('node:path');
const crypto=require('node:crypto'),os=require('node:os'),{chromium,webkit}=require('playwright');
const [file,packed,engine]=process.argv.slice(2);
const M=JSON.parse(fs.readFileSync(path.join(packed,'manifest.json')));
const hash=v=>crypto.createHash('sha256').update(v).digest('hex');
const appFiles={'/chunks.mjs':path.join(__dirname,'../pwa-indexeddb/chunks.mjs'),'/reader.mjs':'reader.mjs'};
const sha=hash(fs.readFileSync(path.join(packed,'manifest.json')));
const fd=fs.openSync(file,'r');
const starts=[0,M.blockBytes-2000,M.bytes-4096,...Array.from({length:64},(_,i)=>(Math.imul(i+1,2514389)>>>0)%(M.bytes-4096))];
const expected=starts.map(at=>{const b=Buffer.alloc(4096);assert.equal(fs.readSync(fd,b,0,4096,at),4096);return hash(b);});fs.closeSync(fd);
let downloads=0;
const server=http.createServer((q,r)=>{
 if(q.url==='/'){r.end('<!doctype html><meta charset=utf-8><title>Preflight</title>');return;}
 const i=/^\/part\/(\d+)$/.exec(q.url);
 if(i&&Number(i[1])<M.packed.hashes.length){
  downloads++;const start=Number(i[1])*M.packed.chunkBytes,end=Math.min(M.packed.bytes,start+M.packed.chunkBytes)-1;
  fs.createReadStream(path.join(packed,'packed.bin'),{start,end}).pipe(r);return;
 }
 if(Object.hasOwn(appFiles,q.url)){r.setHeader('content-type','text/javascript');fs.createReadStream(appFiles[q.url]).pipe(r);return;}
 r.statusCode=404;r.end();
});
async function run(){
 await new Promise(f=>server.listen(0,'127.0.0.1',f));
 const profile=fs.mkdtempSync(path.join(os.tmpdir(),'latin-gzip-'));
 const browser=await (engine==='chromium'?chromium:webkit).launchPersistentContext(profile,engine==='chromium'&&process.env.CHROMIUM?{executablePath:process.env.CHROMIUM,args:['--no-sandbox']}:{});
 try {
  const page=await browser.newPage();await page.goto('http://127.0.0.1:'+server.address().port);
  const installMs=await page.evaluate(async m=>{
   const [c,{packedReader}]=await Promise.all([import('/chunks.mjs'),import('/reader.mjs')]);
   const t=performance.now(),db=await c.connect('gzip-preflight');
   await c.install(db,m.packed,async i=>{const r=await fetch('/part/'+i);if(!r.ok)throw Error('Install retrieval failed');return r.arrayBuffer();});
   db.close();window.reopen=async()=>packedReader(await c.open(await c.connect('gzip-preflight')),m);
   return performance.now()-t;
  },M);
  assert.equal(downloads,M.packed.hashes.length);
  const before=downloads;
  await page.context().setOffline(true);
  const result=await page.evaluate(async ({starts,expected})=>{
   const r=await window.reopen(), digest=async x=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',x)),b=>b.toString(16).padStart(2,'0')).join('');
   const t=[];
   for(const [i,at] of starts.entries()){
    const s=performance.now(),x=await r.read(at,4096);t.push(performance.now()-s);
    if(await digest(x)!==expected[i])throw Error('Read differs from SQLite bytes at '+at);
   }
   const first=t[0];t.sort((a,b)=>a-b);
   const timer=performance.now();await r.read(starts.at(-1),4096);const warmed=performance.now()-timer;
   await r.read(-1,4096).then(()=>{throw Error('Accepted illegal offset');},()=>{});
   if(r.info().cached>4*1024*1024)throw Error('Cache overflow');
   return {first,p95:t[Math.ceil(t.length*.95)-1],warm:warmed,...r.info()};
  },{starts,expected});
  assert.equal(downloads,before);
  console.log(JSON.stringify({fixture:hash(fs.readFileSync(file)),manifest:sha,engine,raw:M.bytes,packed:M.packed.bytes,manifestBytes:fs.statSync(path.join(packed,'manifest.json')).size,blockBytes:M.blockBytes,installMs,reads:starts.length,...result}));
 }finally{await browser.close();fs.rmSync(profile,{recursive:true,force:true});}
}
run().catch(e=>{console.error(e);process.exitCode=1;}).finally(()=>server.close());
