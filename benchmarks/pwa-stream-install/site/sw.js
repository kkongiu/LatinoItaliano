const files=["./", "./index.html", "./store.mjs", "./reader.mjs", "./ui.mjs", "./vendor/index.mjs", "./vendor/node.mjs", "./vendor/sqlite3-bundler-friendly-CKJF5XEn.mjs", "./vendor/sqlite3-worker1-promiser.mjs", "./vendor/sqlite3-worker1.mjs", "./vendor/sqlite3.wasm"];
const id='latino-stream-shell-v1';
self.addEventListener('install',e=>e.waitUntil(caches.open(id).then(c=>c.addAll(files)).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
self.addEventListener('fetch',e=>{
 const u=new URL(e.request.url),base=new URL(self.registration.scope);
 if(u.origin!==base.origin||!u.pathname.startsWith(base.pathname)||/\.(sqlite|bin|json)$/.test(u.pathname)) return;
 const key=e.request.mode==='navigate'?new URL('./index.html',base).href:u.href;
 e.respondWith(caches.match(key).then(r=>r||fetch(e.request)));
});
