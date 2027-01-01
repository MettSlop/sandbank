// The sand. Pictures made of grains, and the loose sand that falls in front of them down to the counter,
// where it finds its own way to the bucket of its colour. No DOM. All sizes come from data.js.
import { GW, GH, PH, EMPTY, SILT, WALL, THING, THINGS } from './data.js';
import { unpack } from './pics.js';

const N = GW * GH, P = GW * PH, bottom = GH - 1, Z = GW / 120;  // Z: how fine the sand is
const BRUSH = 7 * Z, FRESH = 16;  // just revealed sand can't be rubbed for this many ticks
const GLOW = 210, FAR = 4;        // glow of sand that may also fill waiting buckets; how far a grain looks for a way down
const CRUMB = 26 * Z * Z, REST = 75 * Z * Z;
// A grain's push u: speed (1/16 grain per tick) * 8 + 4 if it is in the air + the way it slides (0 none, 1 left, 2 right).
const WAY = new Int8Array([0, -1, 1, 0]), AIR = 4;

export class Sim {
  // layers: packed or unpacked pictures, front first. docks: how many openings the floor has.
  constructor({ gravity = 1, seed = 1, layers = [], docks = 3 } = {}) {
    const b = () => new Uint8Array(N), p = () => new Uint8Array(P);
    this.c = b(); this.v = b(); this.f = b(); this.w = b(); this.u = new Int16Array(N); this.m = b();   // what, tone, glow, wet, push, tick in which it already moved
    this.pc = p(); this.pv = p(); this.pd = p(); this.pw = p(); this.pt = new Int32Array(P).fill(-99); this.picDirty = true;
    this.layers = []; this.count = []; this.first = []; this.cover = []; this.shown = []; this.picLeft = 0; this.tidy = true; // count[layer][colour]: still in the picture
    this.loose = new Int32Array(10); this.glowing = new Int32Array(10); this.shining = 0;
    this.things = []; this.events = []; this.tiltNow = 0; this.tiltT = 0; this.awake = 0; this.t = 0; this.lost = 0;
    this.r = (seed * 2654435761) | 0; this.g = gravity; this.acc = 3.2 * Z * gravity; this.max = Math.min(900, Math.round(76 * Z * Math.sqrt(gravity))); this.run = Math.round((gravity < .8 ? 3 : 4) * Z);
    this.lo = new Int16Array(GH).fill(GW); this.hi = new Int16Array(GH).fill(-1); this.lo2 = new Int16Array(GH); this.hi2 = new Int16Array(GH); // the part of each row that may still move
    this.docks = Array.from({ length: docks }, (_, i) => Math.round(GW * (i + .5) / docks)); this.half = (docks > 3 ? 8 : 10) * Z; this.gush = Math.round(this.half * (gravity < .8 ? 5 : 7)); // most grains an opening lets out per tick
    this.dockAt = new Int8Array(GW).fill(-1); this.docks.forEach((x, i) => this.dockAt.fill(i, x - this.half, x + this.half));
    this.aim = []; this.aimGlow = []; this.take = () => false; this.poured = this.docks.map(() => ({ n: 0, x: 0, color: 0 }));
    this.todo = []; this.seen = new Int32Array(P); this.mark = 0; this.list = new Int32Array(P); this.box = null;
    for (const l of layers) this.lay(l);
  }

  rnd() { this.r = (Math.imul(this.r, 1664525) + 1013904223) | 0; return this.r >>> 16; }
  emit(e) { if (this.events.length < 900) this.events.push(e); }
  get busy() { return this.awake > 0 || this.tiltT > 0 || this.things.some(o => o.free && !o.got); }

  // ---------------------------------------------------------------- pictures
  // One more picture, behind all the others.
  lay(pic) {
    const a = pic instanceof Uint8Array ? pic : unpack(pic.rle ?? pic), d = this.layers.push(a) - 1, n = this.count[d] = new Int32Array(8); let hidden = 0;
    for (let i = 0; i < P; i++) if (a[i]) { n[(a[i] + 2) / 3 | 0]++; this.picLeft++; if (this.pc[i]) hidden++; else this.show(i, d); }
    this.first[d] = n.slice(); this.cover[d] = hidden; this.shown[d] = !hidden; return n;
  }
  show(i, d) { // what you see at i is now picture d, or the next one that has sand there
    const L = this.layers; while (d < L.length && !L[d][i]) d++; this.pd[i] = d; this.pw[i] = 0; this.picDirty = true;
    if (d >= L.length) { this.pc[i] = 0; return d; }
    const k = L[d][i] - 1, tone = k % 3, r = this.rnd(); this.pc[i] = (k / 3 | 0) + 1; this.pv[i] = tone === 0 ? r % 80 : tone === 1 ? 80 + r % 96 : 176 + r % 80; return d;
  }
  // Takes the grain at i out of the picture and lets it go in front of it.
  loosen(i, glow = 0) {
    const { c } = this, k = this.pc[i]; if (!k) return false; let j = i;
    if (c[i]) { j = -1; const x = i % GW; for (let n = 1; n < 12 * Z; n++) { if (i - n * GW >= 0 && !c[i - n * GW]) { j = i - n * GW; break; } if (x - n >= 0 && !c[i - n]) { j = i - n; break; } if (x + n < GW && !c[i + n]) { j = i + n; break; } } if (j < 0) return false; }
    const d = this.pd[i], r = this.rnd(); c[j] = k; this.v[j] = this.pv[i]; this.w[j] = this.pw[i]; this.f[j] = glow; this.u[j] = 1 + (r >> 4 & 1);
    this.loose[k]++; if (glow) { this.glowing[k]++; this.shining++; } this.count[d][k]--; this.picLeft--; this.pt[i] = this.t; this.touch(j % GW, j / GW | 0); this.awake = 4;
    const e = this.show(i, d + 1); if (e < this.layers.length && --this.cover[e] <= this.size(e) * .3 && !this.shown[e]) { this.shown[e] = true; this.emit({ t: 'shown', layer: e }); } return true;
  }
  size(d) { let n = 0; for (const k of this.first[d]) n += k; return n; }

  // One stroke of a finger. Only the colour it started on. Wet sand dries on the first rub and goes on the second.
  rub(x0, y0, x1, y1, color, size = BRUSH) {
    const { pc, pw, pt, pv, t } = this, dx = x1 - x0, dy = y1 - y0, len = dx * dx + dy * dy || 1; let n = 0, wet = 0, sx = 0, sy = 0;
    const a = Math.max(0, Math.floor(Math.min(x0, x1) - size)), b = Math.min(GW - 1, Math.ceil(Math.max(x0, x1) + size)), top = Math.max(0, Math.floor(Math.min(y0, y1) - size)), low = Math.min(PH - 1, Math.ceil(Math.max(y0, y1) + size));
    for (let y = low; y >= top; y--) for (let x = a, i = y * GW + a; x <= b; x++, i++) {
      if (pc[i] !== color || t - pt[i] < FRESH) continue;
      const k = Math.max(0, Math.min(1, ((x - x0) * dx + (y - y0) * dy) / len)), ex = x - x0 - k * dx, ey = y - y0 - k * dy, r = size - (pv[i] * 7 & 15) * .11 * Z; if (ex * ex + ey * ey > r * r) continue;
      if (pw[i]) { pw[i] = 0; pt[i] = t; wet++; this.picDirty = true; continue; }
      if (this.loosen(i)) { n++; sx += x; sy += y; }
    }
    if (n) { this.emit({ t: 'rub', x: sx / n, y: sy / n, color, n }); const q = this.box; if (q && q.color === color) { q.a = Math.min(q.a, a); q.b = Math.max(q.b, b); q.top = Math.min(q.top, top); q.low = Math.max(q.low, low); } else { if (q) this.crumbs(q); this.box = { a, b, top, low, color }; } }
    if (wet) this.emit({ t: 'wet', x: x1, y: y1, color, n: wet });
    return n;
  }
  // Bits a stroke left standing come along by themselves.
  crumbs({ a, b, top, low, color }) {
    const { pc, pw, pt, seen, list } = this, mark = ++this.mark, t = this.t; a = Math.max(0, a - 3); b = Math.min(GW - 1, b + 3); top = Math.max(0, top - 3); low = Math.min(PH - 1, low + 3);
    for (let y = low; y >= top; y--) for (let x = a; x <= b; x++) {
      const s = y * GW + x; if (pc[s] !== color || seen[s] === mark) continue; let end = 0, keep = false; seen[s] = mark; list[end++] = s;
      for (let h = 0; h < end; h++) { const i = list[h], X = i % GW; if (pw[i] || t - pt[i] < FRESH) keep = true; for (let q = 0; q < 4; q++) { const j = q === 0 ? i - GW : q === 1 ? i + GW : q === 2 ? (X ? i - 1 : -1) : X < GW - 1 ? i + 1 : -1; if (j >= 0 && j < P && pc[j] === color && seen[j] !== mark) { seen[j] = mark; list[end++] = j; } } }
      if (end < CRUMB && !keep) for (let h = 0; h < end; h++) this.loosen(list[h]);
    }
  }
  // The last grains of a colour in a picture would be a pain to find. They fall on their own.
  sweep() {
    const { count, first, pc, pd } = this, few = (d, k) => count[d][k] && count[d][k] < first[d][k] && count[d][k] <= Math.min(REST, first[d][k] * .12), all = this.tidy && this.picLeft && this.picLeft <= 300 * Z * Z;
    if (!all) { let any = false; for (let d = 0; d < count.length && !any; d++) for (let k = 1; k < 7; k++) if (few(d, k)) any = true; if (!any) return; }
    for (let i = P - 1, n = 0; i >= 0 && n < 40 * Z * Z; i--) if (pc[i] && (all || few(pd[i], pc[i])) && this.loosen(i)) n++;
  }
  // A whole patch of one colour (or, on the counter, all waiting sand of that colour) goes straight to its buckets, also to those still in the queue.
  pinch(x, y) {
    x |= 0; y |= 0; const { pc, seen, list, c } = this, R = 10 * Z, low = y >= PH - 2, A = low ? c : pc, H = low ? GH : PH; let s = -1, best = R * R;
    for (let dy = -R; dy <= R; dy++) for (let dx = -R; dx <= R; dx++) { const X = x + dx, Y = y + dy, q = dx * dx + dy * dy, i = Y * GW + X; if (X >= 0 && X < GW && Y >= 0 && Y < H && q < best && A[i] && A[i] < SILT) { best = q; s = i; } }
    if (s < 0) return 0; if (low) return this.send(c[s]);
    const k = pc[s], mark = ++this.mark; let end = 0, n = 0; seen[s] = mark; list[end++] = s;
    for (let h = 0; h < end; h++) { const i = list[h], X = i % GW; for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { const j = i + dy * GW + dx; if (j < 0 || j >= P || X + dx < 0 || X + dx >= GW || pc[j] !== k || seen[j] === mark) continue; seen[j] = mark; list[end++] = j; } }
    const patch = list.slice(0, end).sort(); for (let h = end - 1; h >= 0; h--) if (this.loosen(patch[h], GLOW)) n++; else this.todo.push(patch[h], k); return n;
  }
  send(only = 0) { const { c, f } = this; let n = 0; for (let i = 0; i < N; i++) { const k = c[i]; if (k && k < SILT && !f[i] && (!only || k === only)) { f[i] = GLOW; this.glowing[k]++; n++; } } this.shining += n; if (n) this.wake(); return n; }
  tilt() { this.tiltT = 70; return this.send(); }

  // ---------------------------------------------------------------- brass and treasures
  // inside(x, y) -> true where there is brass
  walls(inside) { for (let y = 0; y < GH; y++) for (let x = 0; x < GW; x++) if (inside(x, y)) this.c[y * GW + x] = WALL; }
  // A treasure behind picture depth-1 (see it where pd >= depth). It comes free once it is uncovered, and sinks through sand.
  addThing(type, x, y, depth = 1) { const { w, h } = THINGS[type], o = { type, x: Math.max(0, Math.min(GW - w, x | 0)), y: Math.max(0, Math.min(PH - h, y | 0)), w, h, depth, free: false, got: false, vy: 0, go: 0 }; this.things.push(o); return o; }
  covered(o) { let n = 0, all = 0; for (let y = o.y + 2; y < o.y + o.h - 2; y += 3) for (let x = o.x + 2; x < o.x + o.w - 2; x += 3) { all++; if (this.pc[y * GW + x] && this.pd[y * GW + x] < o.depth) n++; } return n / all; }
  paint(o, k) { for (let y = o.y; y < Math.min(GH, o.y + o.h); y++) this.c.fill(k, y * GW + o.x, y * GW + o.x + o.w); }
  blocked(o, dx, dy) { const { c } = this, x0 = o.x + dx, y0 = o.y + dy; if (x0 < 0 || x0 + o.w > GW || y0 + o.h > GH) return true; if (dy) { for (let x = x0; x < x0 + o.w; x++) if (c[(y0 + o.h - 1) * GW + x] >= WALL) return true; } else { const x = dx > 0 ? x0 + o.w - 1 : x0; for (let y = y0; y < y0 + o.h; y++) if (c[y * GW + x] >= WALL) return true; } return false; }
  trade(i, j) { if (this.c[i] && this.c[i] < WALL) this.move(i, j); this.touch(j % GW, j / GW | 0); this.touch(i % GW, i / GW | 0); } // the grain in its way goes where it came from
  shift(o, dx, dy) {
    this.paint(o, EMPTY);
    if (dy) for (let x = o.x; x < o.x + o.w; x++) this.trade((o.y + o.h) * GW + x, o.y * GW + x); else for (let y = o.y; y < o.y + o.h; y++) this.trade(y * GW + (dx > 0 ? o.x + o.w : o.x - 1), y * GW + (dx > 0 ? o.x : o.x + o.w - 1));
    o.x += dx; o.y += dy; this.paint(o, THING); this.awake = 4;
  }
  treasures() {
    const { c } = this;
    for (const o of this.things) {
      if (o.got) continue; const X = o.x + o.w / 2, Y = o.y + o.h / 2;
      if (!o.free) {
        if (this.t % 6 || this.covered(o) > .12) continue; o.free = true; this.emit({ t: 'free', type: o.type, x: X, y: Y });
        for (let y = o.y; y < o.y + o.h; y++) for (let x = o.x; x < o.x + o.w; x++) { const i = y * GW + x; if (!c[i] || c[i] >= WALL) continue; let j = i - GW; while (j >= 0 && c[j]) j -= GW; if (j >= 0) this.move(i, j); else this.lose(i); } this.paint(o, THING); this.wake(); continue;
      }
      let sand = false; for (let x = o.x; x < o.x + o.w && !sand; x += 2) { const i = (o.y + o.h) * GW + x; sand = i < N && c[i] > 0; }
      o.vy = sand ? Math.min(14 * Z, o.vy + 2) : Math.min(this.max * .8, o.vy + this.acc); let m = (o.vy + (this.rnd() & 15)) >> 4;
      while (m-- > 0) {
        if (o.y + o.h >= GH) { o.got = true; this.paint(o, EMPTY); this.wake(); this.emit({ t: 'got', type: o.type, x: X, y: Y }); break; }
        if (!this.blocked(o, 0, 1)) { this.shift(o, 0, 1); continue; }
        let sum = 0, n = 0; for (let x = o.x; x < o.x + o.w; x++) if (c[(o.y + o.h) * GW + x] >= WALL) { sum += x; n++; } // rolls off brass, away from where it touches
        const off = X - .5 - sum / n; if (!o.go) o.go = Math.abs(off) < 1 ? (this.rnd() & 1 ? 1 : -1) : Math.sign(off); if (this.blocked(o, o.go, 0)) o.go = -o.go; for (let q = 0; q < Z && !this.blocked(o, o.go, 0); q++) this.shift(o, o.go, 0); o.vy = 16; break;
      }
      if (!o.got && !this.blocked(o, 0, 1)) o.go = 0;
    }
  }
  lose(i) { const k = this.c[i]; this.loose[k]--; if (this.f[i]) { this.glowing[k]--; this.shining--; } this.c[i] = this.f[i] = this.w[i] = 0; this.lost++; this.take(-1, k, true); } // no room at all: paid in by hand

  // ---------------------------------------------------------------- to the buckets
  // open[k], glow[k]: the docks that take loose / glowing sand of colour k right now (or nothing).
  route(open, glow) {
    const table = docks => { if (!docks?.length) return null; const a = new Int16Array(GW); for (let x = 0; x < GW; x++) { let best = 9999; for (const i of docks) { const l = this.docks[i] - this.half, r = this.docks[i] + this.half - 1, q = x < l ? l - x : x > r ? r - x : 0; if (Math.abs(q) < Math.abs(best)) best = q; } a[x] = best; } return a; };
    for (let k = 1; k < 7; k++) { this.aim[k] = table(open[k]); this.aimGlow[k] = table(glow[k]); } this.awake = 4;
  }
  get waiting() { let n = 0; for (let k = 1; k < 7; k++) if (!this.aim[k]) n += this.loose[k] - this.glowing[k]; return n; }
  swap(i, j) { const { c, v, f, w, u, m } = this; let t = c[i]; c[i] = c[j]; c[j] = t; t = v[i]; v[i] = v[j]; v[j] = t; t = f[i]; f[i] = f[j]; f[j] = t; t = w[i]; w[i] = w[j]; w[j] = t; t = u[i]; u[i] = 0; u[j] = t; m[j] = m[i]; m[i] = 0; }
  // The grain at i leaves through the opening at x, if that isn't choked and its bucket has room.
  out(i, x) {
    const d = this.dockAt[x], k = this.c[i], q = this.poured[d]; if (!q || q.n >= this.gush || !this.take(d, k, this.f[i] > 0)) return false;
    q.n++; q.x += x; q.color = k; this.loose[k]--; if (this.f[i]) { this.glowing[k]--; this.shining--; } this.c[i] = this.f[i] = this.w[i] = this.u[i] = 0; return true;
  }
  // Sand with a bucket sinks through the rest and runs along the floor to its opening. The pile above slumps after it.
  seek() {
    const { c, f, m, aim, aimGlow, run } = this, tick = (this.t % 250) + 1, top = PH - 60 * Z, deep = bottom - 8 * Z; let moved = 0, any = false;
    for (let k = 1; k < 7; k++) if ((aim[k] && this.loose[k]) || this.glowing[k]) any = true; if (!any) return 0;
    for (let y = bottom - 1; y >= top; y--) for (let x = 0, i = y * GW; x < GW; x++, i++) { // down, through sand that has to wait
      const k = c[i]; if (!k || k >= SILT || m[i] === tick || !(f[i] ? aimGlow[k] : aim[k])) continue; let j = i, n = 2 + (this.rnd() & 3);
      while (n-- > 0 && j + GW < N) { const o = c[j + GW]; if (!o || o >= SILT || (f[j + GW] ? aimGlow[o] : aim[o])) break; j += GW; }
      if (j !== i) { m[i] = tick; this.swap(i, j); this.touch(x, y); this.touch(x, j / GW | 0); moved++; }
    }
    // Along the floor, each row twice and from the openings outwards: so a row moves up like a train. Further away more rows run, so the heap tapers towards its opening.
    for (let y = bottom; y > deep; y--) { const flip = this.rnd() & 1, h = bottom - y, near = Math.max(0, (h - 6) * 1.5);
      for (let way = 0; way < 2; way++) for (let q = 0, e = way === flip ? 1 : -1, i = y * GW + (e > 0 ? 0 : GW - 1); q < GW; q++, i += e) {
        const k = c[i]; if (!k || k >= SILT || m[i] === tick) continue;
        const A = f[i] ? aimGlow[k] : aim[k]; if (!A) continue; const x = e > 0 ? q : GW - 1 - q, d0 = A[x]; if (d0 * e >= 0) continue; if (d0 * -e < near) continue;
        const a = -e; let j = i, xx = x, n = run - (h >> 2) - (this.rnd() & 1);
        for (; n > 0; n--) { if (h < 4 && !A[xx + a] && this.out(i, xx + a)) { j = -1; break; } const s = c[j + a]; if (s >= SILT) break; if (s) { const B = f[j + a] ? aimGlow[s] : aim[s]; if (B && (s === k || B[xx + a] * a > 0)) break; } j += a; xx += a; } // passes waiting sand and sand that wants the other way
        if (j < 0) { this.touch(x, y); moved++; } else if (j !== i) { m[i] = tick; this.swap(i, j); this.touch(x, y); this.touch(xx, y); moved++; }
      }
    }
    return moved;
  }

  // ---------------------------------------------------------------- loose sand
  wake() { this.awake = 4; this.lo.fill(0); this.hi.fill(GW - 1); }   // look at every grain again
  touch(x, y) { const { lo, hi } = this, a = x - FAR, b = x + FAR; if (a < lo[y]) lo[y] = a; if (b > hi[y]) hi[y] = b; if (y) { if (a < lo[y - 1]) lo[y - 1] = a; if (b > hi[y - 1]) hi[y - 1] = b; } } // only around x,y
  move(i, j) { const { c, v, u, f, w } = this; c[j] = c[i]; v[j] = v[i]; u[j] = u[i]; f[j] = f[i]; w[j] = w[i]; c[i] = f[i] = w[i] = 0; u[i] = 0; }
  flow() {
    const { c, v, u, f, w, max, lo, hi, lo2, hi2, acc, aim, aimGlow, poured, dockAt } = this, step = Math.max(1, Math.round(acc)), part = this.t * 7 & 15, light = this.g < .8, pull = light ? 48 : 64, soft = (light ? .45 : .65) * 65536;
    lo2.set(lo); hi2.set(hi); lo.fill(GW); hi.fill(-1); let moved = 0, r = this.r;
    for (let y = bottom; y >= 0; y--) {
      const from = Math.max(0, Math.min(lo[y], lo2[y])), to = Math.min(GW - 1, Math.max(hi[y], hi2[y])); if (from > to) continue;
      r = (Math.imul(r, 1664525) + 1013904223) | 0; const e = r < 0 ? 1 : -1, row = y * GW, floor = y === bottom, low = y >= PH - 8; let a0 = GW, b0 = -1; // a0..b0: where grains left this row
      for (let x = e > 0 ? from : to, n = to - from + 1; n > 0; n--, x += e) {
        const i = row + x, k = c[i]; if (k === 0 || k > SILT) continue; let j = i, yy = y, xx = x, nu = u[i], sp = nu >> 3;
        const under = floor ? WALL : c[i + GW];
        if (under === 0 || (under < WALL && u[i + GW] & AIR) || (floor && dockAt[x] >= 0 && (f[i] ? aimGlow[k] : aim[k])?.[x] === 0)) { // in the air, or on something that is: a clump falls as one
          sp = Math.min(max + (v[i] & 7) * 2, sp + step); if (sp < pull && y > bottom - 12 && dockAt[x] >= 0 && (f[i] ? aimGlow[k] : aim[k])?.[x] === 0) sp = pull; let m = (sp + part) >> 4, out = false; if (!m && (floor || (under === 0 && !light))) m = 1;
          while (m > 0) { if (yy < bottom) { if (c[j + GW] !== 0) break; j += GW; yy++; } else { const d = dockAt[x]; out = d >= 0 && (f[i] ? aimGlow[k] : aim[k])?.[x] === 0 && this.out(i, x); break; } m--; }
          if (out) { moved++; if (x < a0) a0 = x; if (x > b0) b0 = x; continue; }
          const on = yy < bottom ? c[j + GW] : WALL; nu = sp << 3 | nu & 3 | (on === 0 || (on < WALL && u[j + GW] & AIR) || (yy === bottom && dockAt[x] >= 0 && (f[i] ? aimGlow[k] : aim[k])?.[x] === 0) ? AIR : 0);
        } else {
          const L = x > 0 && c[i - 1] === 0, R = x < GW - 1 && c[i + 1] === 0; if (!L && !R) { if (nu) u[i] = 0; continue; }
          r = (Math.imul(r, 1664525) + 1013904223) | 0; const luck = r >>> 16; let a = WAY[nu & 3] || (r & 32768 ? 1 : -1);
          if (y > 4 && c[i - GW] && c[i - 3 * GW] && c[i - 3 * GW] < WALL) {       // a wall with weight on it: bulges, and the sand above sinks into it
            const H = y < 24 ? .5 : c[i - 24 * GW] ? 1 : c[i - 12 * GW] ? .7 : .4; if (luck < H * soft * 1.4) {
              a = L && R ? a : L ? -1 : 1; let g = 1 + ((r & 1023) * (14 * Z) >> 10), q = i, X = x; while (g > 0 && X - a >= 0 && X - a < GW && c[q - a] !== 0 && c[q - a] < WALL) { q -= a; X -= a; g--; }
              c[i + a] = c[i]; v[i + a] = v[i]; f[i + a] = f[i]; w[i + a] = w[i]; u[i + a] = 40 << 3 | (a > 0 ? 2 : 1);
              for (let z = i; z !== q; z -= a) { c[z] = c[z - a]; v[z] = v[z - a]; f[z] = f[z - a]; w[z] = w[z - a]; u[z] = 0; } c[q] = f[q] = w[q] = 0; u[q] = 0;
              moved++; const l = Math.min(X, x + a), h = Math.max(X, x + a); if (l < a0) a0 = l; if (h > b0) b0 = h; if (l - FAR < lo[y]) lo[y] = l - FAR; if (h + FAR > hi[y]) hi[y] = h + FAR; continue;
            }
          }
          if (!floor) {
            const look = (v[i] * 11 & 255) < (low ? 90 : 60) ? 3 : low || (v[i] & 1) ? 2 : 1; // some grains roll further than others: no stairs
            if (sp < 8 && luck > soft) { let can = false; for (const z of [1, -1]) for (let q = 1; q <= look; q++) { const X = x + z * q; if (X < 0 || X >= GW || c[i + z * q] !== 0) break; if (c[i + z * q + GW] === 0) { can = true; break; } } if (can) { moved++; if (x < a0) a0 = x; if (x > b0) b0 = x; if (x - FAR < lo[y]) lo[y] = x - FAR; if (x + FAR > hi[y]) hi[y] = x + FAR; continue; } if (nu) u[i] = 0; continue; } // lets go a moment later: soft avalanches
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
    for (let i = 0; i < poured.length; i++) { const q = poured[i]; if (q.n) { this.emit({ t: 'pour', dock: i, color: q.color, n: q.n, x: q.x / q.n }); q.n = q.x = 0; } }
    this.r = r; return moved;
  }

  // Where sand stands much higher than next to it, the heap shears: a few grains move over at the foot of the step and everything above sinks. Towers turn into cones in a moment.
  slump() {
    const { c, v, u, f, w, lo, hi } = this, T = this.top ||= new Int16Array(GW), cap = this.g < .8 ? 5 : 10; let a = GW, b = -1, moved = 0;
    for (let y = 0; y < GH; y++) { if (lo[y] < a) a = lo[y]; if (hi[y] > b) b = hi[y]; } a = Math.max(0, a - 2); b = Math.min(GW - 1, b + 2); if (a > b) return 0;
    for (let x = a; x <= b; x++) { let y = 0, i = x; while (y < GH && (c[i] === 0 || (y < bottom && c[i + GW] === 0))) { y++; i += GW; } if (y < bottom && u[i] & AIR && c[i] < WALL) { const h = GH - y; if (!c[i + (h >> 2) * GW] || !c[i + (h >> 1) * GW] || !c[(GH - 2) * GW + x]) y = -1; } T[x] = y; }
    for (let turn = 0, e = this.rnd() & 1 ? 1 : -1; turn < 2; turn++, e = -e) for (let n = b - a, x = e > 0 ? a : b; n > 0; n--, x += e) for (let z = x, o = x + e, q = 0; q < 2; q++, z = x + e, o = x) { // z gives, o gets
      const t = T[z], t1 = T[o]; if (t < 0 || t1 < 0 || t1 - t < 3) continue; let k = Math.min(cap, (t1 - t - 1 - (this.rnd() & 1)) >> 1), got = 0; const d = o - z;
      for (let y = t1 - 1, i = y * GW + z; got < k; got++, y--, i -= GW) { if (c[i] === 0 || c[i] > SILT || c[i + d] !== 0) break; c[i + d] = c[i]; v[i + d] = v[i]; f[i + d] = f[i]; w[i + d] = w[i]; u[i + d] = d > 0 ? 2 : 1; c[i] = 0; }
      if (!got) continue; moved += got; let y = t1 - got - 1, i = y * GW + z;
      for (; y >= t && c[i] !== 0 && c[i] <= SILT; y--, i -= GW) { const j = i + got * GW; c[j] = c[i]; v[j] = v[i]; f[j] = f[i]; w[j] = w[i]; u[j] = u[i]; c[i] = 0; }
      for (let r = i + GW, e = r + got * GW; r < e; r += GW) { f[r] = w[r] = 0; u[r] = 0; } // the cells that got free at the top
      const l = Math.min(z, o) - FAR, h = Math.max(z, o) + FAR; for (let r = Math.max(0, y); r < t1; r++) { if (l < lo[r]) lo[r] = l; if (h > hi[r]) hi[r] = h; } T[z] = y + 1 + got; T[o] = t1 - got;
    }
    return moved;
  }

  step() {
    this.t++; if (this.tiltT) { this.tiltT--; this.tiltNow = this.tiltT ? Math.sin((1 - this.tiltT / 70) * Math.PI * 2) * .8 * (this.tiltT / 70) : 0; }
    if (this.t % 10 === 0) { if (this.box) { const q = this.box; this.box = null; this.crumbs(q); } this.sweep(); }
    if (this.todo.length) { const q = this.todo; this.todo = []; for (let h = 0; h < q.length; h += 2) if (this.pc[q[h]] === q[h + 1] && !this.loosen(q[h], GLOW)) this.todo.push(q[h], q[h + 1]); }
    if (this.things.length) this.treasures();
    if (this.awake > 0) { const n = this.seek() + this.flow() + this.slump(); this.awake = n ? 4 : this.awake - 1; }
  }
}
