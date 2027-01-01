// The sand. A picture is solid, packed sand; rubbed loose it falls, slides, lies on ledges, and ends up on the counter below.
// Where a bucket of its colour rolls past under the floor, it sinks through the rest and pours out. No DOM. All sizes come from data.js.
import { GW, GH, PH, EMPTY, SILT, WALL, THING, THINGS } from './data.js';
import { unpack } from './pics.js';

const N = GW * GH, P = GW * PH, bottom = GH - 1, Z = GW / 120;  // Z: how fine the sand is
const SOLID = 10;                 // the picture whose turn it is, in the grid of what's where
const BRUSH = 7 * Z, DRIP = 9;    // wet sand lets go this many ticks after the finger
const GLOW = 210, FAR = 4;        // glow of sand that may leave anywhere; how far a grain looks for a way down
const WORN = .1;                  // a picture this worn falls apart
// A grain's push u: speed (1/16 grain per tick) * 8 + 4 if it is in the air + the way it slides (0 none, 1 left, 2 right).
const WAY = new Int8Array([0, -1, 1, 0]), AIR = 4;

export class Sim {
  // layers: packed or unpacked pictures, front first. brass(x, y): is there brass?
  constructor({ gravity = 1, seed = 1, layers = [], brass = null } = {}) {
    const b = () => new Uint8Array(N), p = () => new Uint8Array(P);
    this.a = b(); this.v = b(); this.f = b(); this.w = b(); this.u = new Int16Array(N); this.m = b(); // what's there (picture included), tone, glow, wet, push, tick in which it sank
    this.seen = new Int32Array(N); this.mark = 0; this.list = new Int32Array(N); this.view = b(); this.viewed = -1;
    this.pc = p(); this.pv = p(); this.pd = p(); this.pw = p(); this.picDirty = true;
    this.layers = []; this.count = []; this.first = []; this.picLeft = 0;        // count[layer][colour]: still in the picture
    this.layer = -1; this.wait = 0; this.fall = 0; this.cut = false; this.hold = []; this.drip = []; // the picture that can be rubbed now; waiting for the next; falling apart; something was cut; where it's held
    this.loose = new Int32Array(10); this.glowing = new Int32Array(10); this.shining = 0; this.pile = 0; this.air = 0; this.lies = new Int32Array(8); // pile: lies on the counter (lies: by colour). air: on its way down
    this.shake = false; this.room = Infinity; this.things = []; this.events = []; this.tiltT = 0; this.awake = 0; this.t = 0; this.lost = 0; this.noped = -99;
    this.r = this.tiltNow = .5; this.r = (seed * 2654435761) | 0; this.tiltNow = 0; // born as fractions: changing kind later would make the engine throw its fast code away in the middle of a game
    this.g = gravity; this.acc = 3.2 * Z * gravity; this.max = Math.min(900, Math.round(76 * Z * Math.sqrt(gravity)));
    this.lo = new Int16Array(GH).fill(GW); this.hi = new Int16Array(GH).fill(-1); this.lo2 = new Int16Array(GH); this.hi2 = new Int16Array(GH); // the part of each row that may still move
    this.slot = new Uint8Array(8 * GW); this.was = new Uint8Array(8 * GW); this.from = GW; this.to = -1; // [colour * GW + x]: 1 + place on the belt of the bucket that's open there for that colour
    this.gush = gravity < .8 ? 130 : 190; this.top = new Int16Array(GW).fill(GH); this.ledge = new Int16Array(GW); this.pours = []; this.take = () => 0;     // take(place or -1, colour, glowing) -> the bucket's id, or 0 if there's no room
    if (brass) for (let y = 0; y < GH; y++) for (let x = 0; x < GW; x++) if (brass(x, y)) this.a[y * GW + x] = WALL;
    for (const l of layers) this.lay(l); this.place(0);
  }
  // Only what's loose, for whoever draws it.
  get c() { const { a, view } = this; if (this.viewed !== this.t) { this.viewed = this.t; view.set(a); for (let i = 0; i < P; i++) if (view[i] === SOLID) view[i] = 0; } return view; }
  rnd() { this.r = (Math.imul(this.r, 1664525) + 1013904223) | 0; return this.r >>> 16; }
  emit(e) { if (this.events.length < 900) this.events.push(e); }
  get busy() { return this.awake > 0 || this.tiltT > 0 || this.things.some(o => o.free && !o.got); }

  // ---------------------------------------------------------------- pictures
  // One more picture, behind all the others.
  lay(pic) {
    const a = (pic instanceof Uint8Array ? pic : unpack(pic.rle ?? pic)).slice(), d = this.layers.push(a) - 1, n = this.count[d] = new Int32Array(8);
    for (let i = 0; i < P; i++) if (this.a[i] === WALL) a[i] = 0; else if (a[i]) { n[(a[i] + 2) / 3 | 0]++; this.picLeft++; if (!this.pc[i]) this.show(i, d); } this.first[d] = n.slice(); return n;
  }
  size(d, now) { let n = 0; for (const k of (now ? this.count : this.first)[d] || []) n += k; return n; }
  show(i, d) { // what you see at i is now picture d, or the next one that has sand there
    const L = this.layers; while (d < L.length && !L[d][i]) d++; this.pd[i] = d; this.pw[i] = 0; this.picDirty = true;
    if (d >= L.length) { this.pc[i] = 0; return; }
    const k = L[d][i] - 1, tone = k % 3, r = this.rnd(); this.pc[i] = (k / 3 | 0) + 1; this.pv[i] = tone === 0 ? r % 80 : tone === 1 ? 80 + r % 96 : 176 + r % 80;
  }
  // Picture d becomes solid: it's its turn.
  place(d) {
    const { a, hold } = this, L = this.layers[d]; this.layer = d; this.fall = this.wait = 0; hold.length = 0; if (!L) return;
    for (let i = 0; i < P; i++) if (L[i]) { a[i] = SOLID; this.u[i] = 0; }
    for (let i = 0; i < P; i++) if (a[i] === SOLID) { const x = i % GW; if (i < GW || !x || x === GW - 1 || a[i - 1] === WALL || a[i + 1] === WALL || a[i - GW] === WALL || a[i + GW] === WALL) hold.push(i); } // top, sides and brass hold it
  }
  // Used up. The next one comes as soon as nothing lies where it wants to be.
  next() {
    const { a } = this; if (!this.layers[this.layer + 1]) { this.place(this.layer + 1); this.emit({ t: 'bare' }); return; }
    this.wait++; if (this.wait % 3) return; let i = 0; while (i < P && (a[i] === EMPTY || a[i] === WALL)) i++;
    if (i === P) { this.shake = false; this.place(this.layer + 1); this.emit({ t: 'shown', layer: this.layer }); } else if (this.wait > 30) { // only as much as the counter can take, and in a steady rain
      this.level(); let low = 0; for (let j = P; j < N; j++) if (a[j] && a[j] <= SILT && !this.f[j]) low++; const free = this.room * .75 - Math.max(low, this.pile) - this.air;
      if (free > 0) this.clear(this.wait > 90, Math.min(free, GW)); else this.shake = false;
    }
  }
  // Nothing may stay behind on brass: it gets slippery. What still hangs on after a while is brought down by hand.
  clear(now, free = Infinity) {
    this.shake = true; this.wake(); if (!now) return; const { a } = this; let x = 0, y = PH + 2;
    for (let i = 0; i < P; i++) if (a[i] && a[i] <= SILT) { if (free-- <= 0) break; while (y < GH && a[y * GW + x]) if (++x === GW) { x = 0; y++; } if (y === GH) return; this.move(i, y * GW + x); this.touch(x, y); }
  }
  // Heaps that reach up into the picture spread to where there is room.
  level() {
    const { a } = this, H = this.ledge; for (let x = 0; x < GW; x++) { let y = bottom; while (y >= 0 && a[y * GW + x]) y--; H[x] = y; }
    for (let x = 0; x < GW; x++) for (let n = 0; n < 6 && H[x] < PH - 1; n++) {
      let o = -1; const d = this.rnd() & 1 ? 1 : -1, i = (H[x] + 1) * GW + x; for (let q = 1; q < GW; q++) { if (x + d * q >= 0 && x + d * q < GW && H[x + d * q] > PH + 1) { o = x + d * q; break; } if (x - d * q >= 0 && x - d * q < GW && H[x - d * q] > PH + 1) { o = x - d * q; break; } }
      if (o < 0 || a[i] > SILT) break; this.move(i, H[o] * GW + o); this.touch(o, H[o]); this.touch(x, H[x] + 1); H[x]++; do H[o]--; while (H[o] > 0 && a[H[o] * GW + o]);
    } this.awake = 4;
  }
  // The grain at i comes out of the picture. It stays where it is until it finds room to fall.
  loosen(i, lump = false) {
    if (this.a[i] !== SOLID) return false; const k = this.pc[i], d = this.layer, r = this.rnd(); this.a[i] = k; this.v[i] = this.pv[i]; this.w[i] = this.pw[i] ? 1 : 0; this.f[i] = 0;
    this.u[i] = lump ? 16 << 3 | AIR : r % (this.acc + 1 | 0) << 3 | 1 + (r >> 4 & 1);                   // starting speeds differ by less than one tick of falling, so a stroke comes down as one stream; a lump falls as a lump
    this.loose[k]++; this.count[d][k]--; this.picLeft--; this.touch(i % GW, i / GW | 0); this.awake = 4; this.cut = true; this.show(i, d + 1); return true;
  }

  // One stroke of a finger. It takes everything under it that touches open space, and eats its way in from there.
  rub(x0, y0, x1, y1, size = BRUSH) {
    const { a: c, pc, pw, pv, t, u, seen, list } = this, dx = x1 - x0, dy = y1 - y0, len = dx * dx + dy * dy || 1, by = new Int32Array(8), drip = [], mark = ++this.mark; let end = 0, n = 0, sx = 0, sy = 0, solid = false;
    const a = Math.max(0, Math.floor(Math.min(x0, x1) - size)), b = Math.min(GW - 1, Math.ceil(Math.max(x0, x1) + size)), top = Math.max(0, Math.floor(Math.min(y0, y1) - size)), low = Math.min(bottom, Math.ceil(Math.max(y0, y1) + size)), push = Math.abs(dx) > 1 && Math.abs(dx) > Math.abs(dy) * .6 ? Math.sign(dx) : 0;
    for (let y = low; y >= top; y--) for (let x = a, i = y * GW + a; x <= b; x++, i++) {
      const k = c[i]; if (k === WALL || k === THING) continue;
      const q = Math.max(0, Math.min(1, ((x - x0) * dx + (y - y0) * dy) / len)), ex = x - x0 - q * dx, ey = y - y0 - q * dy, r = size - (k === SOLID ? (pv[i] * 7 & 15) * .11 * Z : 0); if (ex * ex + ey * ey > r * r) continue;
      if (k === SOLID) { seen[i] = mark; solid = true; continue; } if (k && !u[i]) seen[i] = mark; else list[end++] = i; // loose sand that lies still is no way in by itself, but the finger gets through it
      if (push && k && x + push >= 0 && x + push < GW && c[i + push] === 0) { u[i] = Math.min(140, 40 + Math.abs(dx) * 8) << 3 | (push > 0 ? 2 : 1); this.touch(x, y); this.awake = 4; } // sweeps loose sand off a ledge
    }
    if (!solid) return 0; if (!end) { if (t - this.noped > 18) { this.noped = t; this.emit({ t: 'nope', x: x1, y: y1 }); } return 0; } // in the middle of untouched sand there is no way in
    const open = end; for (let h = 0; h < end; h++) { const i = list[h], x = i % GW; for (let q = 0; q < 4; q++) { const j = q === 0 ? i - GW : q === 1 ? i + GW : q === 2 ? (x ? i - 1 : -1) : x < GW - 1 ? i + 1 : -1; if (j >= 0 && j < N && seen[j] === mark) { seen[j] = 0; list[end++] = j; } } }
    for (let h = open; h < end; h++) { const i = list[h]; if (c[i] !== SOLID) continue; if (pw[i]) { if (pw[i] === 1) { pw[i] = 2; drip.push(i); this.picDirty = true; } continue; } const k = pc[i]; if (this.loosen(i)) { n++; by[k]++; sx += i % GW; sy += i / GW | 0; } }
    if (drip.length) { this.drip.push({ t: t + DRIP, list: drip }); this.emit({ t: 'wet', x: x1, y: y1, color: pc[drip[0]], n: drip.length }); }
    if (n) this.emit({ t: 'rub', x: sx / n, y: sy / n, color: by.indexOf(Math.max(...by)), n }); return n + drip.length;
  }
  // What has lost all hold breaks off and comes down in one piece.
  check() {
    const { a: c, seen, list, hold } = this, mark = ++this.mark; this.cut = false; let end = 0; for (const i of hold) if (c[i] === SOLID && seen[i] !== mark) { seen[i] = mark; list[end++] = i; }
    while (end) { const i = list[--end], x = i % GW; let j = i - GW; if (j >= 0 && c[j] === SOLID && seen[j] !== mark) { seen[j] = mark; list[end++] = j; } j = i + GW; if (c[j] === SOLID && seen[j] !== mark) { seen[j] = mark; list[end++] = j; } if (x && c[j = i - 1] === SOLID && seen[j] !== mark) { seen[j] = mark; list[end++] = j; } if (x < GW - 1 && c[j = i + 1] === SOLID && seen[j] !== mark) { seen[j] = mark; list[end++] = j; } }
    let n = 0, sx = 0, sy = 0; for (let i = P - 1; i >= 0; i--) if (c[i] === SOLID && seen[i] !== mark) { this.loosen(i, true); n++; sx += i % GW; sy += i / GW | 0; }
    this.cut = false; if (n > 150 * Z * Z) this.emit({ t: 'break', x: sx / n, y: sy / n, n });
  }
  // Nearly gone: the rest lets go, from the bottom up, and comes down as one avalanche.
  crumble() {
    const { a: c, pv, layer } = this, line = PH * (1.15 - this.fall++ / 45); if (this.fall === 1) this.emit({ t: 'crumble', layer });
    for (let y = Math.max(0, line | 0); y < PH; y++) for (let x = 0, i = y * GW; x < GW; x++, i++) if (c[i] === SOLID && y > line + (pv[i] * 37 & 255) * .1 * Z + Math.sin(x / 11 / Z + layer) * 6 * Z) this.loosen(i);
  }

  // The claw takes a whole patch of one colour, from anywhere, straight to its buckets. Loose sand of that colour just glows and finds its own way.
  pinch(x, y) {
    x |= 0; y |= 0; const { a: c, pc, seen, list } = this, R = 10 * Z; let s = -1, best = R * R;
    for (let dy = -R; dy <= R; dy++) for (let dx = -R; dx <= R; dx++) { const X = x + dx, Y = y + dy, q = dx * dx + dy * dy, i = Y * GW + X; if (X >= 0 && X < GW && Y >= 0 && Y < GH && q < best && c[i] && (c[i] < SILT || c[i] === SOLID)) { best = q; s = i; } }
    if (s < 0) return 0; if (c[s] !== SOLID) return this.send(c[s]);
    const k = pc[s], mark = ++this.mark; let end = 0, sx = 0, sy = 0; seen[s] = mark; list[end++] = s;
    for (let h = 0; h < end; h++) { const i = list[h], X = i % GW; sx += X; sy += i / GW | 0; for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { const j = i + dy * GW + dx; if (j < 0 || j >= P || X + dx < 0 || X + dx >= GW || c[j] !== SOLID || pc[j] !== k || seen[j] === mark) continue; seen[j] = mark; list[end++] = j; } }
    for (let h = 0; h < end; h++) { const i = list[h]; this.loosen(i); this.touch(i % GW, i / GW | 0); this.pay(i); } this.emit({ t: 'lift', x: sx / end, y: sy / end, color: k, n: end }); return end;
  }
  // The grain at i is gone from here and in its bucket.
  pay(i) { const k = this.a[i]; this.loose[k]--; if (this.f[i]) { this.glowing[k]--; this.shining--; } this.a[i] = this.f[i] = this.w[i] = 0; this.u[i] = 0; if (!this.take(-1, k, true)) this.lost++; }
  send(only = 0) { const { a: c, f } = this; let n = 0; for (let i = 0; i < N; i++) { const k = c[i]; if (k && k < SILT && !f[i] && (!only || k === only)) { f[i] = GLOW; this.glowing[k]++; n++; } } this.shining += n; if (n) this.wake(); return n; }
  tilt() { const { a: c, u } = this; this.tiltT = 70; const n = this.send(); for (let i = 0; i < P; i++) if (c[i] && c[i] < SILT && !u[i]) u[i] = 90 << 3 | 1 + (this.rnd() & 1); return n; }

  // ---------------------------------------------------------------- treasures
  // Behind picture depth-1. Comes free once it is uncovered, lies on what's solid and sinks through what's loose.
  addThing(type, x, y, depth = 1) { const { w, h } = THINGS[type], o = { type, x: Math.max(0, Math.min(GW - w, x | 0)), y: Math.max(0, Math.min(PH - h, y | 0)), w, h, depth, free: false, got: false, loose: false, vy: 0, go: 0, held: 0 }; this.things.push(o); return o; }
  covered(o) { let n = 0, all = 0; for (let y = o.y + 2; y < o.y + o.h - 2; y += 3) for (let x = o.x + 2; x < o.x + o.w - 2; x += 3) { all++; if (this.pc[y * GW + x] && this.pd[y * GW + x] < o.depth) n++; } return n / all; }
  paint(o, k) { for (let y = o.y; y < Math.min(GH, o.y + o.h); y++) this.a.fill(k, y * GW + o.x, y * GW + o.x + o.w); }
  blocked(o, dx, dy) { const c = this.a, x0 = o.x + dx, y0 = o.y + dy; if (x0 < 0 || x0 + o.w > GW || y0 + o.h > GH) return true; if (dy) { for (let x = x0; x < x0 + o.w; x++) if (c[(y0 + o.h - 1) * GW + x] >= WALL) return true; } else { const x = dx > 0 ? x0 + o.w - 1 : x0; for (let y = y0; y < y0 + o.h; y++) if (c[y * GW + x] >= WALL) return true; } return false; }
  trade(i, j) { if (this.a[i] && this.a[i] < WALL) this.move(i, j); this.touch(j % GW, j / GW | 0); this.touch(i % GW, i / GW | 0); } // the grain in its way goes where it came from
  shift(o, dx, dy) {
    this.paint(o, EMPTY);
    if (dy) for (let x = o.x; x < o.x + o.w; x++) this.trade((o.y + o.h) * GW + x, o.y * GW + x); else for (let y = o.y; y < o.y + o.h; y++) this.trade(y * GW + (dx > 0 ? o.x + o.w : o.x - 1), y * GW + (dx > 0 ? o.x : o.x + o.w - 1));
    o.x += dx; o.y += dy; this.paint(o, THING); this.awake = 4;
  }
  treasures() {
    const c = this.a;
    for (const o of this.things) {
      if (o.got) continue; const X = o.x + o.w / 2, Y = o.y + o.h / 2;
      if (!o.free) {
        if (this.t % 6 || this.covered(o) > .12) continue; o.free = true; this.emit({ t: 'free', type: o.type, x: X, y: Y });
        for (let y = o.y; y < o.y + o.h; y++) for (let x = o.x; x < o.x + o.w; x++) { const i = y * GW + x; this.loosen(i); if (!c[i] || c[i] >= WALL) continue; let j = i - GW; while (j >= 0 && (c[j] || j >= o.y * GW)) j -= GW; if (j >= 0) { this.move(i, j); this.touch(x, j / GW | 0); } else this.pay(i); } this.paint(o, THING); this.wake(); continue;
      }
      if (o.loose) { o.vy = Math.min(this.max * .8, o.vy + this.acc); o.y = Math.min(GH - o.h, o.y + (o.vy >> 4)); if (o.y + o.h >= GH) { o.got = true; this.wake(); this.emit({ t: 'got', type: o.type, x: X, y: Y }); } continue; } // it was jammed: slips down in front of everything
      const at = o.y; let sand = false; for (let x = o.x; x < o.x + o.w && !sand; x += 2) { const i = (o.y + o.h) * GW + x; sand = i < N && c[i] > 0; }
      o.vy = sand ? Math.min(14 * Z, o.vy + 2) : Math.min(this.max * .8, o.vy + this.acc); let m = (o.vy + (this.rnd() & 15)) >> 4;
      while (m-- > 0) {
        if (o.y + o.h >= GH) { o.got = true; this.paint(o, EMPTY); this.wake(); this.emit({ t: 'got', type: o.type, x: X, y: Y }); break; }
        if (!this.blocked(o, 0, 1)) { this.shift(o, 0, 1); continue; }
        let sum = 0, n = 0; for (let x = o.x; x < o.x + o.w; x++) if (c[(o.y + o.h) * GW + x] >= WALL) { sum += x; n++; } // rolls off an edge, away from where it touches
        const off = X - .5 - sum / n; o.vy = 16; if (Math.abs(off) < 2 || n > o.w * .7) { o.go = 0; break; } o.go = Math.sign(off); for (let q = 0; q < Z && !this.blocked(o, o.go, 0); q++) this.shift(o, o.go, 0); break;
      }
      if (o.got || o.y !== at) o.held = 0; else if (++o.held > 70) { let brass = false, solid = false; for (let x = o.x, i = (o.y + o.h) * GW + x; x < o.x + o.w; x++, i++) if (c[i] === WALL) brass = true; else if (c[i] === SOLID) solid = true; if ((brass && !solid) || this.wait > 150) { o.loose = true; o.vy = 0; this.paint(o, EMPTY); this.wake(); } }
    }
  }

  // ---------------------------------------------------------------- to the buckets
  // spans: for every place on the belt the colour its bucket takes right now and from where to where, or nothing.
  open(spans) {
    const { slot, was, a: c } = this; was.set(slot); slot.fill(0); this.from = GW; this.to = -1;
    spans.forEach((q, n) => { if (!q) return; const l = Math.max(0, Math.round(q.from)), r = Math.min(GW - 1, Math.round(q.to)); for (let x = l; x <= r; x++) { slot[q.color * GW + x] = n + 1; if (!was[q.color * GW + x] && c[bottom * GW + x] === q.color) { this.touch(x, bottom); this.awake = 4; } } if (l <= r) { this.from = Math.min(this.from, l); this.to = Math.max(this.to, r); } });
  }
  // The grain at i leaves through the floor at x, if that isn't choked and its bucket has room.
  out(i, x) {
    const k = this.a[i], g = this.f[i] > 0, n = this.slot[k * GW + x] - 1; let q = null; for (const p of this.pours) if (p.at === n && p.color === k) q = p; if (q && q.n >= this.gush * (g ? 3 : 1)) return false;
    const id = this.take(n, k, g); if (!id) return false; if (!q || q.id !== id) this.pours.push(q = { at: n, id, color: k, n: 0, x: 0 });
    q.n++; q.x += x; this.loose[k]--; if (g) { this.glowing[k]--; this.shining--; } this.a[i] = this.f[i] = this.w[i] = this.u[i] = 0; return true;
  }
  swap(i, j) { const { a: c, v, f, w, u, m } = this; let t = c[i]; c[i] = c[j]; c[j] = t; t = v[i]; v[i] = v[j]; v[j] = t; t = f[i]; f[i] = f[j]; f[j] = t; t = w[i]; w[i] = w[j]; w[j] = t; t = u[i]; u[i] = 0; u[j] = t; m[j] = m[i]; m[i] = 0; }
  // Above a bucket of its colour sand sinks through whatever loose sand lies in its way.
  seek() {
    const { a: c, f, m, slot, top } = this, tick = (this.t % 250) + 1, all = this.shining > 0, a = all ? 0 : this.from, b = all ? GW - 1 : this.to; let moved = 0;
    for (let x = a; x <= b; x++) for (let y = bottom - 1, i = y * GW + x; y >= top[x]; y--, i -= GW) { // only in the pile, not in what's still falling
      const k = c[i]; if (!k || k >= SILT || m[i] === tick || !(f[i] || slot[k * GW + x])) continue; let j = i, n = 3 + (this.rnd() & 3);
      while (n-- > 0 && j + GW < N) { const o = c[j + GW]; if (!o || o >= SILT || f[j + GW] || slot[o * GW + x]) break; j += GW; }
      if (j !== i) { m[i] = tick; this.swap(i, j); this.touch(x, y); this.touch(x, j / GW | 0); moved++; }
    }
    return moved;
  }

  // ---------------------------------------------------------------- loose sand
  wake() { this.awake = 4; this.lo.fill(0); this.hi.fill(GW - 1); }   // look at every grain again
  touch(x, y) { const { lo, hi } = this, a = x - FAR, b = x + FAR; if (a < lo[y]) lo[y] = a; if (b > hi[y]) hi[y] = b; if (y) { if (a < lo[y - 1]) lo[y - 1] = a; if (b > hi[y - 1]) hi[y - 1] = b; } } // only around x,y
  move(i, j) { const { a: c, v, u, f, w } = this; c[j] = c[i]; v[j] = v[i]; u[j] = u[i]; f[j] = f[i]; w[j] = w[i]; c[i] = f[i] = w[i] = 0; u[i] = 0; }
  flow() {
    const { shake, a: c, v, u, f, w, max, lo, hi, lo2, hi2, acc, slot } = this, step = Math.max(1, Math.round(acc)), part = this.t * 7 & 15, light = this.g < .8, pull = light ? 48 : 64, soft = (light ? .45 : .65) * 65536;
    lo2.set(lo); hi2.set(hi); lo.fill(GW); hi.fill(-1); let moved = 0, r = this.r;
    for (let y = bottom; y >= 0; y--) {
      const from = Math.max(0, Math.min(lo[y], lo2[y])), to = Math.min(GW - 1, Math.max(hi[y], hi2[y])); if (from > to) continue;
      r = (Math.imul(r, 1664525) + 1013904223) | 0; const e = r < 0 ? 1 : -1, row = y * GW, floor = y === bottom, low = y >= PH - 8; let a0 = GW, b0 = -1; // a0..b0: where grains left this row
      for (let x = e > 0 ? from : to, n = to - from + 1; n > 0; n--, x += e) {
        const i = row + x, k = c[i]; if (k === 0 || k > SILT) continue; let j = i, yy = y, xx = x, nu = u[i], sp = nu >> 3;
        const under = floor ? WALL : c[i + GW];
        if (under === 0 || (under < WALL && u[i + GW] & AIR) || (floor && (f[i] || slot[k * GW + x]))) { // in the air, or on something that is: a clump falls as one
          sp = Math.min(max + (v[i] & 7) * 2, sp + step); if (sp < pull && y > bottom - 12 && (f[i] || slot[k * GW + x])) sp = pull; let m = (sp + part) >> 4, out = false; if (!m && (floor || (under === 0 && !light))) m = 1;
          while (m > 0) { if (yy < bottom) { if (c[j + GW] !== 0) break; j += GW; yy++; } else { out = (f[i] || slot[k * GW + x]) && this.out(i, x); break; } m--; }
          if (out) { moved++; if (x < a0) a0 = x; if (x > b0) b0 = x; continue; }
          const on = yy < bottom ? c[j + GW] : WALL; nu = sp << 3 | nu & 3 | (on === 0 || (on < WALL && u[j + GW] & AIR) || (yy === bottom && (f[i] || slot[k * GW + x])) ? AIR : 0);
        } else {
          const L = x > 0 && c[i - 1] === 0, R = x < GW - 1 && c[i + 1] === 0; if (!L && !R) { if (nu) u[i] = 0; continue; }
          r = (Math.imul(r, 1664525) + 1013904223) | 0; const luck = r >>> 16; let a = WAY[nu & 3] || (r & 32768 ? 1 : -1);
          if (!floor) {
            const look = shake && y < PH ? 7 : (v[i] * 11 & 255) < (low ? 90 : 60) ? 3 : low || (v[i] & 1) ? 2 : 1; // some grains roll further than others: no stairs
            if (sp < 8 && luck > soft && !(shake && y < PH)) { let can = false; for (const z of [1, -1]) for (let q = 1; q <= look; q++) { const X = x + z * q; if (X < 0 || X >= GW || c[i + z * q] !== 0) break; if (c[i + z * q + GW] === 0) { can = true; break; } } if (can) { moved++; if (x < a0) a0 = x; if (x > b0) b0 = x; if (x - FAR < lo[y]) lo[y] = x - FAR; if (x + FAR > hi[y]) hi[y] = x + FAR; continue; } if (nu) u[i] = 0; continue; } // lets go a moment later: soft avalanches
            for (let m = 1 + (sp >> 4), turned = false; m > 0; m--) {
              let hit = 0; if (yy < bottom) for (let q = 1; q <= look; q++) { const X = xx + a * q; if (X < 0 || X >= GW || c[j + a * q] !== 0) break; if (c[j + a * q + GW] === 0) { hit = q; break; } }
              if (hit) { xx += a * hit; yy++; j += a * hit + GW; if (yy < bottom && c[j + GW] === 0) break; continue; }
              if (j !== i || turned) break; turned = true; a = -a; m++;
            }
          }
          if (j !== i) nu = Math.min(40 * Z, sp + step + 6) << 3 | (a > 0 ? 2 : 1);
          else {
            if (sp >= 20 * Z) { a = WAY[nu & 3] || a; let m = Math.min(5 * Z, sp >> 4); while (m-- > 0 && xx + a >= 0 && xx + a < GW && c[j + a] === 0 && (floor || c[j + GW] !== 0)) { j += a; xx += a; } } // landed hard with room beside it: skids
            if (j === i) { if (nu) u[i] = 0; continue; } nu = (sp >> 1) << 3 | (a > 0 ? 2 : 1);
          }
        }
        moved++; if (x < a0) a0 = x; if (x > b0) b0 = x;
        if (j !== i) { c[j] = k; v[j] = v[i]; c[i] = 0; u[i] = 0; if (f[i]) { f[j] = f[i]; f[i] = 0; } if (w[i]) { w[j] = 1; w[i] = 0; } } u[j] = nu;
        const A = xx - FAR, B = xx + FAR; if (A < lo[yy]) lo[yy] = A; if (B > hi[yy]) hi[yy] = B; if (yy) { if (A < lo[yy - 1]) lo[yy - 1] = A; if (B > hi[yy - 1]) hi[yy - 1] = B; }
      }
      if (b0 >= 0) { this.touch(a0, y); this.touch(b0, y); }
    }
    for (const q of this.pours.splice(0)) this.emit({ t: 'pour', id: q.id, color: q.color, n: q.n, x: q.x / q.n });
    this.r = r; return moved;
  }

  // Where sand stands much higher than next to it, the heap shears: a few grains move over at the foot of the step and everything above sinks. Towers turn into cones in a moment.
  slump() {
    const { a: c, u, lo, hi } = this, cap = this.g < .8 ? 5 : 10; let a = GW, b = -1, high = GH, moved = 0;
    for (let y = GH - 1; y >= 0; y--) { if (lo[y] < a) a = lo[y]; if (hi[y] > b) b = hi[y]; if (hi[y] >= 0) high = y; } a = Math.max(0, a - 2); b = Math.min(GW - 1, b + 2); if (a > b) return 0;
    for (let pass = 0; pass < (high < PH - 4 ? 2 : 1); pass++) { const T = pass ? this.ledge : this.top;
      for (let x = a; x <= b; x++) {
        if (!pass) { let i = bottom * GW + x, y = bottom; while (y > 3 && (c[i] !== 0 || c[i - GW] !== 0 || c[i - 2 * GW] !== 0)) { y--; i -= GW; } T[x] = y + 1; } // the counter: how high sand stands, from the floor up
        else { let y = high, i = high * GW + x; while (y < PH && (c[i] === 0 || c[i] > SILT || u[i] & AIR)) { y++; i += GW; } T[x] = y < PH ? y : -1; }                       // ledges: the highest sand that lies still
      }
      for (let turn = 0, e = this.rnd() & 1 ? 1 : -1; turn < 2; turn++, e = -e) for (let n = b - a, x = e > 0 ? a : b; n > 0; n--, x += e) for (let z = x, o = x + e, q = 0; q < 2; q++, z = x + e, o = x) { // z gives, o gets
        const t = T[z]; let t1 = T[o], drop = false; if (pass) { if (t < 0) continue; t1 = t; while (t1 < GH && (c[t1 * GW + o] === 0 || (c[t1 * GW + o] <= SILT && u[t1 * GW + o] & AIR))) t1++; let f = t; while (f < t1 && c[f * GW + z] && c[f * GW + z] <= SILT) f++; drop = f < t1 - 2; t1 = f; } if (t1 - t < (pass ? 2 : 3)) continue; // on a ledge sand runs more easily, and over its edge everything may go, with the speed it came down with
        const k = drop ? cap * 2 : pass ? Math.min(cap * 2, (t1 - t + (this.rnd() & 1)) >> 1) : Math.min(cap, (t1 - t - 1 - (this.rnd() & 1)) >> 1), d = o - z; let got = 0;
        let y = t1 - 1, i = y * GW + z; for (; y >= t && c[i] !== 0 && c[i] <= SILT; y--, i -= GW) if (got < k && c[i + d] === 0) { this.move(i, i + d); u[i + d] = (drop ? 50 + (this.rnd() & 31) : 0) << 3 | (d > 0 ? 2 : 1); got++; } else if (got) this.move(i, i + got * GW); else if (!pass) break;
        if (!got) continue; moved += got;
        const l = Math.min(z, o) - FAR, h = Math.max(z, o) + FAR; for (let r = Math.max(0, y); r < t1; r++) { if (l < lo[r]) lo[r] = l; if (h > hi[r]) hi[r] = h; } T[z] = y + 1 + got; if (!pass) T[o] = t1 - got; else if (T[z] >= PH) T[z] = -1;
      }
    }
    return moved;
  }
  // How much lies on the counter, and how much is still coming.
  weigh() {
    const { a: c, f, u } = this; let pile = 0, air = 0; this.lies.fill(0); for (let x = 0; x < GW; x++) for (let i = bottom * GW + x; i >= 0 && ((c[i] && c[i] <= SILT) || (i >= GW && c[i - GW] && c[i - GW] <= SILT)); i -= GW) if (c[i] && !f[i]) { pile++; this.lies[c[i]]++; }
    for (let i = 0; i < P; i++) if (c[i] && c[i] <= SILT && u[i] & AIR && !f[i]) air++; this.pile = pile; this.air = air;
  }

  step() {
    this.t++; if (this.tiltT) { this.tiltT--; this.tiltNow = this.tiltT ? Math.sin((1 - this.tiltT / 70) * Math.PI * 2) * .8 * (this.tiltT / 70) : 0; }
    while (this.drip.length && this.drip[0].t <= this.t) for (const i of this.drip.shift().list) this.loosen(i);
    if (this.layers[this.layer]) { const n = this.size(this.layer, true); if (!n) this.next(); else if (this.fall) this.crumble(); else if (this.t % 5 === 0) { if (this.cut) this.check(); if (n <= this.size(this.layer) * WORN) { let all = n; for (let k = 1; k < 7; k++) all += this.loose[k]; if (all < this.room * .85 || n < this.size(this.layer) * .025 && this.pile + this.air + n < this.room * .85) this.crumble(); } } } // the rest only comes down by itself once there's room for it
    if (this.things.length) this.treasures(); if (this.layer >= this.layers.length && this.layers.length && this.t % 3 === 0 && ++this.wait > 15 && this.wait < 400) this.clear(this.wait > 90); // after the last picture as well
    if (this.awake > 0) { const n = this.seek() + this.flow() + this.slump(); this.awake = n ? 4 : this.awake - 1; }
    if (this.t % 5 === 0) this.weigh();
  }
}
