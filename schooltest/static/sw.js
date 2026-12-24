/* SchoolTest 1.7 — офлайн-кэш интерфейса. Данные и ответы (/api/*) всегда идут на сервер школы и не кэшируются. */
var CACHE = "schooltest-ui-v2.0.0";
var SHELL = ["/", "/teacher", "/common.css", "/questions.css", "/app.css", "/student.css", "/ios.css", "/ui.css", "/ui.js", "/app_refs.js", "/app_catalog.js", "/app_quick.js", "/i18n.js", "/tour.js", "/qr.js", "/exam.css", "/common.js", "/questions.js", "/icons_data.js", "/icons.js", "/exam_blank.js", "/exam_sheet.js",
  "/icon.svg", "/icon-192.png", "/icon-512.png", "/apple-touch-icon.png"];
self.addEventListener("install", function (e) {
  e.waitUntil(caches.open(CACHE).then(function (c) {
    return Promise.all(SHELL.map(function (u) { return c.add(u).catch(function () { }); }));
  }).then(function () { return self.skipWaiting(); }));
});
self.addEventListener("activate", function (e) {
  e.waitUntil(caches.keys().then(function (ks) {
    return Promise.all(ks.filter(function (k) { return k.indexOf("schooltest-ui-") === 0 && k !== CACHE; }).map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});
self.addEventListener("fetch", function (e) {
  var req = e.request, url = new URL(req.url);
  if (req.method !== "GET" || url.origin !== location.origin) return;
  if (url.pathname.indexOf("/api/") === 0 || url.pathname.indexOf("/blitz") === 0 || url.pathname.indexOf("/media") === 0) return;
  e.respondWith(fetch(req).then(function (r) {
    if (r && r.ok && r.type === "basic") { var copy = r.clone(); caches.open(CACHE).then(function (c) { c.put(req, copy); }); }
    return r;
  }).catch(function () {
    return caches.match(req).then(function (m) { return m || caches.match(url.pathname.indexOf("/teacher") === 0 ? "/teacher" : "/"); });
  }));
});
