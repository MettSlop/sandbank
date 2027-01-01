// Wires rules, picture and interface together.
import { WORLDS, CELL, COLS, GW, GH, THINGS, TOOLS } from './data.js';
import { Game } from './rules.js';
import { LEVELS, endless } from './levels.js';
import { SandView } from './render.js';
import { UI } from './ui.js';
import { Crab } from './crab.js';
import { Fx } from './fx.js';

const $ = s => document.querySelector(s), STEP = 1 / 60;
let game = null, index = 0, paused = true, hold = null, arming = null, acc = 0, last = 0, ended = 0, shake = 0;

const ui = new UI({
  play: i => start(i), endless: w => start(-1, w), retry: () => start(index), next: () => start(Math.min(index + 1, LEVELS.length - 1)),
  second: () => { game.second(); ended = 0; paused = false; ui.show('play', game); crab.play('pinch'); },
  home: () => leave('title'), map: () => leave('map'), pause: () => { paused = true; letGo(); ui.show('pause', game); }, resume: () => { paused = false; ui.show('play', game); },
  tool: id => arm(id),
});
const canvas = $('#sand'), view = new SandView(canvas), crab = new Crab($('#crab')), fx = new Fx();
const art = Object.fromEntries(Object.keys(THINGS).map(k => { const im = new Image(); im.src = `assets/vault/${k}.webp`; return [k, im]; }));
const claw = { open: new Image(), shut: new Image() }; claw.open.src = 'assets/crab/claw-open.webp'; claw.shut.src = 'assets/crab/claw-shut.webp';

function fit() { ui.layout(); const r = canvas.getBoundingClientRect(); if (r.width) { view.resize(r.width, r.height, Math.min(devicePixelRatio || 1, 3)); tray(true); } }
addEventListener('resize', fit); addEventListener('orientationchange', () => setTimeout(fit, 200));

function start(i, world = 0) {
  index = i; const level = i < 0 ? endless(world, (Math.random() * 1e9) | 0) : LEVELS[i];
  game = new Game(level, i < 0 ? (Math.random() * 1e9) | 0 : 1000 + i); window.__game = game;
  view.world(WORLDS[level.world]); fx.clear(); letGo(); disarm(); ended = 0; acc = 0; paused = false;
  ui.show('play', game); fit(); ui.hud(game); crab.mood('idle'); crab.play('wave');
}
function leave(screen) { paused = true; game = null; letGo(); disarm(); fx.clear(); ui.show(screen); }

// ---- tray ----
const shown = [null, null, null];
function tray(force) {
  if (!game) return;
  document.querySelectorAll('#tray .slot').forEach((el, i) => {
    const p = game.tray[i]; if (shown[i] === p && !force) return; const fresh = shown[i] !== p; shown[i] = p;
    el.querySelector('canvas')?.remove(); el.classList.toggle('empty', !p); if (!p) return;
    const r = el.getBoundingClientRect(), px = Math.min((r.width - 14) / Math.max(p.w, 3), (r.height - 14) / Math.max(p.h, 3), block());
    const c = view.pieceImage(p, Math.max(8, px)); c.style.cssText = `width:${p.w * px}px;height:${p.h * px}px;pointer-events:none`; if (fresh) c.className = 'pop'; el.append(c);
  });
}
const block = () => canvas.getBoundingClientRect().width / COLS;

// ---- dragging ----
function grab(i, e) {
  const p = game?.tray[i]; if (!p || paused || game.state !== 'play') return; disarm(); letGo();
  const px = block(), c = view.pieceImage(p, px); c.style.cssText = `position:fixed;left:0;top:0;width:${p.w * px}px;height:${p.h * px}px;pointer-events:none;z-index:30;will-change:transform;filter:drop-shadow(0 10px 10px #0007)`;
  document.body.append(c); document.querySelectorAll('#tray .slot')[i].classList.add('held');
  hold = { i, p, c, px, id: e.pointerId, up: e.pointerType === 'mouse' ? 0 : p.h * px / 2 + 46, s: .6 }; move(e);
}
function move(e) {
  if (!hold || e.pointerId !== hold.id) return; const { p, px, c, up } = hold, r = canvas.getBoundingClientRect();
  hold.x = e.clientX - p.w * px / 2; hold.y = e.clientY - up - p.h * px / 2; c.style.transform = `translate(${hold.x}px,${hold.y}px)`;
  const g = GW / r.width, cx = hold.x + p.w * px / 2, cy = hold.y + p.h * px / 2; let spot = null;
  if (cx > r.left - px && cx < r.right + px && cy > r.top - px * 2.5 && cy < r.bottom) {
    const gx = Math.max(0, Math.min(GW - p.w * CELL, Math.round((hold.x - r.left) * g))); let gy = Math.max(0, Math.min(GH - p.h * CELL, Math.round((hold.y - r.top) * g)));
    while (gy > 0 && !game.sim.fits(p, gx, gy)) gy--;       // into the sand? slide up until it's free
    if (game.sim.fits(p, gx, gy)) { let to = gy; while (to < GH - p.h * CELL && game.sim.fits(p, gx, to + 1)) to++; spot = { gx, gy, to }; }
  }
  hold.spot = spot; c.style.opacity = spot ? 1 : .75;
}
function drop(e) {
  if (!hold || e.pointerId !== hold.id) return; move(e); const { i, p, spot } = hold;
  if (spot && game.place(i, spot.gx, spot.gy)) { letGo(); tray(); ui.hud(game); return; }
  const c = hold.c, s = document.querySelectorAll('#tray .slot')[i].getBoundingClientRect(); hold.c = null; letGo();
  c.style.transition = 'transform .22s cubic-bezier(.3,1.3,.6,1),opacity .22s'; c.style.transform = `translate(${s.left + s.width / 2 - p.w * hold0(p) / 2}px,${s.top + s.height / 2 - p.h * hold0(p) / 2}px) scale(.6)`; c.style.opacity = 0; setTimeout(() => c.remove(), 240);
}
const hold0 = () => block();
function letGo() { hold?.c?.remove(); hold = null; document.querySelectorAll('#tray .slot.held').forEach(s => s.classList.remove('held')); }
$('#tray').addEventListener('pointerdown', e => { const s = e.target.closest('.slot'); if (!s) return; e.preventDefault(); grab([...document.querySelectorAll('#tray .slot')].indexOf(s), e); });
addEventListener('pointermove', move); addEventListener('pointerup', drop); addEventListener('pointercancel', () => letGo());

// ---- tools ----
function arm(id) {
  if (!game || paused || game.state !== 'play') return; if (arming === id) return disarm(); disarm();
  if (game.charge[id] < 1) { ui.toast(`${TOOLS[id].name} charges up as you clear sand.`); return; }
  if (id === 'swap') { if (game.use('swap')) { tray(); ui.hud(game); crab.play('pinch'); } return; }
  arming = id; document.body.dataset.tool = id; $(`#tools [data-tool="${id}"]`)?.classList.add('armed');
  ui.toast(id === 'tilt' ? 'Tap the side the sand should slide to.' : 'Tap the colour Pinch should take.');
}
function disarm() { arming = null; delete document.body.dataset.tool; document.querySelectorAll('#tools .armed').forEach(b => b.classList.remove('armed')); }
canvas.addEventListener('pointerdown', e => {
  if (!arming || !game) return; e.preventDefault(); const r = canvas.getBoundingClientRect(), x = Math.floor((e.clientX - r.left) / r.width * GW), y = Math.floor((e.clientY - r.top) / r.height * GH), id = arming;
  if (id === 'tilt') { if (game.use('tilt', x, x < GW / 2 ? -1 : 1)) disarm(); ui.hud(game); return; }
  const c = game.sim.c[y * GW + x]; if (!(c >= 1 && c <= 7)) return; disarm(); snatch(e.clientX, e.clientY, () => { if (game?.use('pinch', x, y)) { shake = 1; ui.hud(game); } });
});
// Pinch's claw comes down, takes the lump and leaves.
function snatch(x, y, take) {
  crab.play('pinch'); const im = new Image(), w = block() * 3.4; im.src = claw.open.src; im.style.cssText = `position:fixed;left:${x - w / 2}px;top:0;width:${w}px;z-index:35;pointer-events:none;transform:translateY(-110%)`; document.body.append(im);
  const h = () => im.getBoundingClientRect().height || w * 2, k = [{ transform: 'translateY(-110%)' }, { transform: `translateY(${y - h() + w * .2}px)` }];
  im.animate(k, { duration: 300, easing: 'cubic-bezier(.2,.9,.3,1.1)', fill: 'forwards' }).onfinish = () => { im.src = claw.shut.src; take(); im.animate([k[1], k[1], k[0]], { duration: 460, easing: 'ease-in', fill: 'forwards' }).onfinish = () => im.remove(); };
}

// ---- what happens in the vault ----
const center = el => { const r = el.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; };
function events() {
  const r = canvas.getBoundingClientRect(), k = r.width / GW, at = (x, y) => [r.left + x * k, r.top + y * k], sand = WORLDS[game.level.world].sand;
  for (const e of game.sim.events.splice(0)) {
    const [x, y] = at(e.x ?? GW / 2, e.y ?? GH / 2);
    if (e.t === 'gone') fx.spark(x, y, sand[e.color - 1]?.[2] ?? '#cfd4da');
    else if (e.t === 'land') { fx.dust(x, y, block() * 2, sand[(e.colors?.[0] ?? 1) - 1]?.[1] ?? '#ddd'); shake = Math.max(shake, .35); }
    else if (e.t === 'clear') { shake = Math.max(shake, .7 + .3 * e.combo); crab.play('cheer'); ui.float(e.combo > 1 ? `Interest ×${e.combo}` : `+${e.n}`, x, y, sand[e.color - 1]?.[2] ?? '#fff'); }
    else if (e.t === 'got') { const i = game.goals.findIndex(g => g.kind === 'thing' && g.type === e.type), el = $('#goals').children[i] ?? $('#goals'); fx.send(art[e.type], { x, y }, center(el), THINGS[e.type].w * k, () => { el.animate?.([{ transform: 'scale(1.25)' }, { transform: 'scale(1)' }], { duration: 260 }); }); crab.play('cheer'); }
  }
}

function frame(now) {
  requestAnimationFrame(frame); const dt = Math.min(.1, (now - last) / 1000 || 0); last = now; crab.tick(dt); fx.draw(dt); if (!game) return;
  if (!paused) {
    acc = Math.min(acc + dt, STEP * 4);
    while (acc >= STEP) { acc -= STEP; game.step(); }
    events(); tray(); ui.hud(game); crab.mood(game.danger > .55 && game.state === 'play' ? 'worry' : 'idle');
    if (game.state !== 'play') { letGo(); disarm(); ended += dt; if (!ended0 && game.state === 'won') { crab.play('cheer'); } ended0 = true; if (ended > (game.state === 'won' ? 2.6 : .9)) { paused = true; ui.show(game.state, Object.assign(game, { index })); } } else ended0 = false;
  }
  shake = Math.max(0, shake - dt * 3.2); const tilt = (game.sim.tiltNow || 0) * 5, s = shake * shake * 3;
  $('#stage').style.transform = tilt || s ? `translate(${(Math.random() - .5) * s}px,${(Math.random() - .5) * s}px) rotate(${tilt}deg)` : '';
  const g = hold?.spot; view.draw(game.sim, now / 1000, { ghost: g && { piece: hold.p, gx: g.gx, gy: g.to, ok: true }, danger: game.danger });
}
let ended0 = false;
document.addEventListener('visibilitychange', () => { if (document.hidden && game && !paused && game.state === 'play') { paused = true; letGo(); ui.show('pause', game); } });
addEventListener('keydown', e => { if (e.key === 'Escape') arming ? disarm() : game && !paused && (paused = true, ui.show('pause', game)); });
addEventListener('contextmenu', e => e.preventDefault());

ui.show('title'); fit(); requestAnimationFrame(frame);
if ('serviceWorker' in navigator && location.protocol === 'https:') navigator.serviceWorker.register('sw.js');
