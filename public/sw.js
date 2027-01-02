// The installed launcher shares the existing live game. Never cache or proxy its game frame.
const CACHE = 'ccsv-launcher-v1';
const ASSETS = ['/offline.html', '/manifest.webmanifest', '/icons/ccsv-192.png',
  '/icons/ccsv-512.png', '/icons/ccsv-maskable-512.png', '/icons/ccsv-180.png'];
const icons = new Set(ASSETS);
self.addEventListener('install', event => {
  event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(ASSETS)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(keys
    .filter(key => key.startsWith('ccsv-launcher-') && key !== CACHE)
    .map(key => caches.delete(key)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', event => {
  const request = event.request, url = new URL(request.url);
  if (request.method !== 'GET' || url.origin !== self.location.origin) return;
  if (request.mode === 'navigate' && (url.pathname === '/' || url.pathname === '/index.html')) {
    // Always use the newest launcher when connected; offline only displays an honest status.
    event.respondWith(fetch(request, {cache:'no-store'}).catch(() => caches.match('/offline.html')));
  } else if (icons.has(url.pathname)) {
    // Revalidation first also makes logo/manifest updates available.
    event.respondWith(fetch(request).catch(() => caches.match(url.pathname)));
  }
});
