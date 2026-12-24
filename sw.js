// Keeps the page, and every cover you have already seen, working without a connection.
const NAME = 'shelf-for-two-1';
addEventListener('install', e => { skipWaiting(); e.waitUntil(caches.open(NAME).then(c => c.addAll(['./', 'icon.png', 'manifest.webmanifest']))); });
addEventListener('activate', e => e.waitUntil(clients.claim()));
addEventListener('fetch', e => {
  const r = e.request, u = new URL(r.url), cover = u.hostname === 'covers.openlibrary.org';
  if (r.method !== 'GET' || !cover && u.origin !== location.origin) return;
  e.respondWith((async () => {
    const c = await caches.open(NAME), key = cover ? r.url : u.origin + u.pathname.replace(/index\.html$/, ''), old = await c.match(key);
    if (cover && old) return old;
    // The newest page wins, but a stalled connection gives way to the saved copy.
    try { const n = await fetch(r, old ? { signal: AbortSignal.timeout(4000) } : {}); if (n.ok) await c.put(key, n.clone()); return n; } catch (x) { if (old) return old; throw x; }
  })());
});
