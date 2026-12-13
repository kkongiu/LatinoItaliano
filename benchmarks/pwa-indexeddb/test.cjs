const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const http = require('node:http');
const os = require('node:os');
const path = require('node:path');
const {chromium,webkit} = require('playwright');

(async()=>{
  const moduleSource = await fs.readFile(path.join(__dirname,'chunks.mjs'));
  const server = http.createServer((req,res)=>{
    if(req.url==='/chunks.mjs') {
      res.writeHead(200,{'content-type':'text/javascript'});res.end(moduleSource);
    } else {
      res.writeHead(200,{'content-type':'text/html'});res.end('<!doctype html><title>IDB preflight</title>');
    }
  });
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
  try{
    for(const [name,engine] of [['chromium',chromium],['webkit',webkit]]) {
      const profile = await fs.mkdtemp(path.join(os.tmpdir(),'latin-idb-'));
      let context;
      const start = () => engine.launchPersistentContext(profile,{
        headless:true,
        ...(name==='chromium' && process.env.CHROMIUM ? {executablePath:process.env.CHROMIUM}:{}),
      });
      const addr = 'http://127.0.0.1:'+server.address().port;
      try{
        context = await start();
        const page = await context.newPage();await page.goto(addr);
        const tested = await page.evaluate(async () => {
          const lib = await import('/chunks.mjs'),db=await lib.connect('capacity-fixture');
          const eq=(actual,expected)=>{if(String(actual)!==String(expected))throw Error(actual+' != '+expected);};
          async function rejects(work,text){try{await work();}catch(e){if(String(e).includes(text))return;throw e;}throw Error('Missing rejection: '+text);}
          const rows=[[1,2,3,4],[5,6,7,8],[9,10]].map(x=>new Uint8Array(x).buffer);
          const hashes=await Promise.all(rows.map(async x=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',x)),b=>b.toString(16).padStart(2,'0')).join('')));
          const m={bytes:10,chunkBytes:4,hashes};
          await rejects(()=>lib.open(db),'No verified archive');
          await rejects(()=>lib.install(db,m,i=>i===1?new ArrayBuffer(4):rows[i]),'Invalid block 1');
          await rejects(()=>lib.open(db),'No verified archive');
          const id=await lib.install(db,m,i=>rows[i]),active=await lib.open(db);
          eq(await active.read(2,4),[3,4,5,6]);
          eq(await active.read(8,2),[9,10]);
          await rejects(()=>active.read(8,3),'Read outside archive');
          const other=await lib.connect('capacity-fixture');
          let downloaded=0;
          await rejects(()=>lib.install(other,m,i=>{
            downloaded++;
            if(i===1) throw Error('Interrupted transfer');
            return rows[i];
          }),'Interrupted transfer');
          eq(downloaded,2);
          const tx=db.transaction('chunks'),keys=await new Promise((ok,no)=>{
            const r=tx.objectStore('chunks').getAllKeys();r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error);
          });
          eq(keys.length,3);
          eq(await (await lib.open(other)).read(2,4),[3,4,5,6]);
          other.close();db.close();
          return {generation:id.generation,checks:8};
        });
        if (process.env.LATINO_IDB_STRESS_MIB) {
          const capacity=await page.evaluate(async mib=>{
            const lib=await import('/chunks.mjs'),db=await lib.connect('stress-fixture');
            const chunkBytes=2*1024*1024,bytes=mib*1024*1024;
            if(!Number.isSafeInteger(mib)||mib<2||mib%2!==0)throw Error('Use an even number of MiB');
            const pattern=new Uint8Array(chunkBytes);
            for(let i=0;i<chunkBytes;i+=65536)crypto.getRandomValues(pattern.subarray(i,i+65536));
            const make=i=>{const b=new Uint8Array(pattern);new DataView(b.buffer).setUint32(0,i);return b.buffer;};
            const hashes=[];
            for(let i=0;i<bytes/chunkBytes;i++){
              const d=new Uint8Array(await crypto.subtle.digest('SHA-256',make(i)));
              hashes.push(Array.from(d,b=>b.toString(16).padStart(2,'0')).join(''));
            }
            const start=performance.now();
            await lib.install(db,{bytes,chunkBytes,hashes},make);
            const installMs=performance.now()-start;
            const archive=await lib.open(db), result=await archive.read(bytes-chunkBytes,4);
            db.close();
            return {bytes,blocks:hashes.length,installMs,lastBlock:new DataView(result.buffer).getUint32(0)};
          },Number(process.env.LATINO_IDB_STRESS_MIB));
          assert.equal(capacity.lastBlock,capacity.blocks-1);
          console.log(JSON.stringify({name,capacity}));
        }
        await context.close();context = await start();
        const restart=await context.newPage();await restart.goto(addr);
        const reread=await restart.evaluate(async generation=>{
          const lib=await import('/chunks.mjs'),db=await lib.connect('capacity-fixture');
          const active=await lib.open(db), first=Array.from(await active.read(2,4));
          await new Promise((resolve,reject)=>{
            const t=db.transaction('chunks','readwrite');t.oncomplete=resolve;t.onerror=()=>reject(t.error);
            t.objectStore('chunks').put(new Uint8Array([5,6,7,9]).buffer,[generation,1]);
          });
          let corruption=false;
          try{await active.read(4,4);}catch(e){corruption=String(e).includes('Missing or damaged block 1');}
          db.close();
          return {first,corruption};
        },tested.generation);
        assert.deepEqual(reread,{first:[3,4,5,6],corruption:true});
        console.log(JSON.stringify({name,pass:true,checks:tested.checks+2}));
      }finally{if(context)await context.close();await fs.rm(profile,{recursive:true,force:true});}
    }
  }finally{await new Promise(resolve=>server.close(resolve));}
})().catch(err=>{console.error(err);process.exit(1);});
