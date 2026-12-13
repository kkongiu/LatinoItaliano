import sqlite3InitModule from './vendor/index.mjs';
let pool,db;
const variants={
  baseline:{bytes:24788992,counts:[4503,4528,5998,106265]},
  fixture:{bytes:203120640,counts:[50000,50025,150000,1000000]}
};
const time=()=>performance.now();
function stats(){
  const count=sql=>db.selectValue(sql);
  return [count('select count(distinct search_key) from entry'),count('select count(*) from entry'),count('select count(*) from sense'),count('select count(*) from form')];
}
function lookup(variant){
  const read=(sql,bind)=>db.exec({sql,bind,rowMode:'array',returnValue:'resultRows'});
  const start=time();
  const exact=read('select lemma from entry where search_key=? order by id',['amo']);
  const form=read('select surface from form where search_key=? order by id limit 20',['amabo']);
  const prefix=variant==='fixture'?read('select search_key from entry where search_key>=? and search_key<? order by search_key limit 20',['zzqbench0001','zzqbench0002']):[];
  return {exact,form,prefix,queryMs:time()-start};
}
async function start(variant,allowImport){
  const spec=variants[variant];if(!spec||db)throw Error('invalid open');
  const begin=time();
  if(!navigator.storage?.getDirectory)throw Error('OPFS unavailable');
  const sqlite=await sqlite3InitModule();
  pool=await sqlite.installOpfsSAHPoolVfs({name:'latino-bench-opfs',directory:'.latino-opfs-bench-v1',initialCapacity:4});
  const filename='/'+variant+'.sqlite',storage=await navigator.storage.getDirectory(),marker='latino-opfs-v1-'+variant+'.ready';
  let ready=false;
  try{const h=await storage.getFileHandle(marker);ready=(await (await h.getFile()).text())===String(spec.bytes);}catch(e){if(e.name!=='NotFoundError')throw e;}
  ready=ready&&pool.getFileNames().includes(filename);
  let streamed=0,maxChunk=0,chunks=0,importMs=0,dbFetches=0;
  try{
    if(!ready){
      if(!allowImport)throw Error('No verified offline database');
      const started=time(),res=await fetch('./'+variant+'.sqlite',{cache:'no-store'});
      dbFetches++;
      if(!res.ok||!res.body||Number(res.headers.get('content-length'))!==spec.bytes)throw Error('Database transfer size mismatch');
      const reader=res.body.getReader();
      try{
        const written=await pool.importDb(filename,async()=>{
          const {done,value}=await reader.read();
          if(done){if(streamed!==spec.bytes)throw Error('Database stream ended early');return;}
          streamed+=value.byteLength;maxChunk=Math.max(maxChunk,value.byteLength);chunks++;
          if(streamed>spec.bytes)throw Error('Database stream exceeded the manifest');
          return value;
        });
        if(written!==spec.bytes||streamed!==spec.bytes)throw Error('Wrong SQLite byte count');
      }finally{await reader.cancel().catch(()=>{});reader.releaseLock();}
      importMs=time()-started;
    }
    const opened=time();
    db=new pool.OpfsSAHPoolDb(filename,'r');
    db.exec('pragma cache_size=-4096; pragma query_only=ON;');
    const counts=stats();
    if(counts.some((v,i)=>v!==spec.counts[i]))throw Error('Dictionary count mismatch');
    const query=lookup(variant),openAndCheckMs=time()-opened;
    if(!ready){
      const h=await storage.getFileHandle(marker,{create:true}),w=await h.createWritable();
      await w.write(String(spec.bytes));await w.close();
    }
    return {variant,counts,query,streamed,maxChunk,chunks,importMs,dbFetches,openAndCheckMs,totalMs:time()-begin,sqlite:sqlite.version.libVersion};
  }catch(e){
    if(db){db.close();db=null;}
    if(!ready&&pool.getFileNames().includes(filename))pool.unlink(filename);
    throw e;
  }
}
self.onmessage=async e=>{
 const {id,action,variant,allowImport}=e.data;let result;
 try{
  if(action==='open')result=await start(variant,allowImport);
  else if(action==='lookup'&&db)result=lookup(variant);
  else if(action==='close'){if(db){db.close();db=null;}result=true;}
  else throw Error('unknown command');
  self.postMessage({id,result});
 }catch(e){self.postMessage({id,error:String(e)});}
};
