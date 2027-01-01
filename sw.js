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
 "src/crab.js": "64a69d6c87",
 "src/data.js": "c3372a04f8",
 "src/demo.js": "70d0788e47",
 "src/fx.js": "f9077e5ee9",
 "src/install.js": "a72f2238a6",
 "src/levels.js": "9af71a695a",
 "src/main.js": "8f07bd27c7",
 "src/pics.js": "24c4591c5f",
 "src/pix.js": "3f854b7389",
 "src/render.js": "01d334bac0",
 "src/rules.js": "750c749ebc",
 "src/save.js": "e5388b61f0",
 "src/sim.js": "a4cd35d67d",
 "src/standin.js": "5a74281ddf",
 "src/ui.js": "f73d8bca00",
 "assets/font/display.woff2": "639d95696d",
 "assets/font/text-600.woff2": "5b8c5c1801",
 "assets/font/text-800.woff2": "44034d26aa",
 "app/icon-180.png": "e315c04e12",
 "app/icon-192.png": "7de50040c8",
 "app/icon-512.png": "e3f19c6831",
 "app/mask-512.png": "ac7a2cca78",
 "assets/crab/big.webp": "e0398a859f",
 "assets/crab/cheer.webp": "cad4db8486",
 "assets/crab/claw-arm.webp": "223b03e394",
 "assets/crab/claw-open.webp": "f448b93bf5",
 "assets/crab/claw-shut.webp": "9007170e87",
 "assets/crab/crab.json": "34602996a5",
 "assets/crab/idle.webp": "79e10ca951",
 "assets/crab/pinch.webp": "272258d051",
 "assets/crab/wave.webp": "d9dd0610c2",
 "assets/crab/worry.webp": "c07da354e6",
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
 "assets/ui/lock.webp": "cb71fe3ee1",
 "assets/ui/logo.webp": "70b78ffb92",
 "assets/ui/medal-done.webp": "6f364c82ce",
 "assets/ui/medal-locked.webp": "00df2ce1f4",
 "assets/ui/medal-open.webp": "856e52478c",
 "assets/ui/paper.webp": "cc062943b1",
 "assets/ui/plate.webp": "fa443655ef",
 "assets/ui/porthole.webp": "e0cd54b008",
 "assets/ui/sign.webp": "428a320512",
 "assets/ui/slats.webp": "f11089b321",
 "assets/ui/slot.webp": "63b61924ac",
 "assets/ui/stamp.webp": "911ae7c996",
 "assets/ui/star-off.webp": "6278620015",
 "assets/ui/star-on.webp": "ada1da75bd",
 "assets/ui/tool-pinch.webp": "bfd9f9a81f",
 "assets/ui/tool-swap.webp": "82ad295420",
 "assets/ui/tool-tilt.webp": "3bddf5f06f",
 "assets/ui/wheel.webp": "44740fe60c",
 "assets/vault/bar.webp": "dd93650745",
 "assets/vault/coin.webp": "b4bfe1d7bf",
 "assets/vault/frame-beach.webp": "60819c8b39",
 "assets/vault/frame-deepsea.webp": "3daf1afc98",
 "assets/vault/frame-desert.webp": "2eb30ab74a",
 "assets/vault/frame-harbour.webp": "e29e47c853",
 "assets/vault/frame-moon.webp": "567f7a71e3",
 "assets/vault/frames.json": "e895c9bef9",
 "assets/vault/gem.webp": "60cf5f3f27",
 "assets/vault/key.webp": "3b7541b9ab",
 "assets/vault/pearl.webp": "f6e0d9a432",
 "assets/vault/shell.webp": "6ef875aa71",
 "assets/worlds/beach.webp": "e54a946dfd",
 "assets/worlds/deepsea.webp": "19a4433f8b",
 "assets/worlds/desert.webp": "9b628d0eb3",
 "assets/worlds/harbour.webp": "6b66853c2f",
 "assets/worlds/moon.webp": "9b07022509"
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
