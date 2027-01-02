// The bank's furniture: every screen, the HUD and where things stand. main.js tells it what to show.
import { installButton } from './install.js';
import { WORLDS, TOOLS, GW, GH } from './data.js';
import { save } from './save.js';
import { ART, develop, ink, sandUrl } from './pix.js';
import { Belt, DEEP } from './belt.js';

const $ = (s, el = document) => el.querySelector(s), $$ = (s, el = document) => [...el.querySelectorAll(s)];
const clamp = (v, a, b) => Math.max(a, Math.min(b, v)), fmt = n => Math.round(n).toLocaleString('en-US');
const PER = 12, TOTAL = WORLDS.length * PER;
const pic = (path, cls = '', more = '') => `<img class="${cls}" src="${ART}${path}.webp" alt="" draggable="false" ${more}>`;
const btn = (text, act, cls = '', sub = '') => `<button class="enamel ${cls}" data-do="${act}"><span>${text}</span>${sub ? `<small>${sub}</small>` : ''}</button>`;
const ICON = { pause: 'M8.5 5v14M15.5 5v14', back: 'M14.5 5l-7 7 7 7', again: 'M19 12a7 7 0 1 1-2.2-5.1M17.5 3v4.5H13', book: 'M12 6.5C9.5 5 6.5 5 4 6v12.5c2.5-1 5.5-1 8 .5 2.5-1.5 5.5-1.5 8-.5V6c-2.5-1-5.5-1-8 .5zV19' };
const knob = (icon, act, label, cls = '') => `<button class="knob ${cls}" data-do="${act}" aria-label="${label}" title="${label}"><svg viewBox="0 0 24 24"><path d="${ICON[icon]}"/></svg></button>`;
const stars = n => `<span class="stars">${[0, 1, 2].map(i => pic('ui/star-' + (i < n ? 'on' : 'off'))).join('')}</span>`;
const where = i => ({ w: Math.floor(i / PER), n: i % PER + 1 });
const pick = (list, seed) => list[Math.abs(seed | 0) % list.length];

const postmark = (top, bottom, got, of) => `<svg class="postmark" viewBox="0 0 120 120" aria-label="${got} of ${of} stars"><path id="arcT" d="M17.5 60a42.5 42.5 0 0 1 85 0" fill="none"/><path id="arcB" d="M10 60a50 50 0 0 0 100 0" fill="none"/><g fill="none" stroke="currentColor"><circle cx="60" cy="60" r="56" stroke-width="3"/><circle cx="60" cy="60" r="35" stroke-width="2"/></g>
  <g fill="currentColor" text-anchor="middle"><text class="ring"><textPath href="#arcT" startOffset="50%">${top}</textPath></text><text class="ring"><textPath href="#arcB" startOffset="50%">${bottom}</textPath></text><text y="64" x="60" class="big">${got}</text><text y="79" x="60" class="of">of ${of} stars</text></g></svg>`;
const BUCKET = '<svg viewBox="0 0 64 64"><path d="M9 20C11-1 53-1 55 20" fill="none" stroke="#c9b48c" stroke-width="3.5"/><path d="M12 20Q20 6 32 9t20 11z" fill="#ffc63a"/><path d="M10 22h44l-6 36q-16 5-32 0z" fill="#f2644b"/><path d="M7 18h50v8H7z" fill="#f2644b"/><path d="M10 26h44l-1 4H11z" fill="#c23a2b" opacity=".5"/></svg>';

export class UI {
  constructor(handlers) {
    this.h = handlers; this.screen = ''; this.levels = []; this.frames = { size: [1240, 1800], inside: [50, 58, 1140, 1596], ledge: 8 }; this.crabK = 1.2; this.nightWorld = null;
    this.known = import('./levels.js').then(m => this.levels = m.LEVELS).catch(() => {});
    const json = (f, use) => fetch(ART + f).then(r => r.ok ? r.json() : null).then(j => { if (j) { use(j); dispatchEvent(new Event('resize')); } }).catch(() => {});
    json('vault/frames.json', j => Object.assign(this.frames, j)); json('crab/crab.json', j => this.crabK = j.w / j.h);
    ink(); document.documentElement.style.setProperty('--gold', `url(${sandUrl(['#c98a12', '#ffc63a', '#ffe9a0'], 120, 24)}) 0 0/60px 12px`); this.build(); this.offline(); this.belt = new Belt($('#belt'), (...a) => this.grain?.(...a)); addEventListener('belt', () => this.layout());
    addEventListener('click', e => this.click(e)); addEventListener('keydown', e => this.key(e)); addEventListener('resize', () => this.layout()); this.layout();
  }

  // ---- furniture ----
  build() {
    const add = (html, to = document.body) => { to.insertAdjacentHTML('beforeend', html); return to.lastElementChild; };
    this.probe = add('<i style="position:fixed;visibility:hidden;padding:var(--st) var(--sr) var(--sb) var(--sl)"></i>');
    $('#goals').classList.add('sign');
    $('#tools').innerHTML = Object.entries(TOOLS).map(([id, t]) => { return `<button class="tool" data-tool="${id}" data-do="tool:${id}" aria-label="${t.name}. ${t.text}"><i>${pic('ui/tool-' + id)}</i><span>${t.name}</span></button>`; }).join('');
    this.meter = add('<div id="score" aria-hidden="true"><i class="lamp"></i></div>', $('#stage')); this.digits = [];
    this.row = add(`<div id="stars" aria-hidden="true">${[0, 1, 2].map(() => `<span>${pic('ui/star-off')}${pic('ui/star-on', 'lit')}</span>`).join('')}</div>`, $('#stage')); this.line = add(`<div id="line" aria-hidden="true"><div><s></s>${pic('ui/star-on')}</div></div>`, $('#stage')); // the stars still to be had, and the line on the counter that costs the next one
    add(knob('pause', 'pause', 'Pause', 'stop'));
    this.el = {}; for (const s of ['title', 'map', 'won', 'lost', 'pause', 'howto']) this.el[s] = add(`<section class="screen ${s}"></section>`);
    add('<div id="toast" class="paper" role="status"></div>'); add('<div id="note" class="paper" role="status">Ready to play offline</div>'); add('<div id="shutter"><div class="plate"></div></div>');
  }
  // fn(color, w, h) -> canvas full of that sand: the renderer's view.sandImage
  sand(fn) { this.grain = fn; }
  // Opening of the bucket with this id in page pixels: { x (its middle), y, w }, or null. Still answers for a bucket that has just left.
  mouth(id) { return this.belt.mouth(id); }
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
    const was = this.screen, B = document.body; if (data?.belt) this.game = data; this.screen = B.dataset.screen = name;
    if (name === 'title' && this.renew) return location.reload();
    if (name !== 'howto') B.classList.toggle('ingame', ['play', 'won', 'lost', 'pause'].includes(name));
    if (was === 'howto') this.stopDemo(); $('#toast').classList.remove('on');
    for (const [k, el] of Object.entries(this.el)) {
      if (k === name) { this['draw_' + k](el, data); el.classList.remove('off', 'torn', 'on'); void el.offsetWidth; el.classList.add('on'); }
      else if (el.classList.contains('on')) { el.classList.replace('on', 'off'); setTimeout(() => el.classList.remove('off'), 450); }
    }
    if (name === 'play' && this.game) { const w = this.game.level.world, f = `${ART}vault/frame-${WORLDS[w].id}.webp`, im = $('#frame'); this.world(w); if (this.frame !== f) { im.classList.remove('missing'); im.src = this.frame = f; } this.layout(); if (this.belt.game !== this.game) this.belt.set(this.game); this.hud(this.game); }
    if (name === 'play' && data?.level?.tip && this.tipped !== data) { this.tipped = data; setTimeout(() => this.screen === 'play' && this.game === data && this.toast(data.level.tip, 2600), was === 'pause' ? 300 : 1300); }
    this.note();
  }

  draw_title(el) {
    const i = save.next, fresh = !save.count, { w, n } = where(Math.min(i, TOTAL - 1)); this.world(fresh ? 0 : where(save.last).w);
    el.innerHTML = `<h1 class="logo" aria-label="Sandbank">${pic('ui/logo')}<span>Sand<br>bank</span></h1>${pic('crab/big', 'big')}
      <div class="desk"><div class="top"><button class="book" data-do="map" aria-label="Savings book: all levels">${pic('ui/book')}<span>Savings<br>book</span></button><button class="bell" data-do="howto" aria-label="How it works">${pic('ui/bell')}<span class="tent paper">How it works</span></button></div>
      <div class="front">${fresh ? btn('Open an account', 'open', 'main') : i >= TOTAL ? btn('Open the book', 'map', 'main', 'All sixty paid in') : btn('Continue', 'open', 'main', `${WORLDS[w].name}, no. ${n}`)}${installButton()}<p>${pick(['Deposits in sand. Withdrawals at high tide.', 'Established this morning.', 'Your sand is safe until the tide says otherwise.'], new Date().getDate())}</p></div></div>`;
  }

  draw_map(el) {
    const fresh = this.fresh ?? -1, next = save.next, night = WORLDS.length, name = W => W.id === 'deepsea' ? 'DEEP SEA' : W.id.toUpperCase(); this.fresh = null; this.nightWorld ??= where(save.last).w;
    const coin = i => {
      const { n } = where(i), s = save.done(i) ? 'done' : save.open(i) ? 'open' : 'locked', tag = `class="coin ${s} ${i === next ? 'next' : ''} ${i === fresh ? 'fresh' : ''}" data-do="${s === 'locked' ? 'nope:' + n : 'play:' + i}"`;
      return s === 'done' ? `<button ${tag} style="--r:${(i * 37 % 7 - 3) * .9}deg" aria-label="Level ${n}, ${save.stars(i)} stars"><span class="stamped"><canvas data-level="${i}" width="180" height="192"></canvas></span><b>${n}</b>${stars(save.stars(i))}</button>` : `<button ${tag} aria-label="Level ${n}${s === 'locked' ? ', locked' : ''}">${pic('ui/medal-' + s)}<b>${n}</b></button>`;
    };
    const book = (W, w) => {
      const ids = Array.from({ length: PER }, (_, k) => w * PER + k), got = ids.reduce((a, i) => a + save.stars(i), 0);
      return `<article class="leaf" data-leaf="${w}"><div class="cover"><div class="page paper left"><div class="arch"><canvas data-world="${w}" width="760" height="640" data-crop="0,.14,1"></canvas></div><header><small>Branch no. ${w + 1}</small><h2>${W.name}</h2><p>${W.line}</p></header>${got ? postmark(name(W), ids.every(save.done) ? 'PAID IN FULL' : 'DEPOSITED', got, PER * 3) : ''}</div>
        <div class="page paper right"><div class="coins"><svg viewBox="0 0 4 3" preserveAspectRatio="none"><path d="M.5 .5H3.5C3.98 .5 3.98 1.5 3.5 1.5H.5C.02 1.5 .02 2.5 .5 2.5H3.5"/></svg>${[0, 1, 2, 3, 7, 6, 5, 4, 8, 9, 10, 11].map(k => coin(ids[k])).join('')}</div></div></div></article>`;
    };
    const port = (W, w) => { const ok = save.open(w * PER); return `<button class="port ${ok ? '' : 'shut'}" style="--a:${w * 72}deg" data-do="${ok ? 'dial' : 'nope'}:${w}" aria-label="${W.name}"><canvas data-world="${w}" width="150" height="150" data-crop=".2,.22,.6"></canvas>${pic('ui/porthole', 'rim')}${ok ? '' : pic('ui/lock', 'lock')}</button>`; };
    el.innerHTML = `<nav>${knob('back', 'home', 'Back')}<div class="purse sign">${pic('ui/star-on')}<b>${save.total}</b><small>of ${TOTAL * 3}</small></div></nav>
      <div class="shelf">${WORLDS.map(book).join('')}<article class="leaf night" data-leaf="${night}"><div class="cover"><div class="page left"><div class="dial">${pic('ui/wheel', 'wheel')}${WORLDS.map(port).join('')}</div></div>
      <div class="page right"><header><small>Open around the clock</small><h2>Night deposit</h2><p>No closing time. Picture after picture, until the counter is full.</p></header><div class="tally"><span class="nw"></span><b class="nb"></b></div>${btn('Start', 'night', 'main')}</div></div></article></div>
      <div class="tabs">${WORLDS.map((W, w) => `<button class="tab" data-do="leaf:${w}" aria-label="${W.name}"><canvas data-world="${w}" width="120" height="144" data-crop=".16,.16,.68"></canvas></button>`).join('')}<button class="tab moonlit" data-do="leaf:${night}" aria-label="Night deposit, endless"><svg viewBox="0 0 48 40"><path d="M24 20c-5-8-9-11-13-11a11 11 0 0 0 0 22c4 0 8-3 13-11s9-11 13-11a11 11 0 0 1 0 22c-4 0-8-3-13-11z"/></svg></button></div>`;
    this.prints(el); this.dial(this.nightWorld, true); const shelf = $('.shelf', el), at = this.leafNow = this.fromNight ? night : where(fresh >= 0 ? fresh : Math.min(next, TOTAL - 1)).w; this.fromNight = false;
    shelf.style.scrollBehavior = 'auto'; this.turn(at); this.slide(shelf); requestAnimationFrame(() => shelf.style.scrollBehavior = ''); shelf.onscroll = () => this.slide(shelf); this.world(at < night ? at : this.nightWorld);
  }
  async prints(el) { // world views, and the pictures of levels that are paid in
    await this.known; for (const c of $$('canvas[data-level]', el)) { const i = +c.dataset.level, L = this.levels[i]; c.dataset.pic = `${where(i).w},${L?.pics?.[0] || 'level ' + i}`; } develop(el);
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
    const r = this.result, full = L.n === PER && r.first, say = ['Flawless. The manager needs a moment.', 'Not a grain out of place.', 'A masterpiece, now in buckets.'];
    const pics = (L.pics || ['picture']).slice(0, 3), head = L.title || 'Deposit';
    el.innerHTML = `<div class="scrim"></div><div class="till">${pic('crab/big', 'big')}<div class="bar"></div><div class="mouth"><div class="receipt paper"><header><b>Sandbank</b><small>${WORLDS[L.world].name}, no. ${L.n}</small></header><h2>${head}</h2>
      <div class="prints" data-n="${pics.length}">${pics.map((p, k) => `<figure style="--r:${[-3.5, 2.5, -1.5][k]}deg;--d:${.75 + k * .14}s"><span class="stamped"><canvas data-pic="${L.world},${p}" width="240" height="256"></canvas></span><figcaption></figcaption></figure>`).join('')}</div>
      <div class="seals">${[0, 1, 2].map(k => `<span>${pic('ui/star-off')}${k < g.stars ? pic('ui/star-on', 'seal', `style="--d:${1.2 + k * .24}s"`) : ''}</span>`).join('')}</div>
      <dl><dt>Counter at most</dt><dd>${Math.round(g.peak * 100)}% full</dd><dt class="sum">Banked</dt><dd class="sum" data-count></dd></dl><p>${full ? `${WORLDS[L.world].name} is fully funded.` : g.rescued ? 'The clean sweep cost you two stars.' : g.stars < 3 ? `Keep it under ${Math.round(g.par[2 - g.stars] * 100)}% for ${['two', 'three'][g.stars - 1]} stars.` : pick(say, i + g.score)}</p><i class="code"></i><em class="ink paid">${r.record && !r.first ? 'New best' : 'Paid in'}</em>${pic('ui/stamp', 'stamper')}</div></div></div>
      <div class="row">${knob('book', 'map', 'All levels')}${i >= TOTAL - 1 ? btn('All levels', 'map', 'main') : btn('Next picture', 'next', 'main')}${knob('again', 'retry', 'Play again')}</div>`;
    develop(el);
    this.count($('[data-count]', el), g.score, 600, 900);
  }
  draw_lost(el, g) {
    const w = g.level.world, night = g.level.endless || g.index < 0, can = !g.rescued;
    if (night) { if (this.booked !== g || this.nightScore !== g.score) this.result = save.night(w, g.score); this.booked = g; this.nightScore = g.score; this.fromNight = true; this.nightWorld = w; }
    el.innerHTML = `<div class="scrim"></div><div class="letter"><div class="notice paper"><small>${WORLDS[w].name}</small><h2>${night ? 'Night shift over' : "Counter's full"}</h2>${night ? `<dl><dt class="sum">Banked</dt><dd class="sum" data-count></dd><dt>Best night</dt><dd>${fmt(save.nightBest(w))}</dd></dl>` : `<p>${pick(['Dear customer, your sand is on our shoes. It belongs in a bucket.', 'Dear customer, sand without a bucket has to wait here. There was rather a lot of it.', 'Dear customer, we can no longer find the pens.'], g.score)}</p>`}<em class="ink over">${night && this.result.record ? 'New best' : 'Declined'}</em></div>
      ${can ? `<button class="coupon paper" data-do="second"><span class="pail">${BUCKET}</span><span><b>One clean sweep, on the house</b><small>Pinch clears the counter and you carry on.</small></span></button>` : ''}</div>
      <div class="row">${knob('book', 'map', 'All levels')}${can ? btn('Sweep it up', 'second', 'main') : btn('Try again', 'retry', 'main')}${can ? knob('again', 'retry', 'Try again') : '<i class="knob none"></i>'}</div>`;
    if (night) this.count($('[data-count]', el), g.score, 300, 800);
  }
  draw_pause(el) {
    const g = this.game, L = g.level, done = g.total ? Math.floor((1 - g.left / g.total) * 100) : 0, line = L.endless || !done ? '<p>Crab minutes.</p>' : `<p>${done}% of the picture is paid in.</p>`;
    el.innerHTML = `<div class="scrim" data-do="resume"></div><div class="hang"><i class="chain"></i><i class="chain"></i><div class="plate"><small>${WORLDS[L.world].name}, ${L.endless ? 'night deposit' : 'no. ' + L.n}</small><h2>Back in <br>5 minutes</h2>${line}${btn('Carry on', 'resume', 'main')}<div class="two">${btn('Start over', 'retry', 'cream')}${btn('All levels', 'map', 'cream')}</div><button class="link" data-do="howto">How it works</button></div></div>`;
  }
  count(el, to, wait, ms) { el.textContent = '0'; const t0 = performance.now() + wait, f = t => { const k = clamp((t - t0) / ms, 0, 1); el.textContent = fmt(to * (1 - (1 - k) ** 3)); if (k < 1 && el.isConnected) requestAnimationFrame(f); }; requestAnimationFrame(f); }

  // ---- how it works: a small picture that rubs itself away ----
  howto(then) { this.back = { screen: this.screen, then }; this.show('howto'); }
  closeHow() { save.mark('how'); const b = this.back; this.back = null; if (b?.then) b.then(); else this.show(b?.screen || 'title', this.game); }
  draw_howto(el) {
    el.innerHTML = `<div class="scrim" data-do="shut"></div><div class="leaflet paper"><h2>How it works</h2><div class="demo"><div class="arch"><canvas class="art"></canvas></div><div class="mini belt"></div><canvas class="fly"></canvas><svg class="hand" viewBox="0 0 64 80"><path d="M22 44V12a7 7 0 0 1 14 0v22l2-.5a5.5 5.5 0 0 1 7 3 5.5 5.5 0 0 1 7 2.5 5.5 5.5 0 0 1 7 5V58q0 18-17 18h-7q-9 0-14-9L9 49q-2-5 2.5-7.5t10.5 2.5z"/></svg></div><ol><li><b>Dig</b> the picture away from below.</li><li>Catch each colour in <b>its own bucket</b>.</li><li>Keep the <b>counter</b> below the star line, or you lose stars.</li></ol>${btn(this.back?.then ? 'Open the doors' : 'Got it', 'shut', 'main')}</div>`;
    this.stopDemo(); const me = this.demo = {}, steps = $$('li', el);
    import('./demo.js').then(m => { if (this.demo === me) me.end = m.demo($('.demo', el), this.grain, n => steps.forEach((s, i) => s.classList.toggle('on', i === n))); }).catch(e => console.warn(e));
  }
  stopDemo() { this.demo?.end?.(); this.demo = null; }

  // ---- while playing ----
  hud(g) {
    if (!g?.belt) return; const box = $('#goals'), things = g.things || [], night = !!g.level.endless;
    if (this.goalsFor !== g) { // a new level
      this.starLine(g); this.goalsFor = g; this.had = []; this.charged = {}; this.scoreAt = g.score; this.scoreShown = this.pct = -1; const n = night ? 1 : g.level.pics?.length || 1;
      box.innerHTML = `<div class="paidin"><b></b><small></small><s><u></u>${Array.from({ length: n - 1 }, (_, i) => `<i style="left:${(i + 1) / n * 100}%"></i>`).join('')}</s></div>`; this.tube = $('u', box);
    }
    while (this.had.length < things.length) { const o = things[this.had.length]; this.had.push(''); // at night new treasures keep turning up
      box.insertAdjacentHTML('beforeend', `<div class="goal thing" data-type="${o.type}"><span class="ico">${pic('vault/' + o.type)}</span><b></b><svg class="tick" viewBox="0 0 40 40"><path d="M9 21l8 8 15-18"/></svg></div>`);
    }
    if (night) { if (this.hung?.g !== g || g.left > this.hung.left) this.hung = { g, all: g.left }; this.hung.left = g.left; } // a fresh picture was hung behind this one
    const gone = night ? 1 - g.left / this.hung.all : g.total ? 1 - g.left / g.total : 0, pct = night ? 'No. ' + (g.sim.layer + 1) : (g.left > 0 ? Math.min(99, Math.floor(gone * 100)) : 100) + '%'; this.tube.style.transform = `scaleX(${gone.toFixed(4)})`;
    if (pct !== this.pct) { this.pct = pct; $('.paidin b', box).textContent = pct; $('.paidin small', box).textContent = night ? 'tonight' : g.left ? 'paid in' : 'all paid in'; }
    things.forEach((o, i) => {
      const have = Math.min(o.have, o.need), now = `${have}/${o.need}`, was = this.had[i]; if (now === was) return; this.had[i] = now; const el = box.children[i + 1], done = have >= o.need;
      $('b', el).textContent = o.need > 1 && !night ? now : ''; el.classList.toggle('done', done); el.classList.toggle('gone', done && night); if (was) { el.classList.remove('bump'); void el.offsetWidth; el.classList.add('bump'); } box.classList.toggle('tight', this.had.length > 1 && !night);
    });
    this.belt.hud(g); if (g.stars > 1) this.line.classList.toggle('near', g.high > g.par[3 - g.stars] - .13);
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
  // Where a treasure of this type should fly to
  treasure(type) { return $(`#goals [data-type="${type}"] .ico`) || $('#goals'); }
  toast(text, more = 0) { const t = $('#toast'); t.textContent = text; t.classList.add('on'); clearTimeout(this.toastT); this.toastT = setTimeout(() => t.classList.remove('on'), 1400 + text.length * 34 + more); }
  float(text, x, y, color = '#ffd978') { // x, y in page pixels
    const f = document.createElement('div'); f.className = 'float'; f.textContent = text; f.style.color = color; document.body.append(f); const w = f.offsetWidth; x = clamp(x - w / 2, 8, innerWidth - w - 8);
    const at = (dy, s, r = 0) => `translate(${x}px,${y - 20 + dy}px) scale(${s}) rotate(${r}deg)`;
    f.animate([{ transform: at(14, .3, -8), opacity: 0 }, { transform: at(-10, 1.18, 3), opacity: 1, offset: .16 }, { transform: at(-16, 1), opacity: 1, offset: .3 }, { transform: at(-44, 1), opacity: 1, offset: .74 }, { transform: at(-62, .9), opacity: 0 }], { duration: 1250, easing: 'ease-out' }).onfinish = () => f.remove();
  }

  // What a treasure just did: its name, and below it the good news
  gift(name, text, x, y, color) {
    const f = document.createElement('div'); f.className = 'float gift'; f.innerHTML = `<small>${name}</small>${text}`; f.style.color = color; document.body.append(f); const w = f.offsetWidth; x = clamp(x - w / 2, 8, innerWidth - w - 8); y -= f.offsetHeight;
    const at = (dy, s, r = 0) => `translate(${x}px,${y + dy}px) scale(${s}) rotate(${r}deg)`;
    f.animate([{ transform: at(24, .3, -6), opacity: 0 }, { transform: at(-4, 1.14, 2), opacity: 1, offset: .09 }, { transform: at(0, 1), opacity: 1, offset: .16 }, { transform: at(-8, 1), opacity: 1, offset: .84 }, { transform: at(-26, .94), opacity: 0 }], { duration: 2300, easing: 'ease-out' }).onfinish = () => f.remove();
  }
  // The star line: sand over it costs the star that hangs there. Then the next one, higher up, is at stake.
  starLine(g) {
    const n = g.stars, on = n > 1 && !g.level.endless && !g.rescued; this.line.classList.toggle('on', on); this.row.classList.toggle('on', !g.level.endless); [...this.row.children].forEach((s, i) => s.classList.toggle('out', i >= n));
    if (on) this.line.firstChild.style.top = (GH - (GH - g.limit) * g.par[3 - n]) / GH * 100 + '%';
  }
  dropStar(left) { // it comes off its line and is gone from the row as well
    const s = $('img', this.line), r = s.getBoundingClientRect(), f = s.cloneNode(); f.className = 'fallen'; f.style.cssText = `left:${r.left}px;top:${r.top}px;width:${r.width}px`; document.body.append(f);
    f.animate([{ transform: 'none' }, { transform: 'translateY(-26px) rotate(-30deg) scale(1.3)', offset: .25 }, { transform: 'translateY(150px) rotate(200deg) scale(.7)', opacity: 0 }], { duration: 900, easing: 'ease-in' }).onfinish = () => f.remove();
    this.float('Star lost', r.left + r.width / 2, r.top - 8, '#ffb39a'); if (this.game) this.starLine(this.game);
  }

  // ---- who stands where ----
  layout() {
    const W = innerWidth, H = innerHeight, pad = getComputedStyle(this.probe), [T, R, B, L] = ['Top', 'Right', 'Bottom', 'Left'].map(k => parseFloat(pad['padding' + k]) || 0), wide = W > H * 1.05, root = document.body.style;
    const css = (el, o) => { const s = (typeof el === 'string' ? $(el) : el).style; for (const k in o) s[k] = o[k] + 'px'; }; document.body.classList.toggle('wide', wide);
    const { size: [fw, fh], inside: [ix, iy, iw, ih], ledge } = this.frames, asp = fw / fh, g = clamp(H * .011, 5, 12), met = clamp(H * .034, 23, 32), goalsH = clamp(H * .068, 46, 64), kn = clamp(H * .058, 42, 52);
    const band = wide ? clamp(H * .13, 46, 110) : Math.max(goalsH + met + 6, clamp(H * .118, 76, 108)), bh = clamp(H * (wide ? .116 : .084), 46, 98), rail = Math.round(bh * .4), END = 6, LOW = .74, row = wide ? Math.max(6, H * .025) : clamp(H * .086, 54, 78), free = H - T - B - band - g - bh * (LOW + DEEP * .4) - rail - row - 4; // from top to bottom: crab and signs, vault, belt with buckets, and (upright) a row with the ramp and the tools
    const h = Math.min(free, (Math.min(W, 620) - 6) / asp, wide ? W * .5 / asp : 1e9), w = h * asp, x = wide ? L + (W - L - R - w) / 2 : (W - w) / 2, slack = free - h, y = T + g + band + slack * .45, ch = band * (wide ? .98 : 1.02), across = Math.min(W - 2 * g, 600), left = (W - across) / 2;
    const k = w * iw / fw / GW, x0 = x + w * ix / fw, by = y + h + bh * LOW + slack * .2, bw = bh * .88, under = by + bh * DEEP * .4 + rail, end = !wide && x0 / k < 18 ? x0 / k + 4 : END; let th = clamp(H * .053, 36, 56), ramp, cx;
    if (!wide) {
      const tw = th * 3 + 20, small = .72, q = bw * small, room = across - tw - 30, show = 3 /* only these keep their place in the queue */, D = [Math.min(q * 1.16, (room - q) / (show - 1)), q * .06], slip = under + (H - B - under) * .5; ramp = { F: [left + q * .56, slip + q * .5 - D[1] * (show - 1) * .5], D, small, show };
      css('#tools', { left: left + across - tw, top: slip - (th + 16) * .5, width: tw - 4, height: th + 16 }); cx = Math.max(left, x) - x - ch * this.crabK * .08; const gl = x + cx + ch * this.crabK - 2;
      css('#goals', { left: gl, top: y - band, width: left + across - kn - 6 - gl, height: goalsH }); css('.stop', { left: left + across - kn, top: y - band + (goalsH - kn) / 2, width: kn, height: kn });
    } else {
      cx = w * .08; th = clamp(H * .085, 40, 64); const gap = clamp(W * .03, 14, 44), col = Math.min(230, x - L - gap * 1.6), things = this.game?.things?.length || 0, line = clamp(h * .13, 34, 58), small = .84, q = bw * small, D = [-q * 1.14, -q * .16], F = [x0 - END * k - bw * 1.35, by - bh * .1]; ramp = { F, D, small, show: clamp(Math.floor((F[0] - L - q) / -D[0]) + 1, 2, 3) };
      css('#goals', { left: x - gap - col, top: y + h * .03, width: col, height: line * (1 + things) + 50 }); css('#tools', { left: x + w + gap, top: y + h * .05, width: col, height: th * 3 + g * 3 }); css('.stop', { left: W - R - kn - 14, top: T + 12, width: kn, height: kn });
    }
    ramp.tilt = Math.atan(ramp.D[1] / ramp.D[0]) * 57.3; root.setProperty('--th', th + 'px'); this.belt?.layout({ x0, k, end, y: by, bh, rail, ...ramp });
    css('#stage', { left: x, top: y, width: w, height: h }); css('#sand', { left: w * ix / fw, top: h * iy / fh, width: w * iw / fw, height: h * ih / fh });
    css('#crab', { left: cx, top: ledge * h / fh - ch * .97, width: ch * this.crabK, height: ch }); css(this.meter, { bottom: h - ledge * h / fh - 1, right: w * .03, height: met }); const r0 = cx + ch * this.crabK * .92, r1 = w * .97 - (this.meter.offsetWidth || met * 3.3), star = Math.min(met * .9, (r1 - r0) / 3.3); css(this.row, { bottom: h - ledge * h / fh, height: star, left: (r0 + r1) / 2 }); css(this.line, { left: w * ix / fw, top: h * iy / fh, width: w * iw / fw, height: h * ih / fh });
    for (const [k, v] of [['--met', met], ['--gh', goalsH], ['--g', g], ['--vault', y + h * .16]]) root.setProperty(k, v + 'px');
  }
}
