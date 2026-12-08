// Service Worker をビルド時に生成する（ビルドごとにキャッシュの版を変え、base パスを埋め込む）。
// 方針：ページはネットワーク優先で、取得できたものを保存する（一度開いた講義はオフラインで読める）。
// ハッシュ付きの静的ファイル（/_astro/）はキャッシュ優先。Supabase など外部への通信は扱わない。

const VERSION = process.env.GITHUB_SHA?.slice(0, 12) || String(Date.now());

export function GET() {
  const base = import.meta.env.BASE_URL.replace(/\/$/, '');
  const code = `// ATHENA service worker（自動生成）
const VERSION = ${JSON.stringify(VERSION)};
const BASE = ${JSON.stringify(base)};
const PAGES = 'athena-pages-' + VERSION;
const ASSETS = 'athena-assets-' + VERSION;
const PRECACHE = [BASE + '/', BASE + '/offline/', BASE + '/roadmap/', BASE + '/library/', BASE + '/account/', BASE + '/practice/', BASE + '/stats/', BASE + '/menu/'];

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(PAGES).then((c) => c.addAll(PRECACHE)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k.startsWith('athena-') && !k.endsWith(VERSION)).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin || !url.pathname.startsWith(BASE + '/')) return;

  if (req.mode === 'navigate') {
    event.respondWith(
      fetch(req)
        .then((res) => {
          if (res.ok) {
            const copy = res.clone();
            caches.open(PAGES).then((c) => c.put(req, copy));
          }
          return res;
        })
        .catch(async () => (await caches.match(req, { ignoreSearch: true })) || (await caches.match(BASE + '/offline/')))
    );
    return;
  }

  if (url.pathname.startsWith(BASE + '/_astro/')) {
    event.respondWith(
      caches.match(req).then((hit) => hit || fetch(req).then((res) => {
        if (res.ok) {
          const copy = res.clone();
          caches.open(ASSETS).then((c) => c.put(req, copy));
        }
        return res;
      }))
    );
    return;
  }

  event.respondWith(
    caches.match(req).then((hit) => {
      const net = fetch(req).then((res) => {
        if (res.ok) {
          const copy = res.clone();
          caches.open(ASSETS).then((c) => c.put(req, copy));
        }
        return res;
      }).catch(() => hit);
      return hit || net;
    })
  );
});
`;
  return new Response(code, { headers: { 'Content-Type': 'text/javascript; charset=utf-8' } });
}
