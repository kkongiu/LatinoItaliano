const name = 'b157-probe';
self.addEventListener('install', e=>e.waitUntil(self.skipWaiting()));
self.addEventListener('activate', e=>e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e=>{
  if(e.request.method==='GET')e.respondWith((async()=>{
    const c=await caches.open(name);
    return await c.match(e.request) || fetch(e.request);
  })());
});
