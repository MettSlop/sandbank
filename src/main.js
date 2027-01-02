// Wires rules, picture and interface together.
import { WORLDS, GW, GH, PH, THINGS, TOOLS } from './data.js';
import { Game, warmUp } from './rules.js';
import { LEVELS, endless } from './levels.js';
import { loadPics } from './pics.js';
import { SandView } from './render.js';
import { UI } from './ui.js';
import { Crab } from './crab.js';
import { Fx } from './fx.js';

const $ = s => document.querySelector(s), STEP = 1 / 60;
let game = null, index = 0, world = 0, paused = true, brush = null, arming = null, acc = 0, last = 0, ended = 0, shake = 0, went = 0;

const ui = new UI({
  play: i => start(i), endless: w => start(-1, w), retry: () => start(index, world), next: () => start(Math.min(index + 1, LEVELS.length - 1)),
  second: () => { game.second(); ended = 0; paused = false; ui.show('play', game); crab.play('pinch'); },
  home: () => leave('title'), map: () => leave('map'), pause: () => { if (!game) return; paused = true; lift(); ui.show('pause', game); }, resume: () => { paused = false; ui.show('play', game); },
  tool: id => arm(id),
});
const canvas = $('#sand'), view = new SandView(canvas), crab = new Crab($('#crab')), fx = new Fx();
ui.sand?.((...a) => view.sandImage(...a));
const art = Object.fromEntries(Object.keys(THINGS).map(k => { const im = new Image(); im.src = `assets/vault/${k}.webp`; return [k, im]; }));
const claw = { open: new Image(), shut: new Image(), arm: new Image() }; claw.arm.src = 'assets/crab/claw-arm.webp'; claw.open.src = 'assets/crab/claw-open.webp'; claw.shut.src = 'assets/crab/claw-shut.webp';

function fit() { ui.layout(); const w = canvas.clientWidth, h = canvas.clientHeight; if (w) view.resize(w, h, Math.min(devicePixelRatio || 1, 3)); }
addEventListener('resize', fit); addEventListener('orientationchange', () => setTimeout(fit, 200));

async function start(i, w = 0) {
  const turn = ++went; paused = true; lift(); disarm(); fx.clear(); index = i; const seed = (Math.random() * 1e9) | 0, level = i < 0 ? endless(w, seed) : LEVELS[i]; world = level.world; let pics;
  try { pics = await loadPics(WORLDS[world].id); } catch { ui.toast('This branch could not be reached. Are you offline?'); return leave('map'); }
  if (turn !== went) return; game = new Game(level, i < 0 ? seed : 1000 + i, pics); window.sandbank = { game, view };
  view.world(WORLDS[world]); ended = acc = 0; paused = false; ui.show('play', game); fit(); ui.hud(game); crab.mood('idle'); crab.play('wave');
}
function leave(screen) { went++; paused = true; game = null; lift(); disarm(); fx.clear(); ui.show(screen); }

// ---- rubbing ----
// Every finger takes all the sand it touches, along the exact path it went. It may start anywhere on the vault, or slide in from outside.
const fingers = new Map(), stage = $('#stage'); stage.style.touchAction = 'none'; // or the browser takes the swipe for scrolling
const spot = e => { const r = canvas.getBoundingClientRect(); return { x: (e.clientX - r.left) / r.width * GW, y: (e.clientY - r.top) / r.height * GH }; };
// The colour here, or the nearest one (for Pinch's claw).
function pick(x, y) { for (const d of [0, 6, 12, 20]) for (let a = 0; a < (d ? 8 : 1); a++) { const c = game.colorAt(Math.round(x + Math.cos(a * .785) * d), Math.round(y + Math.sin(a * .785) * d)); if (c) return c; } return 0; }
stage.addEventListener('pointerdown', e => {
  if (!game || paused || game.state !== 'play') return; e.preventDefault(); const p = spot(e); if (arming) return aim(p, e);
  try { stage.setPointerCapture(e.pointerId); } catch {} const f = { ...p, px: p.x, py: p.y, path: [], down: true }; fingers.set(e.pointerId, f); brush = f;
});
stage.addEventListener('pointermove', e => {
  const f = fingers.get(e.pointerId);
  if (f) { const all = e.getCoalescedEvents?.() || []; for (const q of all.length ? all : [e]) f.path.push(spot(q)); Object.assign(f, f.path.at(-1)); brush = f; }
  else if (e.pointerType === 'mouse' && game && !paused) brush = { ...spot(e), down: false };
});
// A lifted finger still finishes its last bit of path, but nothing that comes after counts as the same stroke.
const up = e => { const f = fingers.get(e.pointerId); if (!f) return; f.gone = true; fingers.delete(e.pointerId); fingers.set(f, f); if (brush === f) brush = null; };
addEventListener('pointerup', up); addEventListener('pointercancel', up); stage.addEventListener('pointerleave', e => { if (!fingers.has(e.pointerId)) brush = null; });
function lift() { fingers.clear(); brush = null; }
// Once per tick, so it takes the same amount on every phone. Holding still keeps nibbling.
function rub() {
  for (const [id, f] of fingers) {
    let n = 0; const way = f.path.length ? f.path : [{ x: f.px, y: f.py }];
    for (const q of way) { n += game.rub(f.px, f.py, q.x, q.y); f.px = q.x; f.py = q.y; }
    f.path = []; if (n) shake = Math.max(shake, .12); if (f.gone) fingers.delete(id);
  }
}

// ---- tools ----
function arm(id) {
  if (!game || paused || game.state !== 'play') return; if (arming === id) return disarm(); disarm();
  if (game.charge[id] < 1) { ui.toast(`${TOOLS[id].name} charges up as sand is paid in.`); return; }
  if (id !== 'pinch') { if (game.use(id)) { crab.play('pinch'); if (id === 'tilt') shake = .8; } return; }
  arming = id; document.body.dataset.tool = id; $(`#tools [data-tool="${id}"]`)?.classList.add('armed'); ui.toast('Tap the colour Pinch should take.');
}
function disarm() { arming = null; delete document.body.dataset.tool; document.querySelectorAll('#tools .armed').forEach(b => b.classList.remove('armed')); }
function aim(p, e) { const x = Math.floor(p.x), y = Math.floor(p.y); if (!pick(x, y)) return; disarm(); $('#toast').classList.remove('on'); snatch(e.clientX, e.clientY, () => { if (game?.use('pinch', x, y)) shake = .9; }); }
// Pinch's claw comes down, takes the patch and leaves. However low it reaches, his arm goes all the way up.
function snatch(x, y, take) {
  crab.play('pinch', .2); const own = claw.open.naturalWidth && claw.shut.naturalWidth, w = canvas.clientWidth * .34, h = w * (own ? 1200 / 440 : 1), el = document.createElement('div'), im = new Image();
  im.src = own ? claw.open.src : 'assets/ui/tool-pinch.webp'; im.style.cssText = `display:block;width:${w}px;height:${h}px`; el.append(im);
  el.style.cssText = `position:fixed;left:${x - w * .516}px;top:0;z-index:35;pointer-events:none;transform:translateY(-110%)`;
  if (own) { const arm = document.createElement('i'); arm.style.cssText = `position:absolute;left:0;bottom:calc(100% - 1px);width:100%;height:${innerHeight}px;background:url(${claw.arm.src}) bottom/100% auto repeat-y`; el.append(arm); }
  document.body.append(el); const up = { transform: `translateY(${-h * 1.1}px)` }, down = { transform: `translateY(${y - h * (own ? .907 : .6)}px)` };
  el.animate([up, down], { duration: 300, easing: 'cubic-bezier(.2,.9,.3,1.1)', fill: 'forwards' }).onfinish = () => { if (own) im.src = claw.shut.src; take(); el.animate([down, down, up], { duration: 460, easing: 'ease-in', fill: 'forwards' }).onfinish = () => el.remove(); };
}

// ---- what happens in the vault ----
const center = el => { const r = el.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; };
let nopes = 0;
function events() {
  const r = canvas.getBoundingClientRect(), k = r.width / GW, sand = WORLDS[world].sand, tones = c => sand[c - 1] ?? ['#777', '#aaa', '#ddd'];
  for (const e of game.sim.events.splice(0)) {
    const x = r.left + (e.x ?? GW / 2) * k, y = r.top + (e.y ?? GH) * k;
    if (e.t === 'rub') { if (Math.random() < .5) fx.spark(x + (Math.random() - .5) * 24 * k, y + (Math.random() - .5) * 24 * k, tones(e.color)[1 + (Math.random() * 2 | 0)], .25); }
    else if (e.t === 'pour') { const m = ui.mouth?.(e.id ?? e.dock); if (m) fx.pour(x, r.bottom, m, tones(e.color), e.n); }
    else if (e.t === 'full') { const m = ui.mouth?.(e.id ?? e.dock); if (m) { for (let i = 0; i < 22; i++) fx.spark(m.x + (Math.random() - .5) * m.w, m.y, tones(e.color)[2], .8); ui.float('Paid in', m.x, m.y - 14, tones(e.color)[2]); } crab.play('cheer'); }
    else if (e.t === 'nope') { // packed sand: a dry little puff, and the first few times a word on where to start
      for (let i = 0; i < 5; i++) fx.spark(x + (Math.random() - .5) * 20 * k, y + (Math.random() - .5) * 20 * k, '#e9dcc3', .2);
      if (fingers.size && nopes++ < 3) ui.float('Dig from an open edge', x, y - 18, '#fff3d6');
    }
    else if (e.t === 'break') { shake = Math.max(shake, Math.min(.9, .25 + e.n / 5000)); fx.dust?.(x, y, 60 * k, '#e9dcc3'); }
    else if (e.t === 'shown') { crab.play('cheer'); }
    else if (e.t === 'free') { for (let i = 0; i < 26; i++) fx.spark(x, y, i % 3 ? '#ffd978' : '#fff6dc', .9); ui.float(THINGS[e.type].name, x, y - 26 * k); }
    else if (e.t === 'gift') { // a treasure reached the counter: show it, say what it does, and send it to where it does it
      const from = { x, y: r.bottom - 52 * k }, i = game.things.findIndex(g => g.type === e.type), tools = e.kind === 'tools' ? Object.keys(TOOLS) : e.tool ? [e.tool] : [], to = tools.length ? tools.map(t => $(`#tools [data-tool="${t}"] i`)) : [document.querySelectorAll('#goals .thing')[i] ?? $('#goals')];
      for (const el of to) fx.send(art[e.type], from, center(el), THINGS[e.type].w * k, () => el.animate?.([{ transform: 'scale(1.35)' }, { transform: 'scale(1)' }], { duration: 300 }), .95);
      ui.gift(THINGS[e.type].name, e.kind === 'color' ? `${WORLDS[world].colors[e.color - 1]} paid in` : e.kind === 'all' ? 'Counter cleared' : e.kind === 'tools' ? 'All tools charged' : `${TOOLS[e.tool].name} charged`, from.x, from.y - THINGS[e.type].h * k * 1.3, e.color && e.kind === 'color' ? tones(e.color)[2] : '#ffe9b0');
      shake = Math.max(shake, .7); crab.play('cheer');
    }
    else if (e.t === 'star') { ui.dropStar(e.left); }
  }
}

// Only scraps are left of the picture and nobody finds them: point at one.
let still = 0, rest = 0;
function scraps() {
  const s = game.sim, n = s.size(s.layer, true); still = n && n === rest && s.rest < .08 && game.fill < .5 && game.state === 'play' ? still + 1 : 0; rest = n; if (still < 4) return; still = -2;
  const at = s.a.indexOf(10), r = canvas.getBoundingClientRect(), k = r.width / GW, x = r.left + (at % GW) * k, y = r.top + (at / GW | 0) * k; for (let i = 0; i < 24; i++) fx.spark(x, y + 10, i % 3 ? '#ffd978' : '#fff6dc', .8); ui.float('Some left here', x, y - 4, '#fff3d6');
}

function frame(now) {
  requestAnimationFrame(frame); const dt = Math.min(.1, (now - last) / 1000 || 0); last = now; crab.tick(dt); fx.draw(dt); if (!game) return;
  if (!paused) {
    acc = Math.min(acc + dt, STEP * 4); while (acc >= STEP) { acc -= STEP; if (game.state === 'play') rub(); game.step(); if (game.sim.t % 60 === 0) scraps(); }
    events(); ui.hud(game); crab.mood(game.danger > .6 && game.state === 'play' ? 'worry' : 'idle');
    if (game.state !== 'play') { lift(); disarm(); if (!ended && game.state === 'won') party(); ended += dt; if (ended > (game.state === 'won' ? 2.2 : .9)) { paused = true; ui.show(game.state, Object.assign(game, { index })); } }
  }
  shake = Math.max(0, shake - dt * 3.2); const tilt = (game.sim.tiltNow || 0) * 5, s = shake * shake * 3;
  $('#stage').style.transform = tilt || s > .02 ? `translate(${(Math.random() - .5) * s}px,${(Math.random() - .5) * s}px) rotate(${tilt}deg)` : '';
  view.draw(game.sim, now / 1000, { brush: paused ? null : brush, danger: game.danger, limit: game.limit });
}
function party() { crab.play('cheer'); const r = canvas.getBoundingClientRect(), s = WORLDS[world].sand; for (let i = 0; i < 160; i++) setTimeout(() => fx.spark(r.left + Math.random() * r.width, r.top + r.height * (.2 + Math.random() * .6), s[Math.random() * s.length | 0][2], 1.5), i * 9); }

document.addEventListener('visibilitychange', () => { if (document.hidden && game && !paused && game.state === 'play') { paused = true; lift(); ui.show('pause', game); } });
addEventListener('keydown', e => { if (e.key === 'Escape') arming ? disarm() : game && !paused && game.state === 'play' && (paused = true, lift(), ui.show('pause', game)); });
addEventListener('contextmenu', e => e.preventDefault());

ui.show('title'); fit(); requestAnimationFrame(frame);
setTimeout(() => (window.requestIdleCallback || setTimeout)(() => game || warmUp?.()), 1200); // the sand's code gets fast while nobody is waiting for it
if ('serviceWorker' in navigator && location.protocol === 'https:') navigator.serviceWorker.register('sw.js');
