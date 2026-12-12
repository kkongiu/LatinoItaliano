const CACHE = 'latinoitaliano-pwa-883a08b0614ccb31d67d';
const FILES = [".last_build_id", "CC-BY-NC-SA-4.0.txt", "DATA_LICENSES.md", "LICENSE", "THIRD_PARTY_NOTICES.md", "assets/AssetManifest.bin", "assets/AssetManifest.bin.json", "assets/FontManifest.json", "assets/NOTICES", "assets/assets/learning-demo.sqlite", "assets/fonts/MaterialIcons-Regular.otf", "assets/fonts/fallback/Roboto-Regular.ttf", "assets/shaders/ink_sparkle.frag", "assets/shaders/stretch_effect.frag", "canvaskit/canvaskit.js", "canvaskit/canvaskit.js.symbols", "canvaskit/canvaskit.wasm", "canvaskit/chromium/canvaskit.js", "canvaskit/chromium/canvaskit.js.symbols", "canvaskit/chromium/canvaskit.wasm", "canvaskit/skwasm.js", "canvaskit/skwasm.js.symbols", "canvaskit/skwasm.wasm", "canvaskit/skwasm_heavy.js", "canvaskit/skwasm_heavy.js.symbols", "canvaskit/skwasm_heavy.wasm", "canvaskit/webparagraph/canvaskit.js", "canvaskit/webparagraph/canvaskit.js.symbols", "canvaskit/webparagraph/canvaskit.wasm", "canvaskit/wimp.js", "canvaskit/wimp.js.symbols", "canvaskit/wimp.wasm", "favicon.png", "flutter.js", "flutter.js.map", "flutter_bootstrap.js", "icons/Icon-192.png", "icons/Icon-512.png", "icons/Icon-maskable-192.png", "icons/Icon-maskable-512.png", "index.html", "main.dart.js", "manifest.json", "sqflite_sw.js", "sqlite-wasm-data.js", "sqlite3.wasm", "version.json"];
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
