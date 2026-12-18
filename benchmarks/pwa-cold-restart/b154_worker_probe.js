// Test-only: appended to a generated worker on localhost. No cache writes.
self.addEventListener('message', event => {
  if (event.data !== 'B154_READ_OFFLINE_CACHE' || !event.ports[0]) return;
  const port = event.ports[0];
  event.waitUntil((async () => {
    try {
      const names = await caches.keys();
      const cache = names.includes(CACHE) ? await caches.open(CACHE) : null;
      const asset = new URL('assets/assets/learning-demo.sqlite', scope).href;
      const response = cache ? await cache.match(asset) : null;
      port.postMessage({
        cacheName: CACHE, entries: cache ? (await cache.keys()).length : 0,
        expectedEntries: FILES.length, assetPresent: !!response,
        length: response?.headers.get('content-length') ?? null
      });
    } catch (e) {
      port.postMessage({error: String(e)});
    }
  })());
});
