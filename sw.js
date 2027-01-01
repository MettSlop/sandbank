// Keeps the whole game on the phone, so it plays without a connection.
// The list below comes from tools/filelist.mjs. Any change in it is a new version: phones fetch only the files that differ, then switch over in one go.
/*<files>*/ const FILES = {
 "css/base.css": "c60c815929",
 "css/play.css": "0c380d1911",
 "css/screens.css": "7701f66090",
 "index.html": "b7efbec7cf",
 "manifest.webmanifest": "7243e6c86a",
 "src/crab.js": "af3c641910",
 "src/data.js": "9e898ebe16",
 "src/demo.js": "1b44b8e1d3",
 "src/fx.js": "2f3aff3276",
 "src/levels.js": "319c841ac5",
 "src/main.js": "05f63acdd9",
 "src/render.js": "7e427d9986",
 "src/rules.js": "09274fce11",
 "src/save.js": "e5388b61f0",
 "src/sim.js": "2bf50a7d66",
 "src/standin.js": "3792319999",
 "src/ui.js": "a81418c8ef",
 "assets/font/display.woff2": "639d95696d",
 "assets/font/text-600.woff2": "5b8c5c1801",
 "assets/font/text-800.woff2": "44034d26aa",
 "assets/ui/bar.webp": "7026cf7cc4",
 "assets/ui/bell.webp": "d729680781",
 "assets/ui/book.webp": "1fa9540dc7",
 "assets/ui/btn-coral.webp": "a1f7abaa31",
 "assets/ui/btn-cream.webp": "440b937b37",
 "assets/ui/btn-sea.webp": "219bcc9813",
 "assets/ui/chain.webp": "250196a8e4",
 "assets/ui/knob.webp": "e05d4deb72",
 "assets/ui/paper.webp": "cc062943b1",
 "assets/ui/plate.webp": "fa443655ef",
 "assets/ui/porthole.webp": "e0cd54b008",
 "assets/ui/slats.webp": "f11089b321",
 "assets/ui/slot.webp": "63b61924ac",
 "assets/ui/stamp.webp": "911ae7c996",
 "assets/ui/wheel.webp": "44740fe60c"
}; /*</files>*/
const NAME = 'sandbank-', key = f => `${f}?${FILES[f]}`, url = f => new URL(f, registration.scope).href, nap = ms => new Promise(r => setTimeout(r, ms));
let id = 5381; for (const ch of JSON.stringify(FILES)) id = (id * 33 ^ ch.charCodeAt(0)) >>> 0;
const CACHE = NAME + id.toString(36);

// Store whatever isn't stored yet. Returns how many are still missing because of the connection; a file the server doesn't have is not worth waiting for.
async function fill() {
  const c = await caches.open(CACHE), have = new Set((await c.keys()).map(r => r.url)), todo = Object.keys(FILES).filter(f => !have.has(url(key(f)))); let left = 0;
  const one = async f => {
    const old = await caches.match(url(key(f))); if (old) return c.put(url(key(f)), old); // same file in the version before
    for (let n = 0; n < 3; n++) { try { const r = await fetch(url(f), { cache: 'no-cache' }); if (r.ok) return await c.put(url(key(f)), r); if (r.status === 404) return; } catch {} await nap(400 * (n + 1)); }
    left++;
  };
  await Promise.all([0, 1, 2, 3].map(async () => { while (todo.length) await one(todo.shift()); })); return left;
}
let filling; const top = () => filling ??= fill().finally(() => filling = null);

addEventListener('install', e => e.waitUntil(top().then(async left => {
  if (left && (await caches.keys()).some(k => k.startsWith(NAME) && k !== CACHE)) throw Error('connection lost'); // keep the complete old version, try again next time
  await skipWaiting();
})));
addEventListener('activate', e => e.waitUntil((async () => { for (const k of await caches.keys()) if (k.startsWith(NAME) && k !== CACHE) await caches.delete(k); await clients.claim(); })()));
addEventListener('message', e => { if (e.data === 'fill') e.waitUntil(top().then(left => e.source.postMessage({ offline: !left }))); });
addEventListener('fetch', e => {
  const u = new URL(e.request.url); if (e.request.method !== 'GET' || !u.href.startsWith(registration.scope)) return;
  const f = decodeURIComponent(u.pathname.slice(new URL(registration.scope).pathname.length)) || 'index.html'; if (!FILES[f]) return;
  e.respondWith(caches.open(CACHE).then(async c => {
    const r = await c.match(url(key(f))); if (r) return r; const n = await fetch(e.request); if (n.status === 200) e.waitUntil(c.put(url(key(f)), n.clone())); return n;
  }));
});
