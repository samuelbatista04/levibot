// Guarda no aparelho a carinha, as fotos e os sons, para os joguinhos seguirem funcionando mesmo se o
// servidorzinho do Termux parar ou demorar. A carinha tenta sempre a versão nova primeiro; fotos, sons e
// músicas saem da cópia guardada na hora e são renovados em segundo plano.
// Login (/auth) e conversa (/api) nunca passam pelo cache.
const CACHE = 'robozinho-v8', MIDIA = 'robozinho-midia-v1';
const ARQUIVOS = ['/', '/index.html', '/manifest.webmanifest', '/icon-192.png', '/icon-512.png', '/apple-touch-icon.png', '/fonte-pixel.ttf'];
self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => Promise.all(ARQUIVOS.map(a => c.add(a).catch(() => {})))));
  self.skipWaiting();
});
self.addEventListener('activate', e => e.waitUntil(
  caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE && k !== MIDIA).map(k => caches.delete(k)))).then(() => self.clients.claim())
));
self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.origin !== location.origin) return;
  if (ARQUIVOS.includes(url.pathname)){
    e.respondWith(fetch(e.request).then(r => {
      if (r.ok){ const c = r.clone(); caches.open(CACHE).then(k => k.put(url.pathname, c)); }
      return r;
    }).catch(() => caches.match(url.pathname)));
  } else if (/^\/(fotos|sons)\/[\w.-]+$/.test(url.pathname)){
    e.respondWith(midia(e, url.pathname));
  }
});
async function midia(e, chave){
  const k = await caches.open(MIDIA), guardada = await k.match(chave);
  const nova = fetch(e.request.url, {cache:'no-store'}).then(r => {
    if (r.ok) return k.put(chave, r.clone()).then(() => r, () => r);
    return r;
  });
  if (guardada){ e.waitUntil(nova.catch(() => {})); return guardada; }
  return nova;
}
