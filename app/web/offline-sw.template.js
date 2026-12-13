const CACHE = 'latinoitaliano-pwa-__HASH__';
const FILES = __FILES__;
const scope = self.registration.scope;
const urls = FILES.map(f => new URL(f,scope).href);
self.addEventListener('install', event => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE);
    try {
      // Bounded batches prevent exhausting mobile connections.
      for(let i=0;i<urls.length;i+=8) await Promise.all(urls.slice(i,i+8).map(async url=>{
        const res=await fetch(url,{cache:'reload'});
        if(!res.ok)throw Error('Missing offline asset '+url);
        await cache.put(url,res);
      }));
    } catch (e) {await caches.delete(CACHE);throw e;}
  })());
});
self.addEventListener('message',event=>{
  if(event.data==='LATINO_ACTIVATE_UPDATE')event.waitUntil(self.skipWaiting());
});
self.addEventListener('activate',event=>event.waitUntil((async()=>{
  for(const name of await caches.keys())if(name.startsWith('latinoitaliano-pwa-')&&name!==CACHE)await caches.delete(name);
  await self.clients.claim();
})()));
self.addEventListener('fetch',event=>{
  if(event.request.method!=='GET'||!event.request.url.startsWith(scope))return;
  event.respondWith((async()=>{
    const cache=await caches.open(CACHE);
    if(event.request.mode==='navigate')return (await cache.match(new URL('index.html',scope).href))||fetch(event.request);
    const url=new URL(event.request.url);url.search='';url.hash='';
    return (await cache.match(url.href))||fetch(event.request);
  })());
});
