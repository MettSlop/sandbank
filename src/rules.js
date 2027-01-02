// The game: which buckets come when, the belt, tools, winning and losing. Knows nothing about the screen.
import { GW, GH, PH, LIMIT, WORLDS, TOOLS, THINGS } from './data.js';
import { Sim } from './sim.js';
import { unpack } from './pics.js';

const P = GW * PH, Z = GW / 120;
export const ROOM = (GH - LIMIT) * GW;                 // this much sand fits on the counter
export const REACH = 30 * Z / 2;                       // a bucket catches what lies this far to both sides of its middle
const SHOW = 3;                                        // so many waiting buckets are seen: their order stays as it is
const PITCH = 60, EDGE = 30;                           // closest distance between two buckets; how far out of sight one turns round
export const PAR = [.65, .85];                         // the counter's star lines: three stars if it never filled up to the first, two if it stayed under the second
const random = seed => { let r = seed >>> 0; return () => { let t = r = (r + 0x6D2B79F5) >>> 0; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };
const SAND = Uint8Array.from({ length: 19 }, (_, k) => (k + 2) / 3 | 0); // picture value -> colour

// ---------------------------------------------------------------- which buckets come
// Digs the pictures away from below on a coarse grid, the way one would, and notes which colour has filled a bucket when. One dot is Q x Q grains.
const Q = GW / 60, W = 60, H = PH / Q, M = W * H;
const coarse = pic => { const a = new Uint8Array(M); for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) a[y * W + x] = SAND[pic[(y * Q + (Q >> 1)) * GW + x * Q + (Q >> 1)]]; return a; };
// o: { belt (buckets on it), size (a bucket, in % of a picture), mix (0 = they come in the order that suits digging upwards, 1 = all over the place), hide, chain }
export function deal(layers, o, seed) {
  const rnd = random(seed * 31 + 7), size = M * o.size / 100, acc = new Int32Array(8), goal = [0, 1, 2, 3, 4, 5, 6, 7].map(() => size * (.75 + rnd() * .5)), out = [], real = new Int32Array(8), all = new Int32Array(8);
  const full = (k, last) => { const old = last && acc[k] < size * .35 && out.findLast(b => b.color === k); if (old) old.need += acc[k]; else out.push({ color: k, need: acc[k], have: 0, chained: 0, hidden: false }); acc[k] = 0; goal[k] = size * (.75 + rnd() * .5); };
  layers.forEach((pic, d) => {
    const g = coarse(pic); let left = 0; for (const k of g) if (k) { left++; all[k]++; } const some = left * .1, edge = []; for (let x = 0; x < W; x++) edge.push((H - 1) * W + x);
    while (left > some && edge.length) { // the next bite: a few places at the rim are looked at, and the one that suits an almost full bucket wins. Low places first
      let best = -1, top = -1e9; for (let n = 0; n < 9; n++) { const e = rnd() * edge.length | 0, i = edge[e]; if (!g[i]) { edge[e] = edge.at(-1); edge.pop(); if (!edge.length) break; continue; } const s = acc[g[i]] / goal[g[i]] + (i / W | 0) / H * .9 + rnd() * .3; if (s > top) { top = s; best = i; } } if (best < 0) continue;
      const X = best % W, Y = best / W | 0; for (let y = Math.max(0, Y - 3); y <= Math.min(H - 1, Y + 3); y++) for (let x = Math.max(0, X - 3); x <= Math.min(W - 1, X + 3); x++) { const i = y * W + x; if (!g[i] || (x - X) ** 2 + (y - Y) ** 2 > 11) continue; const k = g[i]; g[i] = 0; left--; if (++acc[k] >= goal[k]) full(k); for (const j of [i - W, x ? i - 1 : -1, x < W - 1 ? i + 1 : -1, i + W]) if (j >= 0 && j < M && g[j]) edge.push(j); }
    }
    for (const k of g) if (k) acc[k]++; for (let k = 1; k < 7; k++) { if (acc[k] >= goal[k]) full(k); if (acc[k] && !layers.slice(d + 1).some(l => l.some(v => SAND[v] === k))) full(k, true); }
  });
  for (let i = 0; i < out.length - 1; i++) if (rnd() < o.mix * 1.4) { const j = Math.min(out.length - 1, i + 1 + (rnd() * (1 + 7 * o.mix) | 0)); [out[i], out[j]] = [out[j], out[i]]; }
  for (const l of layers) for (let i = 0; i < P; i++) real[SAND[l[i]]]++;
  for (let k = 1; k < 7; k++) { // dots to grains, to the last one
    const mine = out.filter(b => b.color === k); let left = real[k]; if (left && !mine.length) { const b = { color: k, need: 1, have: 0, chained: 0, hidden: false }; out.push(b); mine.push(b); }
    const sum = mine.reduce((a, b) => a + b.need, 0) || 1; mine.forEach((b, i) => { b.need = i === mine.length - 1 ? left : Math.min(left, Math.max(1, Math.round(b.need / sum * real[k]))); left -= b.need; });
  }
  const list = out.filter(b => b.need > 0); list.forEach((b, i) => { if (i >= o.belt && rnd() < (o.hide || 0)) b.hidden = true; });
  for (let n = 0, t = 0; n < (o.chain || 0) && t < 60; t++) { const i = 1 + (rnd() * Math.min(list.length - 1, o.belt * 2 + n * 3) | 0), b = list[i]; if (b && !b.chained && !list[i - 1]?.chained && !list[i + 1]?.chained) { b.chained = 1 + (rnd() * 2.4 | 0); b.hidden = false; n++; } }
  return list;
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
// Plays a few seconds of everything unseen, once, so that the engine has its fast code ready before the first real collapse. For a quiet moment: the title screen.
export function warmUp() {
  const g = new Game({ world: 0, n: 0, endless: true, pics: [], things: ['coin'], deal: { belt: 4 } }, 3); g.charge.tilt = g.charge.swap = 1;
  for (let t = 0; t < 110; t++) { const x = GW / 2 - GW * .4 * Math.cos(t / 14), y = PH - 60 * Z * Math.sin(Math.min(Math.PI, t / 14)); if (t < 50) g.rub(x - 3, y + 2, x, y); if (t === 62 || t === 90) { g.charge.tilt = 1; g.use('tilt'); } if (t === 80) g.use('swap'); g.step(); g.sim.events.length = 0; }
}
export class Game {
  // pics: what's in assets/pics/<world>.json, { name: { title, rle } }
  constructor(level, seed = 1, pics = {}) {
    this.level = level; this.seed = seed; this.pics = pics; this.rnd = random(seed * 7919 + 17); this.rules = { belt: 5, far: 0, speed: 1, size: 9, mix: .2, counter: 1, help: .3, hide: 0, chain: 0, ...level.deal };
    this.names = level.endless ? this.shuffle(Object.keys(pics).length ? Object.keys(pics) : ['a', 'b', 'c', 'd']) : level.pics; this.hung = 0;
    const layers = (level.endless ? [0, 1] : this.names).map(() => this.picture()), sim = this.sim = new Sim({ gravity: WORLDS[level.world].gravity, seed: seed + 1, layers, brass: level.mask && brass(level.mask) });
    if (level.wet) { const top = PH * (1 - level.wet); for (let y = 0; y < PH; y++) for (let x = 0; x < GW; x++) if (sim.pc[y * GW + x] && y > top + (Math.sin(x / 11 / Z + seed) * 4 + Math.sin(x / 5 / Z) * 1.5) * Z) sim.pw[y * GW + x] = 1; } // the tide has been in
    this.things = []; for (const t of level.things || []) this.bury(...(Array.isArray(t) ? t : [t]));
    // The belt: places that roll along evenly, some of them out of sight, each with a bucket or free.
    const o = this.rules; this.ids = this.paid = this.last = 0; this.stream = 1200; this.near = new Int32Array(8); this.coming = null; this.deep = -1; this.next = deal(sim.layers, o, o.seed ?? (level.endless ? seed : level.n * 7 + level.world * 100)); this.places = Array(o.belt).fill(null); this.loop = Math.max(GW + 2 * EDGE, o.belt * PITCH) + o.far; this.roll = EDGE + GW * .06; this.speed = o.speed * 1.2 * Z / 2;
    for (let i = o.belt - 1; i >= 0; i--) this.places[i] = this.fresh(); this.move();
    this.total = this.left = sim.picLeft; this.score = 0; this.full = 0; this.streak = 0; this.lastFull = -999; this.used = { pinch: 0, tilt: 0, swap: 0 };
    this.room = sim.room = ROOM * this.rules.counter; this.limit = Math.round(GH - (GH - LIMIT) * this.rules.counter); // how much the counter holds, and the row up to which that is
    this.charge = { pinch: 0, tilt: 0, swap: .5, ...level.charge }; this.fill = this.high = this.peak = 0; this.danger = 0; this.over = 0; this.state = 'play'; this.stars = level.endless ? 0 : 3; this.rescued = false; this.par = level.par || PAR;
    sim.take = (place, color, glow) => this.take(place, color, glow); sim.events.length = 0;
  }
  shuffle(a) { for (let i = a.length - 1; i > 0; i--) { const j = this.rnd() * (i + 1) | 0; [a[i], a[j]] = [a[j], a[i]]; } return a; }
  picture() { const n = this.hung++, p = this.pics[this.names[n % this.names.length]]; return p ? unpack(p.rle) : dummy(this.level.world * 100 + this.level.n * 10 + n); }
  // Hides a treasure behind a picture. depth 1 = behind the front one.
  bury(type, depth = 1) {
    const { w, h } = THINGS[type], sim = this.sim; let best = null; for (let t = 0; t < 30; t++) { const x = 4 * Z + this.rnd() * (GW - w - 8 * Z) | 0, y = 8 * Z + this.rnd() * (PH - h - 24 * Z) | 0, o = { x, y, w, h, depth }, near = sim.things.some(q => Math.abs(q.x - x) < 30 * Z && Math.abs(q.y - y) < 30 * Z), v = sim.covered(o) - (near ? .5 : 0); if (!best || v > best.v) best = { v, x, y }; }
    sim.addThing(type, best.x, best.y, depth); const g = this.things.find(g => g.type === type); if (g) g.need++; else this.things.push({ type, need: 1, have: 0 });
  }

  // ---- the belt ----
  get belt() { return this.places.filter(Boolean); }
  fresh() { this.line(); const b = this.next.shift(); this.line(); return b ? Object.assign(b, { id: b.id || ++this.ids, hidden: false, x: 0 }) : null; }
  // What could be dug right now, by colour: solid sand within a finger's width of open space.
  reach() {
    const { a, pc } = this.sim, n = this.near, d = 5 * Z, open = (x, y) => x >= 0 && x < GW && y >= 0 && a[y * GW + x] !== 10 && a[y * GW + x] !== 8; n.fill(0);
    for (let y = 2; y < PH; y += 4) for (let x = 2; x < GW; x += 4) { const i = y * GW + x; if (a[i] === 10 && (open(x, y + d) || open(x - d, y) || open(x + d, y) || open(x, y - d))) n[pc[i]] += 16; } return n;
  }
  // So much of the counter is covered with it that its bucket has to come now.
  heaped(k) { return this.sim.lies[k] > this.room * this.rules.help; }
  // Not before the next picture.
  early(k) { const { sim } = this, n = sim.count[sim.layer]; return !!n && n[k] < 300 && sim.loose[k] < 300; }
  // Is there anything for this colour: on the counter, or within reach?
  wanted(k) { return this.sim.lies[k] > 300 || this.near[k] > 400; }
  // The belt always carries a mix, and something for the sand that's there. What the player has seen waiting keeps its place; behind that the best one moves up.
  // A colour that covers a good part of the counter gets a bucket soon, always. How far it goes along with the player beyond that is up to the level (mix). The order of the queue counts as well: it's the one in which the picture comes apart from below.
  line() {
    const q = this.next, { lies } = this.sim, help = 1 - 2 * this.rules.mix; let known = false;
    for (let p = 0; p < SHOW && p < q.length; p++) {
      if (q[p].seen) continue; if (!known) { this.reach(); known = true; } let best = p, top = -1e9; const mine = [...this.belt, ...q.slice(0, p)].slice(-this.rules.belt), use = mine.some(b => !b.chained && this.wanted(b.color));
      for (let i = p; i < q.length; i++) { const b = q[i], n = mine.filter(o => o.color === b.color).length, s = (p - i) * .45 - [0, 2.5, 9, 30, 60][Math.min(4, n)] + (b.chained ? mine.some(o => o.chained) ? -12 : 0 : (this.wanted(b.color) ? use ? (n ? 1 : 5) * help : 12 : 0) + Math.min(3, Math.max(0, lies[b.color] - n * 2000) / 2000) * help + (!n && this.heaped(b.color) ? 7 : 0)) - (this.early(b.color) ? 10 : 0); if (s > top) { top = s; best = i; } }
      if (best !== p) q.splice(p, 0, q.splice(best, 1)[0]); q[p].seen = true;
    }
  }
  // Where everything is now, and which sand may pour.
  move() { const L = this.loop, n = this.places.length; this.sim.open(this.places.map((b, i) => { if (!b) return null; b.x = ((this.roll + i * L / n) % L + L) % L - EDGE; return b.chained || b.have >= b.need ? null : { color: b.color, from: b.x - REACH, to: b.x + REACH }; })); }
  turn() {
    const { sim } = this, L = this.loop, n = this.places.length, at = i => Math.floor((this.roll + i * L / n) / L), was = this.places.map((_, i) => at(i)); this.roll += this.speed;
    for (let i = 0; i < n; i++) if (at(i) !== was[i]) { // comes round on the left: a free place gets a bucket, and a useless one trades places if nothing on the belt is of any use, or if a colour heaps up that has no bucket there. Next to nothing taken for about four seconds (a trickle doesn't count): then whatever lies on the counter counts, chained or not, so that waiting always helps
      const old = this.places[i], idle = this.stream < 200, lies = k => sim.lies[k] > 300; if (old && idle && lies(old.color)) this.unchain(old, old.chained); if (!this.next.length) continue;
      if (old) { this.reach(); if (!old.chained && (idle ? lies(old.color) : this.wanted(old.color))) continue; const on = f => this.belt.some(b => !b.chained && f(b.color)), need = [1, 2, 3, 4, 5, 6].filter(k => (this.heaped(k) || idle && lies(k)) && !on(c => c === k)), ok = b => !b.chained && (need.length ? need.includes(b.color) : this.wanted(b.color)), q = this.next; let j = !need.length && on(k => this.wanted(k)) ? -1 : q.findIndex(ok); if (j < 0 && idle) j = q.findIndex(b => need.includes(b.color)); if (j < 0) continue; const [b] = q.splice(j, 1); b.id ||= ++this.ids; b.seen = true; this.unchain(b, b.chained); this.next.unshift(b); this.places[i] = null; }
      const b = this.places[i] = this.fresh(); if (old) { old.seen = false; this.next.splice(Math.min(this.next.length, SHOW), 0, old); } sim.emit({ t: 'enter', id: b.id, swapped: !!old });
    }
    if (this.belt.length && this.belt.every(b => b.chained) && (!this.next.length || this.belt.length === n)) { const b = this.belt.sort((a, b) => a.chained - b.chained)[0]; this.unchain(b, b.chained); } // never locked in
    this.move();
  }
  unchain(b, n = 1) { if (!b.chained) return; b.chained = Math.max(0, b.chained - n); if (!b.chained) this.sim.emit({ t: 'open', id: b.id }); }
  // A grain wants out above this place (or from anywhere, if it glows). Returns the id of the bucket that takes it, 0 = no room.
  take(place, color, glow) {
    let b = null; const { places, next } = this; // runs for every single grain: no lists, no lookups by name
    if (!glow) { b = places[place]; if (!b || b.color !== color || b.have >= b.need || b.chained) return 0; this.paid++; }
    else { for (let i = 0; i < places.length && !b; i++) { const q = places[i]; if (q && q.color === color && q.have < q.need) b = q; } for (let i = 0; i < next.length && !b; i++) { const q = next[i]; if (q.color === color && q.have < q.need) b = q; } if (!b) return 0; if (!b.id) b.id = ++this.ids; }
    b.have++; this.left--; this.score += .1 / Z / Z;
    if (b.have >= b.need) {
      const t = this.sim.t, i = this.places.indexOf(b); this.streak = t - this.lastFull < 200 ? this.streak + 1 : 1; this.lastFull = t; this.full++; this.score += 25 * this.streak; this.sim.emit({ t: 'full', id: b.id, color, x: b.x, streak: this.streak, queued: i < 0 });
      if (i >= 0) this.places[i] = null; else this.next.splice(this.next.indexOf(b), 1); for (const o of this.belt) this.unchain(o);
    }
    return b.id;
  }

  // ---- what the player does ----
  // The colour you'd take at x,y: the picture, or the loose sand lying there.
  colorAt(x, y) { x |= 0; y |= 0; if (x < 0 || x >= GW || y < 0 || y >= GH) return 0; const i = y * GW + x, k = this.sim.a[i]; return k < 7 ? k : k === 10 ? this.sim.pc[i] : 0; }
  rub(x0, y0, x1, y1) { return this.state === 'play' ? this.sim.rub(x0, y0, x1, y1) : 0; }
  use(tool, x, y) {
    if (this.state !== 'play' || !(this.charge[tool] >= 1)) return false; const sim = this.sim;
    if (tool === 'pinch') { if (!sim.pinch(x, y)) { sim.emit({ t: 'nope', x, y }); return false; } }
    else if (tool === 'tilt') { if (!sim.tilt()) { sim.emit({ t: 'nope', x: GW / 2, y: PH + 20 * Z }); return false; } }
    else if (tool === 'swap') { if (!this.next.length) return false; const back = []; for (let i = 0; i < this.places.length; i++) { if (!this.next.length) break; if (this.places[i]) { this.places[i].seen = false; back.push(this.places[i]); } this.places[i] = this.fresh(); sim.emit({ t: 'enter', id: this.places[i].id, swapped: true }); } this.next.push(...back); this.move(); }
    else return false;
    this.charge[tool] = 0; this.used[tool]++; return true;
  }
  // Too full: once per level the counter is cleared, every grain into its own bucket.
  second() { if (this.rescued || this.state !== 'lost') return false; this.rescued = true; this.state = 'play'; this.over = 0; this.sim.tilt(); return true; }

  // How high the counter stands, without the splash of something that just landed. Over a star line, the star is gone.
  tide() { this.high += (Math.min(1, this.fill) - this.high) * .04; this.peak = Math.max(this.peak, this.high); const n = this.rescued || this.peak > this.par[1] ? 1 : this.peak > this.par[0] ? 2 : 3; if (n < this.stars) { this.stars = n; this.sim.emit({ t: 'star', left: n }); } }

  step() {
    const sim = this.sim; if (this.state !== 'lost') this.turn(); sim.step(); if (this.state !== 'play') return; if (this.things.length) this.treasure();
    this.stream = Math.min(1200, this.stream * .992 + this.paid); if (this.paid) { for (const k in TOOLS) this.charge[k] = Math.min(1, this.charge[k] + this.paid / TOOLS[k].cost); this.paid = 0; }
    this.fill = sim.pile / this.room; this.tide(); this.danger += (Math.max(0, Math.min(1, ((sim.pile + sim.air) / this.room - .45) / .5)) - this.danger) * .1;
    if (this.level.endless) this.more();
    else if (!this.left) { this.state = 'won'; this.danger = 0; this.score = Math.round(this.score); return; }
    else if (!sim.layers[sim.layer]) { if (!this.last) { this.last = sim.t; } if (sim.t - this.last > 40 && sim.glowing.every((n, k) => n === sim.loose[k])) this.last = sim.t; else if (sim.t - this.last === 40) sim.send(); } // the last picture is gone: whatever still lies there pays itself in
    this.over = this.fill >= 1 ? this.over + 1 : 0; if (this.over > 75) { this.state = 'lost'; this.danger = 1; this.score = Math.round(this.score); }
  }
  // A treasure that gets to the counter goes off. Most pay in everything loose of the colour there's most of, the gold bar clears the whole counter, the key charges every tool. With hardly any sand there it's a charged tool instead.
  treasure() {
    const { sim } = this; for (const o of sim.things) if (o.got && !o.spent) {
      o.spent = true; this.things.find(g => g.type === o.type).have++; this.score += 100; const x = o.x + o.w / 2, { lies } = sim; let color = 0, tool = null, kind = o.type === 'key' ? 'tools' : o.type === 'bar' ? 'all' : 'color';
      for (let k = 1; k < 7; k++) if (lies[k] > lies[color]) color = k; if (kind !== 'tools' && (kind === 'all' ? sim.pile : lies[color]) < this.room * .06) kind = 'tool';
      if (kind === 'tools') for (const k in TOOLS) this.charge[k] = 1; else if (kind === 'all') sim.tilt(); else if (kind === 'color') sim.send(color); else { tool = Object.keys(TOOLS).sort((a, b) => this.charge[a] - this.charge[b])[0]; this.charge[tool] = 1; }
      sim.emit({ t: 'gift', type: o.type, kind, color, tool, x });
    }
  }

  // Endless: as soon as the last picture is being rubbed, another one is hung behind it, with its own buckets. The belt follows you less and less, and the counter gets smaller.
  more() {
    const { sim } = this, m = this.coming, l = sim.layer; if (l !== this.deep) { this.deep = l; const o = this.rules; o.help = Math.min(.95, .35 + l * .08); o.mix = Math.min(1, .2 + l * .12); this.room = sim.room = ROOM * (o.counter = Math.max(.34, 1 - l * .06)); this.limit = Math.round(GH - (GH - LIMIT) * o.counter); } // every picture a little harder
    if (!m) { if (sim.t % 30 === 0 && sim.layer >= sim.layers.length - 1) this.coming = { n: this.hung, pic: this.picture() }; return; } // one step per tick, so that no tick takes long
    const { n } = m; if (!m.queue) { const o = { ...this.rules, size: Math.max(6, this.rules.size - n * .15), hide: Math.min(.6, n * .07), chain: n > 4 ? 1 + n % 3 : 0 }; m.queue = deal([m.pic], o, this.seed + n); return; }
    this.coming = null; this.speed = Math.min(1.4, 1 + n * .03) * this.rules.speed * 1.2 * Z / 2; const was = sim.picLeft; sim.lay(m.pic); this.next.push(...m.queue); const add = sim.picLeft - was; this.total += add; this.left += add; if (n % 2) this.bury(['coin', 'pearl', 'gem', 'shell', 'key'][n % 5], sim.layers.length - 1);
  }
}
