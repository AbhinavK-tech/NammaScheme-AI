/*
 * NammaScheme AI – Lightweight Service Worker
 * Caches static assets, visited screens, and scheme API JSON for offline viewing.
 * Never intercepts /api/chat POST requests (AI answers always stay honest).
 */

const CACHE_NAME = "nammascheme-v4";
const PRECACHE_URLS = [
  "/",
  "/eligibility",
  "/chat",
  "/static/css/style.css",
  "/static/js/app.js",
  "/manifest.json",
  "/api/schemes?lang=en"
];

self.addEventListener("install", function (event) {
  event.waitUntil(
    caches.open(CACHE_NAME).then(function (cache) {
      return cache.addAll(PRECACHE_URLS).catch(function () {
        // Ignore individual precache failures on slow networks
      });
    })
  );
  self.skipWaiting();
});

self.addEventListener("activate", function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(
        keys
          .filter(function (k) { return k !== CACHE_NAME; })
          .map(function (k) { return caches.delete(k); })
      );
    })
  );
  self.clients.claim();
});

self.addEventListener("fetch", function (event) {
  const req = event.request;
  if (req.method !== "GET" || req.url.includes("/api/chat")) {
    return;
  }

  // Network-first with cache fallback so online users always see fresh data
  event.respondWith(
    fetch(req)
      .then(function (networkRes) {
        if (networkRes && networkRes.status === 200) {
          const clone = networkRes.clone();
          caches.open(CACHE_NAME).then(function (cache) {
            cache.put(req, clone);
          });
        }
        return networkRes;
      })
      .catch(function () {
        return caches.match(req).then(function (cachedRes) {
          return cachedRes || caches.match("/");
        });
      })
  );
});
