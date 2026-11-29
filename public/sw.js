// Cache only the lightweight app shell & offline advisory data on install;
// lazy-cache MP3 recordings on playback so 2G installs stay fast and resilient.
const CACHE = 'gramsetu-field-v7';
self.addEventListener('install', event => event.waitUntil((async () => {
  const response = await fetch('/api/mobile/offline-assets', {cache:'no-store'});
  if (!response.ok) throw new Error('Offline bundle unavailable');
  const assets = await response.json();
  const cache = await caches.open(CACHE);
  await cache.addAll(assets.map(url => new Request(url, {cache:'reload'})));
  await self.skipWaiting();
})()));
self.addEventListener('activate', event => event.waitUntil((async () => {
  for (const key of await caches.keys()) {
    if (key.startsWith('gramsetu-field-') && key !== CACHE) await caches.delete(key);
  }
  await self.clients.claim();
})()));
async function serve(request) {
  const cache = await caches.open(CACHE);
  const url = new URL(request.url);
  const key = request.mode === 'navigate' ? '/' : url.pathname;
  const saved = await cache.match(key);
  if (!saved) {
    const net = await fetch(request);
    if (net.ok && url.pathname.startsWith('/audio/') && !request.headers.get('range')) {
      cache.put(key, net.clone()).catch(() => {});
    }
    return net;
  }
  const range = request.headers.get('range');
  if (range && url.pathname.startsWith('/audio/')) {
    const match = /^bytes=(\d+)-(\d*)$/.exec(range);
    if (!match) return saved;
    const bytes = await saved.arrayBuffer();
    const start = Number(match[1]), end = match[2] ? Math.min(Number(match[2]), bytes.byteLength-1) : bytes.byteLength-1;
    if (start > end) return new Response(null, {status:416, headers:{'Content-Range':'bytes */'+bytes.byteLength}});
    return new Response(bytes.slice(start, end+1), {status:206, headers:{
      'Content-Type':'audio/mpeg','Accept-Ranges':'bytes','Content-Length':String(end-start+1),
      'Content-Range':'bytes '+start+'-'+end+'/'+bytes.byteLength
    }});
  }
  return saved;
}
self.addEventListener('fetch', event => {
  const url = new URL(event.request.url);
  if (url.origin !== self.location.origin || event.request.method !== 'GET' ||
      url.pathname.startsWith('/api/') || url.pathname.startsWith('/phone/')) return;
  event.respondWith(serve(event.request));
});
