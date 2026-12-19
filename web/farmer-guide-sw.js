/* Opt-in offline guide only. Never intercept or cache account, API or order traffic. */
'use strict';
const CACHE = 'agriledger-farmer-guide-v2';
const GUIDE = '/farmer-guide';
self.addEventListener('install', event => {
  event.waitUntil((async () => {
    const response = await fetch(GUIDE, {cache: 'no-store', credentials: 'omit'});
    if (!response.ok || !(response.headers.get('content-type') || '').includes('text/html')) {
      throw new Error('Guide could not be saved');
    }
    const cache = await caches.open(CACHE);
    await cache.put(GUIDE, response);
    await self.skipWaiting();
  })());
});
self.addEventListener('activate', event => event.waitUntil((async () => {
  await caches.delete('agriledger-farmer-guide-v1');
  await self.clients.claim();
})()));
self.addEventListener('fetch', event => {
  const url = new URL(event.request.url);
  if (event.request.method !== 'GET' || event.request.mode !== 'navigate' ||
      url.origin !== self.location.origin || url.pathname !== GUIDE) return;
  event.respondWith((async () => {
    try {
      const response = await fetch(event.request);
      if (response.ok) return response;
      const saved = await (await caches.open(CACHE)).match(GUIDE);
      return saved || response;
    } catch (error) {
      const saved = await (await caches.open(CACHE)).match(GUIDE);
      if (saved) return saved;
      throw error;
    }
  })());
});
