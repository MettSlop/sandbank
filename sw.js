// Keeps the whole game on the phone, so it plays without a connection.
// The list below comes from tools/filelist.mjs. Any change in it is a new version: phones fetch only the files that differ, then switch over in one go.
/*<files>*/ const FILES = {
 "css/base.css": "aac13a5988",
 "css/install.css": "e47ebe32e2",
 "css/play.css": "29888e6030",
 "css/screens.css": "f359759a72",
 "index.html": "a0685dfe93",
 "manifest.webmanifest": "f2a5e4ad3b",
 "src/belt.js": "06a9517464",
 "src/crab.js": "af3c641910",
 "src/data.js": "c3372a04f8",
 "src/demo.js": "70d0788e47",
 "src/fx.js": "f9077e5ee9",
 "src/install.js": "a72f2238a6",
 "src/levels.js": "7661209b6c",
 "src/main.js": "880b558144",
 "src/pics.js": "24c4591c5f",
 "src/pix.js": "3f854b7389",
 "src/render.js": "c2db7efc83",
 "src/rules.js": "0c087fbfdc",
 "src/save.js": "e5388b61f0",
 "src/sim.js": "c4f422a58a",
 "src/standin.js": "5a74281ddf",
 "src/ui.js": "c45bb9ced4",
 "assets/font/display.woff2": "639d95696d",
 "assets/font/text-600.woff2": "5b8c5c1801",
 "assets/font/text-800.woff2": "44034d26aa",
 "app/icon-180.png": "ac4fbc4ade",
 "app/icon-192.png": "4af52ca5ec",
 "app/icon-512.png": "0882b91e2e",
 "app/mask-512.png": "b0ce0b18c6",
 "assets/crab/big.webp": "539e245a6d",
 "assets/crab/crab.json": "3150516be3",
 "assets/crab/idle.webp": "79e10ca951",
 "assets/pics/beach.json": "b3ddd19f12",
 "assets/pics/deepsea.json": "773af834b7",
 "assets/pics/desert.json": "408a6b5754",
 "assets/pics/harbour.json": "a449ff1cd3",
 "assets/pics/moon.json": "f1da448e91",
 "assets/ui/bar.webp": "7026cf7cc4",
 "assets/ui/bell.webp": "d729680781",
 "assets/ui/belt-rail.webp": "10b56d8990",
 "assets/ui/belt-wheel.webp": "eb306ce0ba",
 "assets/ui/belt.webp": "c3d14d56e8",
 "assets/ui/book.webp": "1fa9540dc7",
 "assets/ui/btn-coral.webp": "a1f7abaa31",
 "assets/ui/btn-cream.webp": "440b937b37",
 "assets/ui/btn-sea.webp": "219bcc9813",
 "assets/ui/bucket-back.webp": "7c21a22ff4",
 "assets/ui/bucket-chain.webp": "3ce0067369",
 "assets/ui/bucket-lid.webp": "5895afd95a",
 "assets/ui/bucket-tint.webp": "c1acb1ac30",
 "assets/ui/bucket.json": "41e27df145",
 "assets/ui/bucket.webp": "ddc240358b",
 "assets/ui/chain.webp": "250196a8e4",
 "assets/ui/counter.webp": "f06c24b4d5",
 "assets/ui/cover.webp": "b0413aa696",
 "assets/ui/knob.webp": "e05d4deb72",
 "assets/ui/lock.webp": "df8d2cdcb8",
 "assets/ui/logo.webp": "d685b9a0c1",
 "assets/ui/medal-done.webp": "83ee277bf7",
 "assets/ui/medal-locked.webp": "89a72cffe0",
 "assets/ui/medal-open.webp": "75e0f404dd",
 "assets/ui/paper.webp": "cc062943b1",
 "assets/ui/plate.webp": "fa443655ef",
 "assets/ui/porthole.webp": "e0cd54b008",
 "assets/ui/sign.webp": "428a320512",
 "assets/ui/slats.webp": "f11089b321",
 "assets/ui/slot.webp": "63b61924ac",
 "assets/ui/stamp.webp": "911ae7c996",
 "assets/ui/star-off.webp": "34c5bcffdb",
 "assets/ui/star-on.webp": "fa5a408be6",
 "assets/ui/tool-pinch.webp": "f4e65e4415",
 "assets/ui/tool-swap.webp": "4e89c19f7f",
 "assets/ui/tool-tilt.webp": "7392efa4ca",
 "assets/ui/wheel.webp": "44740fe60c",
 "assets/vault/bar.webp": "2b9efd5e12",
 "assets/vault/coin.webp": "a25a0e08a1",
 "assets/vault/frame-beach.webp": "7a0737a276",
 "assets/vault/frames.json": "e895c9bef9",
 "assets/vault/gem.webp": "8caf5b70f9",
 "assets/vault/key.webp": "6b9568ece5",
 "assets/vault/pearl.webp": "deb8a23f4f",
 "assets/vault/shell.webp": "4e4d398410",
 "assets/worlds/beach.webp": "e54a946dfd",
 "assets/worlds/deepsea.webp": "72755c06f8",
 "assets/worlds/desert.webp": "b6d7dbdc23",
 "assets/worlds/harbour.webp": "e64232cb63",
 "assets/worlds/moon.webp": "4a8cf721d5"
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
