// The game: which buckets come when, tools, winning and losing. Knows nothing about the screen.
import { GW, GH, PH, LIMIT, WORLDS, TOOLS, THINGS } from './data.js';
import { Sim } from './sim.js';
import { unpack } from './pics.js';

const P = GW * PH, Z = GW / 120;
export const ROOM = (GH - LIMIT) * GW;                 // this much sand may wait on the counter
const AWAY = 34;                                       // ticks between two buckets
const random = seed => { let r = seed >>> 0; return () => { let t = r = (r + 0x6D2B79F5) >>> 0; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };
const SAND = Uint8Array.from({ length: 19 }, (_, k) => (k + 2) / 3 | 0); // picture value -> colour

// ---------------------------------------------------------------- planning the buckets
// A quick, coarse stand-in for the real thing: which colours can be seen, and what appears when sand goes. One dot is Q x Q grains.
const Q = GW / 60, W = 60, H = PH / Q, M = W * H;
const coarse = pic => { const a = new Uint8Array(M); for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) a[y * W + x] = SAND[pic[(y * Q + (Q >> 1)) * GW + x * Q + (Q >> 1)]]; return a; };
class Dig {
  constructor(layers, rnd) {
    this.L = layers; this.rnd = rnd; this.top = new Uint8Array(M); this.see = new Uint8Array(M); this.at = new Int32Array(M); this.now = 0; this.list = new Int32Array(M); this.seen = new Int32Array(8); this.all = new Int32Array(8); this.left = 0;
    for (const l of layers) for (let i = 0; i < M; i++) if (l[i]) { this.all[l[i]]++; this.left++; } for (let i = 0; i < M; i++) this.next(i, 0);
  }
  next(i, d) { const L = this.L; while (d < L.length && !L[d][i]) d++; this.top[i] = d; const k = this.see[i] = d < L.length ? L[d][i] : 0; this.seen[k]++; }
  // Rubs up to m dots of colour k, patch by patch, beginning somewhere.
  take(k, m) {
    const { see, at, list } = this, now = ++this.now; let n = 0, from = this.rnd() * M | 0;
    for (let q = 0; q < M && n < m; q++, from = from + 1 < M ? from + 1 : 0) {
      if (see[from] !== k || at[from] === now) continue; let end = 0; at[from] = now; list[end++] = from;
      for (let h = 0; h < end && n < m; h++, n++) { const i = list[h], x = i % W; for (const j of [i - W, i + W, x ? i - 1 : -1, x < W - 1 ? i + 1 : -1]) if (j >= 0 && j < M && see[j] === k && at[j] !== now) { at[j] = now; list[end++] = j; } this.seen[k]--; this.next(i, this.top[i] + 1); at[i] = now; }
    }
    this.all[k] -= n; this.left -= n; return n;
  }
}
// Plays the pictures through once and notes what fills up in which order. So there is always at least one good way.
function buckets(layers, size, twist, rnd) {
  const dig = new Dig(layers, rnd), acc = new Int32Array(8), out = [];
  while (dig.left) {
    let sum = 0; const w = [0]; for (let k = 1; k < 7; k++) { const v = dig.seen[k]; sum += w[k] = !v ? 0 : v * (acc[k] ? 1.6 : 1) * (v < size * .3 && dig.all[k] > v ? .15 : 1); }
    let r = rnd() * sum, k = 1; while (k < 6 && (r -= w[k]) >= 0) k++; while (!dig.seen[k]) k = k % 6 + 1;
    let a = Math.min(dig.seen[k], Math.max(size * .17, Math.round(size * (.7 + .6 * rnd())) - acc[k])); if (dig.seen[k] - a < size * .25) a = dig.seen[k];
    acc[k] += dig.take(k, a); if (acc[k] < size * .6 && dig.all[k]) continue;
    const old = acc[k] < size * .25 && out.findLast(b => b.color === k); if (old) old.need += acc[k]; else out.push({ color: k, need: acc[k], have: 0, chained: 0, hidden: false }); acc[k] = 0;
  }
  for (let i = 0; i < out.length - 1; i++) if (rnd() < twist) { const j = Math.min(out.length - 1, i + 1 + (rnd() * (1 + 3 * twist) | 0)); [out[i], out[j]] = [out[j], out[i]]; }
  return out;
}
function queues(list, { docks, hide, chain }, rnd) {
  const load = Array(docks).fill(0), out = load.map(() => []); list.forEach((b, i) => { const d = i < docks ? i : load.indexOf(Math.min(...load)); load[d] += b.need; if (out[d].length && rnd() < hide) b.hidden = true; out[d].push(b); });
  for (let n = 0, t = 0; n < chain && t < 60; t++) { const q = out[rnd() * docks | 0], i = rnd() * Math.min(q.length, 6) | 0, b = q[i]; if (b && !b.chained && (i || !n) && !out.some(o => [i - 1, i, i + 1].some(j => o[j]?.chained))) { b.chained = 1 + (rnd() * 2.4 | 0); b.hidden = false; n++; } }
  return out;
}
// How full the counter gets at worst (1 = lost). plan: rubs just what fits and digs towards what comes next. Otherwise: rubs any colour with a bucket, always a bit too long, and digs anywhere when there is none.
function mess(layers, docks, rnd, plan) {
  const dig = new Dig(layers, rnd), room = ROOM / Q / Q, q = docks.map(d => d.map(b => ({ ...b }))), wait = new Int32Array(8); let peak = 0, last = 0;
  const done = b => { for (const d of q) if (d[0] === b) d.shift(); for (const d of q) if (d[0]?.chained) d[0].chained--; };
  const rub = (k, n) => { wait[k] += dig.take(k, n); for (let go = true; go;) { go = false; for (const d of q) { const b = d[0]; if (!b || b.chained || !wait[b.color]) continue; const n = Math.min(wait[b.color], b.need); wait[b.color] -= n; b.need -= n; if (!b.need) { done(b); go = true; } } } let sum = 0; for (let k = 1; k < 7; k++) sum += wait[k]; peak = Math.max(peak, sum); };
  for (let guard = 0; guard < 4000 && dig.left; guard++) {
    const up = q.map(d => d[0]).filter(Boolean); if (up.length && up.every(b => b.chained)) { up.sort((a, b) => a.chained - b.chained)[0].chained = 0; rub(up[0].color, 0); continue; }
    const can = up.filter(b => !b.chained && dig.seen[b.color]);
    if (can.length) { const b = plan ? can.sort((a, b) => a.need - b.need)[0] : can.find(b => b.color === last) || can[rnd() * can.length | 0]; last = b.color; rub(b.color, plan ? b.need : b.need + M * (.03 + rnd() * .05)); continue; }
    let best = 0, soon = 1e9; for (let k = 1; k < 7; k++) { if (!dig.seen[k]) continue; const big = dig.seen[k] / M * 40; let s = plan ? 60 - big : rnd(); if (plan) for (const d of q) d.forEach((b, i) => { if (b.color === k && !b.hidden) s = Math.min(s, i * 10 - big); }); if (s < soon) { soon = s; best = k; } }
    if (!best) break; rub(best, M * (plan ? .027 : .04));
  }
  return peak / room;
}
// Queues that suit the level, with the real numbers of grains.
// o: { docks, size (a bucket, in % of a full picture), mess, hide, chain }. mess: how full the counter gets for somebody who just rubs along; a player who looks ahead stays far below.
export function deal(layers, o, seed) {
  const L = layers.map(coarse), want = o.mess ?? .5, real = new Int32Array(8); let best = null; o = { docks: 3, hide: 0, chain: 0, size: 8, ...o }; for (const l of layers) for (let i = 0; i < P; i++) real[SAND[l[i]]]++;
  for (let t = 0; t < 24; t++) {
    const rnd = random(seed * 31 + t * 977), docks = queues(buckets(L, M * o.size / 100, t % 4 * .12 + want * .2, rnd), o, rnd); let naive = 0; for (let n = 0; n < 4; n++) naive += mess(L, docks, rnd, false) / 4;
    const smart = mess(L, docks, rnd, true), off = Math.abs(naive - want) + Math.max(0, smart - .6) * 9; if (!best || off < best.off) best = { off, docks, mess: naive, smart }; if (off < .03) break;
  }
  for (let k = 1; k < 7; k++) { // dots to grains, to the last one
    const mine = best.docks.flat().filter(b => b.color === k); let left = real[k]; if (!left) { best.docks = best.docks.map(d => d.filter(b => b.color !== k)); continue; }
    if (!mine.length) { const b = { color: k, need: 0, have: 0, chained: 0, hidden: false }, d = best.docks.reduce((a, d) => d.length < a.length ? d : a); d.splice(d.length >> 1, 0, b); mine.push(b); }
    const sum = mine.reduce((a, b) => a + b.need, 0) || 1; mine.forEach((b, i) => { b.need = i === mine.length - 1 ? left : Math.min(left, Math.max(1, Math.round(b.need / sum * real[k]))); left -= b.need; });
  }
  best.docks = best.docks.map(d => d.filter(b => b.need > 0)); return best;
}

// A made-up picture, for when the real one isn't there.
export function dummy(seed) {
  const rnd = random(seed * 77 + 5), a = new Uint8Array(P), blobs = Array.from({ length: 16 }, () => [rnd() * GW, rnd() * PH, (10 + rnd() * 24) * Z, 1 + (rnd() * 5 | 0)]), sky = 1 + (rnd() * 6 | 0), land = 1 + (sky + (rnd() * 4 | 0)) % 6;
  for (let y = 0; y < PH; y++) for (let x = 0; x < GW; x++) { let k = y > (74 + Math.sin(x / 15 / Z + seed) * 12) * Z ? land : sky, t = 1; for (const [X, Y, R, K] of blobs) { const d = Math.hypot(x - X, y - Y); if (d < R) { k = K; t = d > R - 2.5 * Z ? 0 : x - X + y - Y < -R * .6 ? 2 : 1; } } a[y * GW + x] = (k - 1) * 3 + t + 1; }
  return a;
}
// Brass in front of the picture, on the 120 x 168 drawing board: ['peg',x,y,r] ['rod',x1,y1,x2,y2,thickness]
const brass = list => (px, py) => list.some(([kind, ...a]) => {
  const x = (px + .5) / Z, y = (py + .5) / Z; if (kind === 'peg') return Math.hypot(x - a[0], y - a[1]) <= a[2];
  const [x1, y1, x2, y2, t] = a, dx = x2 - x1, dy = y2 - y1, k = Math.max(0, Math.min(1, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy || 1))); return Math.hypot(x - x1 - k * dx, y - y1 - k * dy) <= t / 2;
});

// ---------------------------------------------------------------- the game
export class Game {
  // pics: what's in assets/pics/<world>.json, { name: { title, rle } }
  constructor(level, seed = 1, pics = {}) {
    this.level = level; this.seed = seed; this.pics = pics; this.rnd = random(seed * 7919 + 17); this.rules = { docks: 3, size: 8, mess: .2, hide: 0, chain: 0, ...level.deal };
    this.names = level.endless ? this.shuffle(Object.keys(pics).length ? Object.keys(pics) : ['a', 'b', 'c', 'd']) : level.pics; this.hung = 0;
    const layers = (level.endless ? [0, 1] : this.names).map(() => this.picture()), sim = this.sim = new Sim({ gravity: WORLDS[level.world].gravity, seed: seed + 1, layers, docks: this.rules.docks });
    if (level.mask) sim.walls(brass(level.mask));
    if (level.wet) { const top = PH * (1 - level.wet); for (let y = 0; y < PH; y++) for (let x = 0; x < GW; x++) if (sim.pc[y * GW + x] && y > top + (Math.sin(x / 11 / Z + seed) * 4 + Math.sin(x / 5 / Z) * 1.5) * Z) sim.pw[y * GW + x] = 1; } // the tide has been in
    this.things = []; for (const t of level.things || []) this.bury(...(Array.isArray(t) ? t : [t]));
    const plan = deal(layers, this.rules, level.seed ?? (level.endless ? seed : level.n * 7 + level.world * 100)); this.plan = plan;
    this.docks = plan.docks.map(q => ({ color: 0, need: 0, have: 0, chained: 0, hidden: false, away: 0, queue: q })); for (const d of this.docks) this.next(d);
    this.total = this.left = sim.picLeft; this.score = 0; this.full = 0; this.streak = 0; this.lastFull = -999; this.used = { pinch: 0, tilt: 0, swap: 0 }; this.found = 0;
    this.charge = { pinch: 0, tilt: .5, swap: 1, ...level.charge }; this.fill = 0; this.peak = 0; this.danger = 0; this.over = 0; this.state = 'play'; this.stars = 0; this.rescued = false; this.par = level.par || [.5, .8];
    sim.take = (dock, color, glow) => this.take(dock, color, glow); sim.events.length = 0; this.route();
  }
  shuffle(a) { for (let i = a.length - 1; i > 0; i--) { const j = this.rnd() * (i + 1) | 0; [a[i], a[j]] = [a[j], a[i]]; } return a; }
  picture() { const n = this.hung++, p = this.pics[this.names[n % this.names.length]]; return p ? unpack(p.rle) : dummy(this.level.world * 100 + this.level.n * 10 + n); }
  // Hides a treasure behind a picture, where it's covered best. depth 1 = behind the front one.
  bury(type, depth = 1) {
    const { w, h } = THINGS[type], sim = this.sim; let best = null; for (let t = 0; t < 30; t++) { const x = 4 * Z + this.rnd() * (GW - w - 8 * Z) | 0, y = 8 * Z + this.rnd() * (PH - h - 24 * Z) | 0, o = { x, y, w, h, depth }, near = sim.things.some(q => Math.abs(q.x - x) < 30 * Z && Math.abs(q.y - y) < 30 * Z), v = sim.covered(o) - (near ? .5 : 0); if (!best || v > best.v) best = { v, x, y }; }
    sim.addThing(type, best.x, best.y, depth); const g = this.things.find(g => g.type === type); if (g) g.need++; else this.things.push({ type, need: 1, have: 0 });
  }

  // ---- buckets ----
  // A dock keeps its object; the next bucket moves into it. away > 0: the full one is leaving.
  next(d) { const b = d.queue.shift() || { color: 0, need: 0, have: 0, chained: 0 }; d.color = b.color; d.need = b.need; d.have = b.have; d.chained = b.chained; d.hidden = false; d.away = 0; if (b.color && this.docks) this.sim.emit({ t: 'dock', dock: this.docks.indexOf(d) }); }
  route() {
    const open = [], glow = [], D = this.docks, all = D.map((d, i) => i); if (!D.some(d => d.color && (d.away || !d.chained))) { const d = D.filter(d => d.color).sort((a, b) => a.chained - b.chained)[0]; if (d) this.unchain(d, d.chained); } // never locked in
    for (let k = 1; k < 7; k++) {
      const up = all.filter(i => D[i].color === k && !D[i].away && D[i].have < D[i].need), free = up.filter(i => !D[i].chained);
      open[k] = free; glow[k] = free.length ? free : up.length ? up : all.filter(i => D[i].queue.some(b => b.color === k));
    }
    this.sim.route(open, glow);
  }
  unchain(d, n = 1) { if (!d.chained) return; d.chained = Math.max(0, d.chained - n); if (!d.chained) this.sim.emit({ t: 'open', dock: this.docks.indexOf(d) }); }
  // One grain wants out at dock i. Is there a bucket for it?
  take(i, color, glow) {
    let d = this.docks[i], b = null; const up = d => d.color === color && !d.away && d.have < d.need; if (i < 0) d = this.docks.find(d => up(d) || d.queue.some(b => b.color === color)); if (!d) return false;
    if (up(d) && (glow || !d.chained)) b = d; else if (glow) b = d.queue.find(b => b.color === color);
    if (!b) return false; b.have++; this.left--; this.score += .1 / Z / Z; for (const k in TOOLS) this.charge[k] = Math.min(1, this.charge[k] + 1 / TOOLS[k].cost);
    if (b.have >= b.need) {
      const t = this.sim.t; this.streak = t - this.lastFull < 200 ? this.streak + 1 : 1; this.lastFull = t; this.full++; this.score += 25 * this.streak; this.sim.emit({ t: 'full', dock: this.docks.indexOf(d), color, streak: this.streak, queued: b !== d });
      if (b === d) d.away = AWAY; else d.queue.splice(d.queue.indexOf(b), 1); for (const o of this.docks) if (o !== b) this.unchain(o); this.route();
    }
    return true;
  }

  // ---- what the player does ----
  // The colour you'd rub at x,y: the picture, or on the counter the sand lying there.
  colorAt(x, y) { x |= 0; y |= 0; if (x < 0 || x >= GW || y < 0 || y >= GH) return 0; const k = this.sim.c[y * GW + x]; return y < PH ? this.sim.pc[y * GW + x] : k < 7 ? k : 0; }
  rub(x0, y0, x1, y1) { return this.state === 'play' ? this.sim.rub(x0, y0, x1, y1) : 0; }
  use(tool, x, y) {
    if (this.state !== 'play' || !(this.charge[tool] >= 1)) return false; const sim = this.sim;
    if (tool === 'pinch') { if (!sim.pinch(x, y)) { sim.emit({ t: 'nope', x, y }); return false; } }
    else if (tool === 'tilt') { if (!sim.tilt()) { sim.emit({ t: 'nope', x: GW / 2, y: PH + 20 * Z }); return false; } }
    else if (tool === 'swap') { let n = 0; for (const d of this.docks) if (d.queue.length && !d.away) { d.queue.push({ color: d.color, need: d.need, have: d.have, chained: d.chained, hidden: false }); this.next(d); n++; } if (!n) return false; this.route(); }
    else return false;
    this.charge[tool] = 0; this.used[tool]++; return true;
  }
  // Too full: once per level the counter is cleared, every grain into its own bucket.
  second() { if (this.rescued || this.state !== 'lost') return false; this.rescued = true; this.state = 'play'; this.over = 0; this.sim.tilt(); return true; }

  // What will have to wait once everything in the air has landed: all loose sand that won't fit into the open buckets any more.
  coming() { let n = 0; for (let k = 1; k < 7; k++) { let over = this.sim.loose[k] - this.sim.glowing[k]; for (const d of this.docks) if (d.color === k && !d.away && !d.chained) over -= d.need - d.have; if (over > 0) n += over; } return n; }

  step() {
    const sim = this.sim; sim.step(); let moved = false;
    for (const d of this.docks) if (d.away && !--d.away) { this.next(d); moved = true; } if (moved) this.route();
    if (this.state !== 'play') return; if (this.things.length) this.treasure();
    this.fill = sim.waiting / ROOM; this.peak = Math.max(this.peak, Math.min(1, this.fill)); this.danger += (Math.max(0, Math.min(1, (this.coming() / ROOM - .3) / .7)) - this.danger) * .1;
    if (this.level.endless) { if (sim.t % 30 === 0) this.more(); }
    else if (!this.left && !this.docks.some(d => d.away)) { this.state = 'won'; this.danger = 0; this.stars = this.rescued ? 1 : this.peak <= this.par[0] ? 3 : this.peak <= this.par[1] ? 2 : 1; this.score = Math.round(this.score); return; }
    this.over = this.fill >= 1 ? this.over + 1 : 0; if (this.over > 60) { this.state = 'lost'; this.danger = 1; this.score = Math.round(this.score); }
  }
  // A treasure that gets to the floor fills the emptiest tool.
  treasure() { let n = 0; for (const g of this.things) n += g.have = this.sim.things.filter(o => o.type === g.type && o.got).length; if (n > this.found) { this.found = n; this.score += 100; const k = Object.keys(TOOLS).sort((a, b) => this.charge[a] - this.charge[b])[0]; this.charge[k] = 1; } }

  // Endless: as soon as only one picture is left, another one is hung behind it, with its own buckets.
  more() {
    const sim = this.sim; if (sim.count.filter(n => n.some(Boolean)).length > 1) return; const n = this.hung, pic = this.picture();
    const o = { ...this.rules, size: Math.max(5, this.rules.size - n * .2), mess: Math.min(.9, .2 + n * .05), hide: Math.min(.6, n * .07), chain: n > 4 ? 1 + n % 3 : 0 }, plan = deal([pic], o, this.seed + n), was = sim.picLeft; sim.lay(pic);
    const add = sim.picLeft - was; this.total += add; this.left += add; this.docks.forEach((d, i) => { d.queue.push(...plan.docks[i]); if (!d.color && !d.away) this.next(d); }); if (n % 2) this.bury(['coin', 'pearl', 'gem', 'shell', 'key'][n % 5], sim.layers.length - 1); this.route();
  }
}
