const sha=async data=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',data)),b=>b.toString(16).padStart(2,'0')).join('');
export function packedReader(archive,m,cacheBytes=4*1024*1024){
 if(!Number.isSafeInteger(m.bytes)||m.bytes<=0||![131072,524288,2097152].includes(m.blockBytes)||
 !Number.isSafeInteger(cacheBytes)||cacheBytes<0||m.rows.length!==Math.ceil(m.bytes/m.blockBytes))throw Error('Invalid manifest');
 let offset=0;
 for(const [i,b] of m.rows.entries()){
  if(b.start!==offset||b.bytes!==Math.min(m.blockBytes,m.bytes-i*m.blockBytes)||
   !Number.isSafeInteger(b.length)||b.length<1||b.length>b.bytes||!['raw','gzip'].includes(b.codec)||
   (b.codec==='raw'&&b.length!==b.bytes)||! /^[a-f0-9]{64}$/.test(b.sha))throw Error('Invalid block metadata');
  offset+=b.length;
 }
 if(offset!==archive.bytes)throw Error('Invalid packed size');
 const cache=new Map();let cached=0,loads=0;
 async function inflate(i){
  if(cache.has(i)){const b=cache.get(i);cache.delete(i);cache.set(i,b);return b;}
  const b=m.rows[i],src=await archive.read(b.start,b.length);loads++;
  let data=src;
  if(b.codec==='gzip'){
   data=new Uint8Array(b.bytes);
   const stream=new ReadableStream({start(c){c.enqueue(src);c.close();}}).pipeThrough(new DecompressionStream('gzip')).getReader();
   let done=0;
   try{
    while(true){
     const n=await stream.read();if(n.done)break;
     if(done+n.value.length>b.bytes)throw Error('Expanded block exceeded bound');
     data.set(n.value,done);done+=n.value.length;
    }
   }catch(e){await stream.cancel().catch(()=>{});throw e;}
   finally{stream.releaseLock();}
   if(done!==b.bytes)throw Error('Wrong expanded length');
  }
  if(await sha(data)!==b.sha)throw Error('Wrong expanded checksum');
  if(data.length<=cacheBytes&&!cache.has(i)){
   while(cached+data.length>cacheBytes){const k=cache.keys().next().value;cached-=cache.get(k).length;cache.delete(k);}
   cached+=data.length;cache.set(i,data);
  }
  return data;
 }
 return {info:()=>({cached,loads}),
  async read(start,length){
   if(!Number.isSafeInteger(start)||!Number.isSafeInteger(length)||start<0||length<0||
    length>m.blockBytes||start>m.bytes-length)throw Error('Read outside archive or larger than one block');
   const out=new Uint8Array(length);
   for(let p=0;p<length;){
    const i=Math.floor((start+p)/m.blockBytes),inBlock=(start+p)%m.blockBytes;
    const b=await inflate(i),n=Math.min(length-p,b.length-inBlock);
    out.set(b.subarray(inBlock,inBlock+n),p);p+=n;
   }
   return out;
  }};
}
