// Guarda só a carinha no aparelho para abrir rápido; sempre tenta a versão nova primeiro.
// Login (/auth) e conversa (/api) nunca passam pelo cache.
const CACHE = 'robozinho-v5';
const ARQUIVOS = ['/', '/index.html', '/manifest.webmanifest', '/icon-192.png', '/icon-512.png', '/apple-touch-icon.png'];
self.addEventListener('install', e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(ARQUIVOS))); self.skipWaiting(); });
self.addEventListener('activate', e => e.waitUntil(
  caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim())
));
self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.origin !== location.origin || !ARQUIVOS.includes(url.pathname)) return;
  e.respondWith(fetch(e.request).then(r => {
    if (r.ok){ const c = r.clone(); caches.open(CACHE).then(k => k.put(url.pathname, c)); }
    return r;
  }).catch(() => caches.match(url.pathname)));
});
