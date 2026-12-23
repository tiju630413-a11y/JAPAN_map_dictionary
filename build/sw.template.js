// ちず ずかん: いちど みた ページと えを この ブラウザに のこし、でんぱが なくても ひらけるように する
const V = '__V__';
const CORE = ['./', 'index.html', 'img/app.webmanifest', 'img/icon-192.png', 'img/icon-512.png', 'img/icon.webp'];
// こっきの え（あとから まとめて のこす。とちゅうで とまっても ページは ひらける）
const FLAGS = __FLAGS__;
self.addEventListener('install', e => {
  e.waitUntil(caches.open(V).then(c => c.addAll(CORE).then(() => { c.addAll(FLAGS).catch(() => {}); })).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith('cz-') && k !== V).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
const put = (req, res) => { const c = res.clone(); caches.open(V).then(ca => ca.put(req, c)).catch(() => {}); return res; };
self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.method !== 'GET') return;
  const u = new URL(r.url);
  const same = u.origin === self.location.origin;
  const font = u.hostname === 'fonts.googleapis.com' || u.hostname === 'fonts.gstatic.com';
  if (!same && !font) return;
  // ページ本体は新しいものを先に取りに行き、だめなら のこした ものを出す
  if (same && (r.mode === 'navigate' || u.pathname.endsWith('/') || u.pathname.endsWith('.html'))) {
    e.respondWith(fetch(r).then(res => res.ok ? put(r, res) : res).catch(() => caches.match(r).then(m => m || caches.match('index.html'))));
    return;
  }
  // え・フォントは のこした ものを先に出す
  e.respondWith(caches.match(r).then(m => m || fetch(r).then(res => (res.ok || res.type === 'opaque') ? put(r, res) : res)));
});
