// The bank's furniture: every screen, the HUD and where things stand. main.js tells it what to show.
import { WORLDS, TOOLS, SILT } from './data.js';
import { save } from './save.js';

const $ = (s, el = document) => el.querySelector(s), $$ = (s, el = document) => [...el.querySelectorAll(s)];
const clamp = (v, a, b) => Math.max(a, Math.min(b, v)), fmt = n => Math.round(n).toLocaleString('en-US');
const ART = 'assets/', PER = 12, TOTAL = WORLDS.length * PER;
const pic = (path, cls = '', more = '') => `<img class="${cls}" src="${ART}${path}.webp" alt="" draggable="false" ${more}>`;
const btn = (text, act, cls = '', sub = '') => `<button class="enamel ${cls}" data-do="${act}"><span>${text}</span>${sub ? `<small>${sub}</small>` : ''}</button>`;
const ICON = { pause: 'M8.5 5v14M15.5 5v14', back: 'M14.5 5l-7 7 7 7', again: 'M19 12a7 7 0 1 1-2.2-5.1M17.5 3v4.5H13', book: 'M12 6.5C9.5 5 6.5 5 4 6v12.5c2.5-1 5.5-1 8 .5 2.5-1.5 5.5-1.5 8-.5V6c-2.5-1-5.5-1-8 .5zV19' };
const knob = (icon, act, label, cls = '') => `<button class="knob ${cls}" data-do="${act}" aria-label="${label}" title="${label}"><svg viewBox="0 0 24 24"><path d="${ICON[icon]}"/></svg></button>`;
const stars = n => `<span class="stars">${[0, 1, 2].map(i => pic('ui/star-' + (i < n ? 'on' : 'off'))).join('')}</span>`;
const where = i => ({ w: Math.floor(i / PER), n: i % PER + 1 });
const short = n => n < 1000 ? String(Math.ceil(n)) : (Math.ceil(n / 100) / 10) + 'k';
const pick = (list, seed) => list[Math.abs(seed | 0) % list.length];
const SILTY = ['#5b6168', '#8b929b', '#c3c9d1'];

// ---- pictures ----
// One that isn't there gets a stand-in, whoever asked for it.
const standin = src => import('./standin.js').then(m => m.standin(src));
document.addEventListener('error', async e => {
  const im = e.target, src = im.tagName === 'IMG' && im.getAttribute('src'); if (!src || !src.startsWith(ART)) return;
  const s = await standin(src); if (im.getAttribute('src') !== src) return; if (s) im.src = s; else im.classList.add('missing');
}, true);
const load = src => new Promise(ok => { const im = new Image(); im.onload = () => ok(im); im.onerror = async () => { im.onerror = () => ok(null); const s = await standin(src); if (s) im.src = s; else ok(null); }; im.src = src; });
const photo = {}; // small copies of the world pictures, so the big ones don't all stay in memory
const small = w => photo[w] ??= load(`${ART}worlds/${WORLDS[w].id}.webp`).then(im => { const c = document.createElement('canvas'); c.width = c.height = 900; const x = c.getContext('2d'); x.imageSmoothingQuality = 'high'; if (im) x.drawImage(im, 0, 0, 900, 900); return c; });
// Fills every <canvas data-world> in el. data-crop = x,y,width (0..1) of the square picture.
function develop(el) {
  for (const c of $$('canvas[data-world]', el)) small(+c.dataset.world).then(s => {
    const [x, y, w] = c.dataset.crop.split(',').map(Number), h = w * c.height / c.width, g = c.getContext('2d'); g.imageSmoothingQuality = 'high';
    g.drawImage(s, x * 900, Math.min(y, 1 - h) * 900, w * 900, h * 900, 0, 0, c.width, c.height); c.classList.add('on');
  });
}
// A little heap of real-looking sand as a data URL. colors = [dark, main, light] or several of those side by side.
const heaps = {};
function heap(colors) {
  const key = colors.flat().join(); if (heaps[key]) return heaps[key]; const W = 96, H = 72, c = document.createElement('canvas'), g = c.getContext('2d'), sets = Array.isArray(colors[0]) ? colors : [colors]; c.width = W; c.height = H;
  for (let i = 0; i < 6000; i++) {
    const x = Math.random() * W, top = 8 + 58 * (Math.abs(x - W / 2) / (W / 2)) ** 1.6, y = top + Math.random() * (H - top); if (top > H - 6) continue;
    const s = sets[clamp(Math.floor((x + (Math.random() - .5) * 9) / W * sets.length), 0, sets.length - 1)], k = (y - top) / (H - top) + (x / W - .35) * .6 + (Math.random() - .5) * .7;
    g.fillStyle = k < .14 ? s[2] : k < .74 ? s[1] : s[0]; g.beginPath(); g.arc(x, Math.min(y, H - 2), 1.5, 0, 7); g.fill();
  }
  return heaps[key] = c.toDataURL();
}
for (const [name, n, size] of [['--worn', 620, 4], ['--worn2', 420, 1.6]]) { // blotchy ink for the rubber stamps
  const c = document.createElement('canvas'), g = c.getContext('2d'); c.width = c.height = 160; g.fillRect(0, 0, 160, 160); g.globalCompositeOperation = 'destination-out';
  for (let i = 0; i < n; i++) { g.globalAlpha = Math.random() * .8; g.beginPath(); g.arc(Math.random() * 160, Math.random() * 160, Math.random() ** 3 * size + .4, 0, 7); g.fill(); }
  document.documentElement.style.setProperty(name, `url(${c.toDataURL()})`);
}
const postmark = (top, bottom, got, of) => `<svg class="postmark" viewBox="0 0 120 120" aria-label="${got} of ${of} stars"><path id="arcT" d="M17.5 60a42.5 42.5 0 0 1 85 0" fill="none"/><path id="arcB" d="M10 60a50 50 0 0 0 100 0" fill="none"/><g fill="none" stroke="currentColor"><circle cx="60" cy="60" r="56" stroke-width="3"/><circle cx="60" cy="60" r="35" stroke-width="2"/></g>
  <g fill="currentColor" text-anchor="middle"><text class="ring"><textPath href="#arcT" startOffset="50%">${top}</textPath></text><text class="ring"><textPath href="#arcB" startOffset="50%">${bottom}</textPath></text><text y="64" x="60" class="big">${got}</text><text y="79" x="60" class="of">of ${of} stars</text></g></svg>`;
const BUCKET = '<svg viewBox="0 0 64 64"><path d="M12 24Q32-8 52 24" fill="none" stroke="#8a5a16" stroke-width="4"/><path d="M14 23Q22 9 32 11t18 12z" fill="#ffc63a"/><path d="M20 19q5-5 11-4M38 16l4 3" stroke="#fff0b0" stroke-width="2.5" stroke-linecap="round" fill="none"/><path d="M9 22h46l-6 36q-17 6-34 0z" fill="#F2644B"/><path d="M9 22h46l-1.3 8H10.3z" fill="#c9442f"/><path d="M16 34l3 20" stroke="#ff9a7c" stroke-width="4" stroke-linecap="round"/></svg>';

export class UI {
  constructor(handlers) {
    this.h = handlers; this.screen = ''; this.levels = []; this.frames = { size: [1240, 1800], inside: [50, 58, 1140, 1596], ledge: 8 }; this.crabK = 1.2; this.nightWorld = null;
    import('./levels.js').then(m => this.levels = m.LEVELS).catch(() => {});
    const json = (f, use) => fetch(ART + f).then(r => r.ok ? r.json() : null).then(j => { if (j) { use(j); dispatchEvent(new Event('resize')); } }).catch(() => {});
    json('vault/frames.json', j => Object.assign(this.frames, j)); json('crab/crab.json', j => this.crabK = j.w / j.h);
    this.build(); this.offline();
    addEventListener('click', e => this.click(e)); addEventListener('keydown', e => this.key(e)); addEventListener('resize', () => this.layout()); this.layout();
  }

  // ---- furniture ----
  build() {
    const add = (html, to = document.body) => { to.insertAdjacentHTML('beforeend', html); return to.lastElementChild; };
    this.probe = add('<i style="position:fixed;visibility:hidden;padding:env(safe-area-inset-top,0px) env(safe-area-inset-right,0px) env(safe-area-inset-bottom,0px) env(safe-area-inset-left,0px)"></i>');
    $('#goals').classList.add('sign');
    $('#tools').innerHTML = Object.entries(TOOLS).map(([id, t]) => { const face = `${pic('ui/tool-' + id)}<span>${t.name}</span>`; return `<button class="tool" data-tool="${id}" data-do="tool:${id}" aria-label="${t.name}. ${t.text}"><i class="off">${face}</i><i class="full">${face}</i></button>`; }).join('');
    this.meter = add('<div id="score" aria-hidden="true"><i class="lamp"></i></div>', $('#stage')); this.digits = [];
    add('<div id="lean" aria-hidden="true"><svg viewBox="0 0 60 60"><path d="M40 8L14 30l26 22"/></svg><svg viewBox="0 0 60 60"><path d="M20 8l26 22-26 22"/></svg></div>', $('#stage'));
    add(knob('pause', 'pause', 'Pause', 'stop'));
    this.el = {}; for (const s of ['title', 'map', 'won', 'lost', 'pause', 'howto']) this.el[s] = add(`<section class="screen ${s}"></section>`);
    add('<div id="toast" class="paper" role="status"></div>'); add('<div id="note" class="paper" role="status">Ready to play offline</div>'); add('<div id="shutter"><div class="plate"></div></div>');
  }
  world(w) { // crossfade to another place
    if (this.place === w) return; this.place = w; const box = $('#world'), im = new Image(); im.alt = '';
    im.onload = () => { if (this.place !== w) return im.remove(); (im.decode?.() ?? Promise.resolve()).catch(() => {}).then(() => { if (this.place !== w) return im.remove(); im.className = 'on'; for (const o of $$('img', box)) if (o !== im) setTimeout(() => o.remove(), 800); }); };
    im.src = `${ART}worlds/${WORLDS[w].id}.webp`; box.append(im);
  }
  // Says so, once, when sw.js has stored the whole game. A new version takes over by itself while the title is showing.
  offline() {
    const sw = navigator.serviceWorker; if (!sw) return; const had = !!sw.controller, ask = () => sw.controller?.postMessage('fill'); let fresh = false;
    sw.addEventListener('message', e => { if (e.data?.offline && !save.seen('offline')) { this.stored = true; this.note(); } });
    sw.addEventListener('controllerchange', () => { if (had && !fresh) { fresh = true; if (this.screen === 'title') location.reload(); else this.renew = true; } else ask(); });
    sw.startMessages?.(); ask(); addEventListener('online', ask); if (matchMedia('(display-mode: standalone)').matches) navigator.storage?.persist?.();
  }
  note() { if (!this.stored || !['title', 'map'].includes(this.screen)) return; this.stored = false; save.mark('offline'); const n = $('#note'); setTimeout(() => n.classList.add('on'), 700); setTimeout(() => n.classList.remove('on'), 5200); }

  // ---- input ----
  click(e) {
    const b = e.target.closest?.('[data-do]'); if (!b || this.busy) return; const [act, arg] = b.dataset.do.split(':'), h = this.h, next = save.next % TOTAL;
    ({
      tool: () => h.tool(arg), pause: () => h.pause(), resume: () => h.resume(), home: () => h.home(),
      play: () => this.start(+arg), open: () => save.seen('how') ? this.start(next) : this.howto(() => this.start(next)),
      night: () => this.shut(this.sign(-1, this.nightWorld), () => h.endless(this.nightWorld)),
      retry: () => this.shut(null, () => h.retry()), next: () => this.shut(this.sign((this.game?.index ?? 0) + 1), () => h.next()),
      second: () => { this.el.lost.classList.add('torn'); this.busy = true; setTimeout(() => { this.busy = false; h.second(); }, 620); },
      map: () => this.screen === 'title' ? h.map() : this.shut(null, () => h.map()), howto: () => this.howto(), shut: () => this.closeHow(),
      leaf: () => this.turn(+arg), dial: () => this.dial(+arg), nope: () => this.toast(pick(['The ink on that one is still wet.', 'One at a time, please. There is a queue.', 'Not yet. Even sand needs to settle.'], +arg)),
    })[act]?.();
  }
  key(e) {
    const s = this.screen;
    if (e.key === 'Escape') { if (this.busy) return; if (s === 'howto') this.closeHow(); else if (s === 'pause') this.h.resume(); else if (s === 'map') this.h.home(); else return; e.stopImmediatePropagation(); }
    else if (s === 'map' && /^Arrow(Left|Right)$/.test(e.key)) this.turn(clamp(this.leafNow + (e.key === 'ArrowLeft' ? -1 : 1), 0, WORLDS.length));
  }
  start(i) { this.shut(this.sign(i), () => this.h.play(i)); }
  sign(i, world) { // what the shutter says
    if (i < 0) return `<i>${WORLDS[world].name}</i><b>Night deposit</b>${save.nightBest(world) ? `<span>Best ${fmt(save.nightBest(world))}</span>` : ''}`;
    const { w, n } = where(Math.min(i, TOTAL - 1)), t = this.levels[i]?.title; return `<i>${WORLDS[w].name}</i><b>No. ${n}</b>${t ? `<span>${t}</span>` : ''}`;
  }
  // Roller shutter down, change everything behind it, up again
  shut(sign, fn) {
    if (this.busy) return; this.busy = true; const s = $('#shutter'), p = $('.plate', s); p.hidden = !sign; p.innerHTML = sign || ''; s.className = ''; void s.offsetWidth; s.classList.add('down');
    setTimeout(() => { try { fn(); } finally { setTimeout(() => { s.className = 'up'; this.busy = false; }, sign ? 620 : 120); } }, 450);
  }

  // ---- screens ----
  show(name, data) {
    const was = this.screen, B = document.body; if (data?.goals) this.game = data; this.screen = B.dataset.screen = name;
    if (name === 'title' && this.renew) return location.reload();
    if (name !== 'howto') B.classList.toggle('ingame', ['play', 'won', 'lost', 'pause'].includes(name));
    if (was === 'howto') this.stopDemo(); $('#toast').classList.remove('on');
    for (const [k, el] of Object.entries(this.el)) {
      if (k === name) { this['draw_' + k](el, data); el.classList.remove('off', 'torn', 'on'); void el.offsetWidth; el.classList.add('on'); }
      else if (el.classList.contains('on')) { el.classList.replace('on', 'off'); setTimeout(() => el.classList.remove('off'), 450); }
    }
    if (name === 'play' && this.game) { const w = this.game.level.world, f = `${ART}vault/frame-${WORLDS[w].id}.webp`, im = $('#frame'); this.world(w); if (this.frame !== f) { im.classList.remove('missing'); im.src = this.frame = f; } this.layout(); this.hud(this.game); }
    if (name === 'play' && data?.level?.tip && this.tipped !== data) { this.tipped = data; setTimeout(() => this.screen === 'play' && this.game === data && this.toast(data.level.tip, 2600), was === 'pause' ? 300 : 1300); }
    this.note();
  }

  draw_title(el) {
    const i = save.next, fresh = !save.count, { w, n } = where(Math.min(i, TOTAL - 1)); this.world(fresh ? 0 : where(save.last).w);
    el.innerHTML = `<h1 class="logo" aria-label="Sandbank">${pic('ui/logo')}<span>Sand<br>bank</span></h1>${pic('crab/big', 'big')}
      <div class="desk"><div class="top"><button class="book" data-do="map" aria-label="Savings book: all levels">${pic('ui/book')}<span>Savings<br>book</span></button><button class="bell" data-do="howto" aria-label="How it works">${pic('ui/bell')}<span class="tent paper">How it works</span></button></div>
      <div class="front">${fresh ? btn('Open an account', 'open', 'main') : i >= TOTAL ? btn('Open the book', 'map', 'main', 'All sixty paid in') : btn('Continue', 'open', 'main', `${WORLDS[w].name}, no. ${n}`)}<p>${pick(['Deposits in sand. Withdrawals at high tide.', 'Established this morning.', 'Your sand is safe until the tide says otherwise.'], new Date().getDate())}</p></div></div>`;
  }

  draw_map(el) {
    const fresh = this.fresh ?? -1, next = save.next, night = WORLDS.length, name = W => W.id === 'deepsea' ? 'DEEP SEA' : W.id.toUpperCase(); this.fresh = null; this.nightWorld ??= where(save.last).w;
    const coin = i => { const { n } = where(i), s = save.done(i) ? 'done' : save.open(i) ? 'open' : 'locked'; return `<button class="coin ${s} ${i === next ? 'next' : ''} ${i === fresh ? 'fresh' : ''}" data-do="${s === 'locked' ? 'nope:' + n : 'play:' + i}" aria-label="Level ${n}${s === 'done' ? `, ${save.stars(i)} stars` : s === 'locked' ? ', locked' : ''}">${pic('ui/medal-' + s)}<b>${n}</b>${s === 'done' ? stars(save.stars(i)) : ''}</button>`; };
    const book = (W, w) => {
      const ids = Array.from({ length: PER }, (_, k) => w * PER + k), got = ids.reduce((a, i) => a + save.stars(i), 0);
      return `<article class="leaf" data-leaf="${w}"><div class="cover"><div class="page paper left"><div class="arch"><canvas data-world="${w}" width="760" height="640" data-crop="0,.14,1"></canvas></div><header><small>Branch no. ${w + 1}</small><h2>${W.name}</h2><p>${W.line}</p></header>${got ? postmark(name(W), ids.every(save.done) ? 'PAID IN FULL' : 'DEPOSITED', got, PER * 3) : ''}</div>
        <div class="page paper right"><div class="coins"><svg viewBox="0 0 4 3" preserveAspectRatio="none"><path d="M.5 .5H3.5C3.98 .5 3.98 1.5 3.5 1.5H.5C.02 1.5 .02 2.5 .5 2.5H3.5"/></svg>${[0, 1, 2, 3, 7, 6, 5, 4, 8, 9, 10, 11].map(k => coin(ids[k])).join('')}</div></div></div></article>`;
    };
    const port = (W, w) => { const ok = save.open(w * PER); return `<button class="port ${ok ? '' : 'shut'}" style="--a:${w * 72}deg" data-do="${ok ? 'dial' : 'nope'}:${w}" aria-label="${W.name}"><canvas data-world="${w}" width="150" height="150" data-crop=".2,.22,.6"></canvas>${pic('ui/porthole', 'rim')}${ok ? '' : pic('ui/lock', 'lock')}</button>`; };
    el.innerHTML = `<nav>${knob('back', 'home', 'Back')}<div class="purse sign">${pic('ui/star-on')}<b>${save.total}</b><small>of ${TOTAL * 3}</small></div></nav>
      <div class="shelf">${WORLDS.map(book).join('')}<article class="leaf night" data-leaf="${night}"><div class="cover"><div class="page left"><div class="dial">${pic('ui/wheel', 'wheel')}${WORLDS.map(port).join('')}</div></div>
      <div class="page right"><header><small>Open around the clock</small><h2>Night deposit</h2><p>No goals, no closing time. Just bank until the vault is full.</p></header><div class="tally"><span class="nw"></span><b class="nb"></b></div>${btn('Start', 'night', 'main')}</div></div></article></div>
      <div class="tabs">${WORLDS.map((W, w) => `<button class="tab" data-do="leaf:${w}" aria-label="${W.name}"><canvas data-world="${w}" width="120" height="144" data-crop=".16,.16,.68"></canvas></button>`).join('')}<button class="tab moonlit" data-do="leaf:${night}" aria-label="Night deposit, endless"><svg viewBox="0 0 48 40"><path d="M24 20c-5-8-9-11-13-11a11 11 0 0 0 0 22c4 0 8-3 13-11s9-11 13-11a11 11 0 0 1 0 22c-4 0-8-3-13-11z"/></svg></button></div>`;
    develop(el); this.dial(this.nightWorld, true); const shelf = $('.shelf', el), at = this.leafNow = this.fromNight ? night : where(fresh >= 0 ? fresh : Math.min(next, TOTAL - 1)).w; this.fromNight = false;
    shelf.style.scrollBehavior = 'auto'; this.turn(at); this.slide(shelf); requestAnimationFrame(() => shelf.style.scrollBehavior = ''); shelf.onscroll = () => this.slide(shelf); this.world(at < night ? at : this.nightWorld);
  }
  turn(i) { const s = $('.shelf', this.el.map), l = s.children[i]; if (l) s.scrollLeft = l.offsetLeft + l.offsetWidth / 2 - s.clientWidth / 2; }
  slide(s) { // the books swing a little as they go past
    const mid = s.scrollLeft + s.clientWidth / 2; let at = 0, d = 1e9;
    [...s.children].forEach((l, i) => { const p = (l.offsetLeft + l.offsetWidth / 2 - mid) / l.offsetWidth; l.style.setProperty('--p', clamp(p, -1.5, 1.5).toFixed(3)); if (Math.abs(p) < d) { d = Math.abs(p); at = i; } });
    $$('.tab', this.el.map).forEach((t, i) => t.classList.toggle('on', i === at)); this.leafNow = at; clearTimeout(this.settle); this.settle = setTimeout(() => { if (this.screen === 'map') this.world(at < WORLDS.length ? at : this.nightWorld); }, 160);
  }
  dial(w, quiet) {
    const el = $('.night', this.el.map), from = this.turned ?? 0; let to = w * 72; while (to - from > 180) to -= 360; while (to - from < -180) to += 360; this.turned = to; this.nightWorld = w;
    $('.wheel', el).style.transform = `translate(-50%,-50%) rotate(${to}deg)`; $$('.port', el).forEach((p, i) => p.classList.toggle('on', i === w)); $('.nw', el).textContent = WORLDS[w].name; $('.nb', el).textContent = save.nightBest(w) ? 'Best ' + fmt(save.nightBest(w)) : 'No deposits yet'; if (!quiet) this.world(w);
  }

  draw_won(el, g) {
    const L = g.level, i = g.index ?? L.world * PER + L.n - 1; if (this.booked !== g) { this.booked = g; this.result = save.win(i, g.stars, g.score); if (this.result.first) this.fresh = i; }
    const r = this.result, full = L.n === PER && r.first, say = [[], ['Banked. Nobody saw the rest.', 'It all counts. Some of it twice.', 'The paperwork is in order. Just.'], ['Tidy work. Barely a grain on the floor.', 'The gulls are talking about you.', 'Very solid, for sand.'], ['Flawless. The manager needs a moment.', 'Not a grain out of place.', 'We are framing this receipt.']][g.stars] || ['Banked.'];
    el.innerHTML = `<div class="scrim"></div><div class="till">${pic('crab/big', 'big')}<div class="bar"></div><div class="mouth"><div class="receipt paper"><header><b>Sandbank</b><small>${WORLDS[L.world].name}, no. ${L.n}</small></header><h2>${L.title || 'Deposit'}</h2>
      <div class="seals">${[0, 1, 2].map(k => `<span>${pic('ui/star-off')}${k < g.stars ? pic('ui/star-on', 'seal', `style="--d:${1.05 + k * .24}s"`) : ''}</span>`).join('')}</div>
      <dl><dt>Pieces used</dt><dd>${g.used}</dd>${g.stars < 3 && L.par ? `<dt>For three stars</dt><dd>${L.par[0]}</dd>` : ''}<dt class="sum">Banked</dt><dd class="sum" data-count></dd></dl><p>${full ? `${WORLDS[L.world].name} is fully funded.` : pick(say, i + g.used)}</p><i class="code"></i><em class="ink paid">${r.record && !r.first ? 'New best' : 'Paid in'}</em>${pic('ui/stamp', 'stamper')}</div></div></div>
      <div class="row">${knob('book', 'map', 'All levels')}${i >= TOTAL - 1 ? btn('All levels', 'map', 'main') : btn('Next deposit', 'next', 'main')}${knob('again', 'retry', 'Play again')}</div>`;
    this.count($('[data-count]', el), g.score, 600, 900);
  }
  draw_lost(el, g) {
    const w = g.level.world, night = g.level.endless || g.index < 0, can = !g.rescued;
    if (night) { if (this.booked !== g || this.nightScore !== g.score) this.result = save.night(w, g.score); this.booked = g; this.nightScore = g.score; this.fromNight = true; this.nightWorld = w; }
    el.innerHTML = `<div class="scrim"></div><div class="letter"><div class="notice paper"><small>${WORLDS[w].name}</small><h2>${night ? 'Night vault full' : 'The vault is full'}</h2>${night ? `<dl><dt class="sum">Banked</dt><dd class="sum" data-count></dd><dt>Best night</dt><dd>${fmt(save.nightBest(w))}</dd></dl>` : `<p>${pick(['Dear customer, your sand no longer fits. Most banks would love this problem.', 'Dear customer, we are in it up to our eyes. Pinch has very tall eyes.', 'Dear customer, the lid will not close. We have tried sitting on it.'], g.used)}</p>`}<em class="ink over">${night && this.result.record ? 'New best' : 'Full'}</em></div>
      ${can ? `<button class="coupon paper" data-do="second"><span class="bucket">${BUCKET}</span><span><b>One bucket, on the house</b><small>Pinch scoops out the top third and you carry on.</small></span></button>` : ''}</div>
      <div class="row">${knob('book', 'map', 'All levels')}${can ? btn('Take the bucket', 'second', 'main') : btn('Try again', 'retry', 'main')}${can ? knob('again', 'retry', 'Try again') : '<i class="knob none"></i>'}</div>`;
    if (night) this.count($('[data-count]', el), g.score, 300, 800);
  }
  draw_pause(el) {
    const g = this.game, L = g.level, line = L.par && !L.endless ? `<div class="par">${stars(3)}<span>in ${L.par[0]} pieces. You have used ${g.used}.</span></div>` : '<p>Crab minutes.</p>';
    el.innerHTML = `<div class="scrim" data-do="resume"></div><div class="hang"><i class="chain"></i><i class="chain"></i><div class="plate"><small>${WORLDS[L.world].name}, ${L.endless ? 'night deposit' : 'no. ' + L.n}</small><h2>Back in<br>5 minutes</h2>${line}${btn('Carry on', 'resume', 'main')}<div class="two">${btn('Start over', 'retry', 'cream')}${btn('All levels', 'map', 'cream')}</div><button class="link" data-do="howto">How it works</button></div></div>`;
  }
  count(el, to, wait, ms) { el.textContent = '0'; const t0 = performance.now() + wait, f = t => { const k = clamp((t - t0) / ms, 0, 1); el.textContent = fmt(to * (1 - (1 - k) ** 3)); if (k < 1 && el.isConnected) requestAnimationFrame(f); }; requestAnimationFrame(f); }

  // ---- how it works: the real vault, very small, playing itself ----
  howto(then) { this.back = { screen: this.screen, then }; this.show('howto'); }
  closeHow() { save.mark('how'); const b = this.back; this.back = null; if (b?.then) b.then(); else this.show(b?.screen || 'title', this.game); }
  draw_howto(el) {
    el.innerHTML = `<div class="scrim" data-do="shut"></div><div class="leaflet paper"><h2>How it works</h2><div class="demo"><canvas></canvas>${pic('vault/frame-beach')}${pic('crab/claw-shut', 'hand')}</div><ol><li><b>Drag</b> a piece into the vault.</li><li>It <b>turns to sand</b> and runs.</li><li>One colour from <b>wall to wall</b>? Banked.</li></ol>${btn(this.back?.then ? 'Open the doors' : 'Got it', 'shut', 'main')}</div>`;
    this.stopDemo(); const me = this.demo = {}, steps = $$('li', el);
    import('./demo.js').then(m => { if (this.demo === me) me.end = m.demo($('.demo', el), this.frames, n => steps.forEach((s, i) => s.classList.toggle('on', i === n))); }).catch(e => console.warn(e));
  }
  stopDemo() { this.demo?.end?.(); this.demo = null; }

  // ---- while playing ----
  hud(g) {
    if (!g?.goals) return; const box = $('#goals');
    if (this.goalsFor !== g) { // a new level
      this.goalsFor = g; const sand = WORLDS[g.level.world].sand; this.had = g.goals.map(() => -1); this.charged = {}; this.scoreAt = g.score; this.scoreShown = -1;
      box.innerHTML = g.goals.map(o => {
        const c = o.kind !== 'sand' ? ['#8a5a16', '#e2ad4b', '#ffe7a6'] : o.color === SILT ? SILTY : o.color ? sand[o.color - 1] : sand.slice(0, 4), m = Array.isArray(c[0]) ? c[1] : c;
        return `<div class="goal ${o.kind}" style="--a:${m[2]};--b:${m[1]};--c:${m[0]}"><span class="ico">${o.kind === 'sand' ? `<img src="${heap(c)}" alt="">` : pic('vault/' + (o.type || 'coin'))}</span><b></b><s><u></u></s><svg class="tick" viewBox="0 0 40 40"><path d="M9 21l8 8 15-18"/></svg></div>`;
      }).join('') || '<div class="goal none"><b>Night deposit</b></div>'; box.dataset.n = g.goals.length;
    }
    g.goals.forEach((o, i) => {
      const have = Math.min(o.have, o.need), was = this.had[i]; if (have === was) return; const el = box.children[i], left = o.need - have; this.had[i] = have;
      $('b', el).textContent = o.kind === 'thing' ? `${have}/${o.need}` : short(left); $('u', el).style.transform = `scaleX(${have / o.need})`;
      el.classList.toggle('done', left <= 0); if (was >= 0) { el.classList.remove('bump'); void el.offsetWidth; el.classList.add('bump'); }
    });
    for (const b of this.toolEls ??= $$('.tool')) {
      const id = b.dataset.tool, k = clamp(g.charge?.[id] ?? 0, 0, 1), was = this.charged[id]; if (Math.abs(k - (was ?? -1)) < .004) continue; this.charged[id] = k;
      b.style.setProperty('--k', k); b.classList.toggle('ready', k >= 1); b.classList.remove('ring'); if (was !== undefined && k >= 1) { void b.offsetWidth; b.classList.add('ring'); }
    }
    this.scoreAt += (g.score - this.scoreAt) * .12; if (g.score - this.scoreAt < 1) this.scoreAt = g.score; const s = Math.round(this.scoreAt); if (s !== this.scoreShown) this.roll(s);
    const d = Math.round((g.danger || 0) * 20) / 20; if (d !== this.dangerAt) { this.dangerAt = d; this.meter.style.setProperty('--lamp', clamp((d - .45) * 2.4, 0, 1)); this.meter.classList.toggle('alarm', d > .75); }
  }
  roll(n) { // the counter on the ledge
    this.scoreShown = n; const t = String(n).padStart(Math.max(5, this.digits.length), '0');
    while (this.digits.length < t.length) { this.meter.insertAdjacentHTML('beforeend', '<span><b>0<br>1<br>2<br>3<br>4<br>5<br>6<br>7<br>8<br>9</b></span>'); this.digits = $$('b', this.meter); }
    this.digits.forEach((b, i) => { if (b.v !== t[i]) { b.v = t[i]; b.style.transform = `translateY(${-t[i] * 10}%)`; } b.parentNode.classList.toggle('dim', n < 10 ** (t.length - 1 - i)); });
  }
  toast(text, more = 0) { const t = $('#toast'); t.textContent = text; t.classList.add('on'); clearTimeout(this.toastT); this.toastT = setTimeout(() => t.classList.remove('on'), 1400 + text.length * 34 + more); }
  float(text, x, y, color = '#ffd978') { // x, y in page pixels
    const f = document.createElement('div'); f.className = 'float'; f.textContent = text; f.style.color = color; document.body.append(f); const w = f.offsetWidth; x = clamp(x - w / 2, 8, innerWidth - w - 8);
    const at = (dy, s, r = 0) => `translate(${x}px,${y - 20 + dy}px) scale(${s}) rotate(${r}deg)`;
    f.animate([{ transform: at(14, .3, -8), opacity: 0 }, { transform: at(-10, 1.18, 3), opacity: 1, offset: .16 }, { transform: at(-16, 1), opacity: 1, offset: .3 }, { transform: at(-44, 1), opacity: 1, offset: .74 }, { transform: at(-62, .9), opacity: 0 }], { duration: 1250, easing: 'ease-out' }).onfinish = () => f.remove();
  }

  // ---- who stands where ----
  layout() {
    const W = innerWidth, H = innerHeight, pad = getComputedStyle(this.probe), [T, R, B, L] = ['Top', 'Right', 'Bottom', 'Left'].map(k => parseFloat(pad['padding' + k]) || 0), wide = W > H * 1.05, root = document.body.style;
    const css = (el, o) => { const s = (typeof el === 'string' ? $(el) : el).style; for (const k in o) s[k] = o[k] + 'px'; };
    const { size: [fw, fh], inside: [ix, iy, iw, ih], ledge } = this.frames, asp = fw / fh, g = clamp(H * .011, 5, 12), met = clamp(H * .034, 23, 32), goalsH = clamp(H * .068, 46, 64), kn = clamp(H * .058, 42, 52); document.body.classList.toggle('wide', wide); let w, h, x, y, ch, cx;
    if (!wide) {
      const band = Math.max(goalsH + met + 6, clamp(H * .118, 76, 108)), tray = clamp(H * .125, 78, 128), tools = clamp(H * .07, 46, 64), free = H - T - B - band - tray - tools - g * 5;
      h = Math.min(free, (Math.min(W, 620) - 6) / asp); w = h * asp; x = (W - w) / 2; y = T + g + band + (free - h) * .4; const low = y + h + (free - h) * .25, across = Math.min(W - 2 * g, Math.max(w, 340), 620), left = (W - across) / 2;
      ch = band * 1.02; cx = Math.max(left, x) - x - ch * this.crabK * .08; const gl = x + cx + ch * this.crabK - 2;
      css('#goals', { left: gl, top: y - band, width: left + across - kn - 6 - gl, height: goalsH }); css('.stop', { left: left + across - kn, top: y - band + (goalsH - kn) / 2, width: kn, height: kn });
      css('#tray', { left, top: low + g, width: across, height: tray }); css('#tools', { left, top: low + tray + g * 2, width: across, height: tools }); root.setProperty('--th', tools + 'px');
    } else {
      const band = clamp(H * .13, 46, 110), m = clamp(H * .035, 8, 34); h = Math.min(H - T - B - band - m - 6, W * .5 / asp); w = h * asp; x = L + (W - L - R - w) / 2; y = T + band + (H - T - B - band - m - h) / 2 + 2; ch = band * .98; cx = w * .08;
      const gap = clamp(W * .022, 10, 34), col = Math.min(230, x - L - gap * 1.6), n = Math.max(1, this.game?.goals?.length || 1), gh = clamp(h * .1, 32, 60), tl = clamp(h * .095, 38, 60), slot = Math.min(col, (h - 2 * g) / 3, 164);
      css('#goals', { left: x - gap - col, top: y + h * .01, width: col, height: gh * n + 34 }); css('#tools', { left: x - gap - col, top: y + h - tl * 3 - g * 2, width: col, height: tl * 3 + g * 2 });
      css('#tray', { left: x + w + gap, top: y + (h - slot * 3 - g * 2) / 2, width: slot, height: slot * 3 + g * 2 }); css('.stop', { left: W - R - kn - 14, top: T + 12, width: kn, height: kn }); root.setProperty('--th', tl + 'px');
    }
    css('#stage', { left: x, top: y, width: w, height: h }); for (const s of ['#sand', '#lean']) css(s, { left: w * ix / fw, top: h * iy / fh, width: w * iw / fw, height: h * ih / fh });
    css('#crab', { left: cx, top: ledge * h / fh - ch * .97, width: ch * this.crabK, height: ch }); css(this.meter, { bottom: h - ledge * h / fh - 1, right: w * .03, height: met });
    for (const [k, v] of [['--met', met], ['--gh', goalsH], ['--g', g], ['--vault', y + h * .16]]) root.setProperty(k, v + 'px');
  }
}
