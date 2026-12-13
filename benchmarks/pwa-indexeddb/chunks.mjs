// Experimental IndexedDB storage, not a SQLite VFS or production updater.
const request = r => new Promise((ok, no) => {
  r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error);
});
const done = t => new Promise((ok, no) => {
  t.oncomplete = ok; t.onabort = () => no(t.error || new Error('transaction aborted'));
});
const sha = async bytes => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes)),
  b => b.toString(16).padStart(2, '0')).join('');

export async function connect(name) {
  const opening = indexedDB.open(name, 1);
  opening.onupgradeneeded = () => {
    opening.result.createObjectStore('chunks');
    opening.result.createObjectStore('head');
  };
  return request(opening);
}
async function put(db, store, key, value) {
  const t = db.transaction(store, 'readwrite'), finished = done(t);
  t.objectStore(store).put(value, key);
  await finished;
}
const get = (db, store, key) => request(db.transaction(store).objectStore(store).get(key));

function manifest(spec) {
  if (!spec || !Number.isSafeInteger(spec.bytes) || spec.bytes < 1 ||
      !Number.isSafeInteger(spec.chunkBytes) || spec.chunkBytes < 1 || spec.chunkBytes > 2097152 ||
      !Array.isArray(spec.hashes) || spec.hashes.length > 4096 || spec.hashes.length !== Math.ceil(spec.bytes/spec.chunkBytes) ||
      spec.hashes.some(x => !/^[a-f0-9]{64}$/.test(x))) throw Error('Invalid manifest');
  return {bytes:spec.bytes, chunkBytes:spec.chunkBytes, hashes:[...spec.hashes]};
}
const sizeAt = (m,i) => Math.min(m.chunkBytes,m.bytes-i*m.chunkBytes);
async function discard(db, generation, count) {
  const t = db.transaction('chunks', 'readwrite'), finished = done(t), s = t.objectStore('chunks');
  for(let i=0;i<count;i++) s.delete([generation,i]);
  await finished;
}
export async function install(db, spec, download) {
  const m = manifest(spec), generation = crypto.randomUUID();
  let written = 0;
  try {
    for(let i=0;i<m.hashes.length;i++) {
      const row = await download(i);
      if (!(row instanceof ArrayBuffer) || row.byteLength !== sizeAt(m,i) ||
          await sha(row) !== m.hashes[i]) throw Error('Invalid block '+i);
      await put(db,'chunks',[generation,i],row);
      written++;
    }
    const pointer = {generation,...m};
    await put(db,'head','active',pointer);
    return pointer;
  } catch(e) {
    await discard(db,generation,written).catch(()=>{});
    throw e;
  }
}
export async function open(db) {
  const pointer = await get(db,'head','active');
  if(!pointer) throw Error('No verified archive');
  const m = manifest(pointer), generation = pointer.generation;
  if(typeof generation !== 'string' || !generation.length) throw Error('Invalid generation');
  return {
    bytes:m.bytes,
    async read(offset, length) {
      if(!Number.isSafeInteger(offset) || !Number.isSafeInteger(length) ||
         offset<0 || length<0 || length>m.chunkBytes || offset>m.bytes-length) {
        throw Error('Read outside archive or larger than one block');
      }
      const result=new Uint8Array(length);
      for(let pos=0;pos<length;) {
        const index=Math.floor((offset+pos)/m.chunkBytes);
        const row=await get(db,'chunks',[generation,index]);
        if(!(row instanceof ArrayBuffer) || row.byteLength!==sizeAt(m,index) ||
           await sha(row)!==m.hashes[index]) throw Error('Missing or damaged block '+index);
        const start=(offset+pos)%m.chunkBytes, count=Math.min(length-pos,row.byteLength-start);
        result.set(new Uint8Array(row,start,count),pos);
        pos+=count;
      }
      return result;
    },
  };
}
