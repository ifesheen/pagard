// App shell and data are cached for offline use.
const VERSION = "pagard-v53";
const SHELL = [
  "./", "index.html", "styles.css?v=53", "js/app.js?v=53", "js/i18n.js?v=53", "js/jalali.js", "js/occasions.js?v=53",
  "manifest.webmanifest", "icons/favicon.svg", "icons/apple-touch-icon.png",
  "icons/pagard-mark.svg", "icons/pagard-mark-light.svg",
  "icons/pagard-logo-fa.svg", "icons/pagard-logo-fa-light.svg",
  "icons/pagard-logo-en.svg", "icons/pagard-logo-en-light.svg",
  "fonts/estedad-arabic-wght-normal.woff2", "fonts/estedad-latin-wght-normal.woff2", "fonts/estedad-latin-ext-wght-normal.woff2",
  "data/app-data.json", "media/map-tehran.jpg",
  "media/tmoca.jpg", "media/artists-house.jpg", "media/niavaran.jpg", "media/area-karimkhan.jpg",
];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(VERSION).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys()
    .then((keys) => Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

// Network first for everything, so a new release or new listings show up on the next open;
// the cache only answers when the network fails (offline, filtered connection).
self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (url.origin !== location.origin || e.request.method !== "GET") return;
  e.respondWith(fetch(e.request).then((res) => {
    if (res.ok) {
      const copy = res.clone();
      caches.open(VERSION).then((c) => c.put(e.request, copy));
    }
    return res;
  }).catch(() => caches.match(e.request, { ignoreSearch: true })));
});
