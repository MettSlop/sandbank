// The sand. A grid of grains, solid pieces in the air, treasures and wet lumps that move as one body. No DOM.
import { CELL, GW, GH, LIMIT, EMPTY, SILT, WALL, THING, THINGS } from './data.js';

const N = GW * GH, VEIN_EVERY = 3, HOLD = 9, WAVE = 7, FADE = 19, ERODE = 6, ROLL = 125;
const bottom = GH - 1;

export class Sim {
  constructor({ gravity = 1, seed = 1 } = {}) {
    this.c = new Uint8Array(N); this.v = new Uint8Array(N); this.f = new Uint8Array(N); this.w = new Uint8Array(N);
    this.s = new Uint8Array(N);          // speed, 1/16 grain per tick
    this.d = new Int8Array(N);           // the way a grain is sliding, so streams keep going the same way
    this.q = new Uint8Array(N);          // glowing: ticks until the wave arrives. wet: > 0 = drying
    this.edge = new Uint8Array(N);       // 1 = touches the left glass, 2 = the right. Brass is not glass.
    this.things = []; this.falling = []; this.events = []; this.on = null;
    this.g = gravity; this.acc = Math.max(1, Math.round(3.2 * gravity)); this.max = Math.round(80 * Math.sqrt(gravity)); this.slide = .45 + .55 * gravity;
    this.r = (seed * 2654435761) | 0; this.t = 0; this.awake = 2; this.dirty = true; this.quick = false; /* true: veins vanish at once (the bot is impatient) */ this.combo = 0; this.wet = false;
    this.glow = new Int32Array(N); this.glowN = 0;
    this.tiltNow = 0; this.tiltT = 0; this.tiltDir = 0; this.gustT = 0; this.gustDir = 0; this.gustPower = 1; this.draining = 0;
    this.seen = new Int32Array(N); this.mark = 0; this.list = new Int32Array(N * 2); this.dist = new Int16Array(N); this.lab = new Int16Array(N); this.wl = new Int32Array(N); this.lumps = null; this.fell = 0; this.drying = false; this.tops = new Int16Array(GW); this.sky = new Int16Array(GW); this.skyOk = false;
    this.lo = new Int16Array(GH); this.hi = new Int16Array(GH).fill(GW - 1); this.lo2 = new Int16Array(GH); this.hi2 = new Int16Array(GH); // the part of each row that may still move
    this.edges();
  }

  rnd() { this.r = (Math.imul(this.r, 1664525) + 1013904223) | 0; return this.r >>> 16; }
  emit(e) { if (this.on) this.on(e); if (this.events.length < 600 || e.t !== 'gone') this.events.push(e); if (this.events.length > 2000) this.events.length = 0; }
  get busy() { return this.awake > 0 || this.falling.length > 0 || this.glowN > 0 || this.tiltT > 0 || this.gustT > 0 || this.draining > 0; }
  // Something changed. wake: look at every grain again. stir + touch: only around x,y.
  wake() { this.stir(); this.lo.fill(0); this.hi.fill(GW - 1); }
  stir() { this.awake = 4; this.dirty = true; this.skyOk = false; }
  touch(x, y) { const { lo, hi } = this; for (let r = y > 0 ? y - 1 : 0; r <= y; r++) { if (x - 2 < lo[r]) lo[r] = x - 2; if (x + 2 > hi[r]) hi[r] = x + 2; } }

  // ---- setting up ----
  set(x, y, color, wet = 0) { const i = y * GW + x; this.c[i] = color; this.w[i] = wet; this.v[i] = this.rnd(); this.s[i] = this.d[i] = this.f[i] = this.q[i] = 0; if (wet) { this.wet = true; this.lumps = null; } }
  // inside(x, y) -> true where there is brass
  walls(inside) { for (let y = 0; y < GH; y++) for (let x = 0; x < GW; x++) if (inside(x, y)) this.set(x, y, WALL); this.edges(); this.wake(); }
  edges() { const { c, edge } = this; for (let y = 0; y < GH; y++) { const l = y * GW, r = l + GW - 1; edge[l] = c[l] === WALL ? 0 : 1; edge[r] = c[r] === WALL ? 0 : 2; } }
  addThing(type, x, y) {
    const k = THINGS[type], o = { type, x: Math.max(0, Math.min(GW - k.w, x | 0)), y: y | 0, w: k.w, h: k.h, got: false, vy: 0, go: 0 };
    for (let Y = o.y; Y < o.y + o.h; Y++) for (let X = o.x; X < o.x + o.w; X++) { const i = Y * GW + X; if (this.c[i] && this.c[i] < WALL) this.lift(X, Y); }
    this.things.push(o); this.paint(o, THING); this.wake(); return o;
  }
  paint(o, k) { for (let y = Math.max(0, o.y); y < Math.min(GH, o.y + o.h); y++) for (let x = o.x; x < o.x + o.w; x++) { const i = y * GW + x; this.c[i] = k; this.w[i] = this.s[i] = this.d[i] = this.q[i] = this.f[i] = 0; } }
  // Something wants this cell: the grain in it goes to the first free cell above.
  lift(x, y) { const i = y * GW + x; if (this.w[i]) this.lumps = null; let j = i - GW; while (j >= 0 && this.c[j]) j -= GW; if (j >= 0) this.move(i, j); else this.c[i] = 0; }
  move(i, j) { const { c, v, s, d, w, q } = this; c[j] = c[i]; v[j] = v[i]; s[j] = s[i]; d[j] = d[i]; w[j] = w[i]; q[j] = q[i]; c[i] = s[i] = d[i] = w[i] = q[i] = 0; }

  // ---- pieces ----
  hits(p, gx, gy) {
    const c = this.c;
    for (const [bx, by] of p.cells) { const x0 = gx + bx * CELL, y0 = gy + by * CELL; if (x0 < 0 || x0 + CELL > GW || y0 + CELL > GH) return true; for (let y = Math.max(0, y0); y < y0 + CELL; y++) for (let i = y * GW + x0, e = i + CELL; i < e; i++) if (c[i]) return true; }
    return false;
  }
  under(p, gx, gy) { // is something right below the piece?
    for (const [bx, by] of p.cells) { const x0 = gx + bx * CELL, y = gy + (by + 1) * CELL; if (y >= GH) return true; if (y < 0) continue; for (let i = y * GW + x0, e = i + CELL; i < e; i++) if (this.c[i]) return true; }
    return false;
  }
  meets(p, gx, gy, skip) { // another piece still in the air
    for (const o of this.falling) if (o !== skip) for (const [ax, ay] of p.cells) for (const [bx, by] of o.piece.cells) if (Math.abs(gx + ax * CELL - o.x - bx * CELL) < CELL && Math.abs(gy + ay * CELL - o.y - by * CELL) < CELL) return o;
    return null;
  }
  // Free, and reachable from above: sand comes in through the top, never straight under a ledge.
  fits(p, gx, gy) {
    if (gx < 0 || gx + p.w * CELL > GW || gy + p.h * CELL > GH) return false; const sky = this.skyline();
    for (const [bx, by] of p.cells) { const y = gy + (by + 1) * CELL; for (let x = gx + bx * CELL, e = x + CELL; x < e; x++) if (sky[x] < y) return false; }
    return !this.meets(p, gx, gy, null);
  }
  skyline() { const { c, sky } = this; if (!this.skyOk) { for (let x = 0; x < GW; x++) { let y = 0, i = x; while (y < GH && c[i] === 0) { y++; i += GW; } sky[x] = y; } this.skyOk = true; } return sky; }
  drop(p, gx, gy) { if (!this.fits(p, gx, gy)) return false; this.falling.push({ piece: p, x: gx, y: gy, vy: .6 * this.g, wx: 0 }); this.wake(); return true; }

  flyPieces() {
    const top = 5 * Math.sqrt(this.g);
    this.falling.sort((a, b) => b.y - a.y);
    for (const o of [...this.falling]) {
      const p = o.piece; let y = Math.floor(o.y);
      if (this.hits(p, o.x, y)) { this.burst(o, y); continue; }
      if (this.gustT) { o.wx += this.gustDir * .55 * this.gustPower; const k = Math.trunc(o.wx); if (k) { o.wx -= k; if (!this.hits(p, o.x + k, y) && !this.meets(p, o.x + k, y, o)) o.x += k; } }
      o.vy = Math.min(top, o.vy + .17 * this.g); const to = o.y + o.vy;
      while (true) {
        if (this.under(p, o.x, y)) { this.burst(o, y); break; }
        if (y + 1 > to) { o.y = to; break; }
        const m = this.meets(p, o.x, y + 1, o); if (m) { o.y = y; o.vy = Math.min(o.vy, m.vy); break; }
        y++; o.y = y;
      }
    }
  }
  burst(o, gy) {
    const p = o.piece, { c, s } = this, sp = Math.min(96, 24 + o.vy * 14) | 0, colors = []; let low = 0;
    for (const [bx, by, color] of p.cells) {
      if (!colors.includes(color)) colors.push(color); low = Math.max(low, by);
      for (let y = gy + by * CELL + CELL - 1, n = CELL; n--; y--) for (let x = o.x + bx * CELL, e = x + CELL; x < e; x++) {
        if (y < 0) continue; let i = y * GW + x; while (i >= 0 && c[i]) i -= GW; if (i < 0) continue;
        this.set(i % GW, i / GW | 0, color, p.wet ? 1 : 0); s[i] = p.wet ? 0 : sp;
      }
    }
    this.falling.splice(this.falling.indexOf(o), 1); this.wake();
    this.emit({ t: 'land', x: o.x + p.w * CELL / 2, y: Math.min(GH, gy + (low + 1) * CELL), colors });
  }

  // ---- loose sand ----
  flow() {
    const { c, v, s, d, w, f, acc, max } = this, slideOdds = this.slide * 65536, lean = this.tiltNow || (this.gustT ? this.gustDir * .3 * this.gustPower : 0), against = Math.abs(lean) * 65536, up = lean > 0 ? 1 : -1;
    const { lo, hi, lo2, hi2 } = this; lo2.set(lo); hi2.set(hi); lo.fill(GW); hi.fill(-1);
    let moved = 0, r = this.r;
    for (let y = bottom; y >= 0; y--) {
      const from = Math.max(0, Math.min(lo[y], lo2[y])), to = Math.min(GW - 1, Math.max(hi[y], hi2[y])); if (from > to) continue;
      r = (Math.imul(r, 1664525) + 1013904223) | 0;
      const dx = r < 0 ? 1 : -1, row = y * GW;
      for (let x = dx > 0 ? from : to, n = to - from + 1; n-- > 0; x += dx) {
        const i = row + x, k = c[i]; if (k === 0 || k > SILT || f[i] || w[i]) continue;
        if (y < bottom && c[i + GW] === 0) {                       // falling
          r = (Math.imul(r, 1664525) + 1013904223) | 0; moved++;
          const sp = Math.min(max, s[i] + acc); let m = (sp + (r >>> 28)) >> 4, j = i, yy = y;
          while (m > 0 && yy < bottom && c[j + GW] === 0) { j += GW; yy++; m--; }
          if (j !== i) { this.move(i, j); this.touch(x, y); } this.touch(x, yy); s[j] = sp; d[j] = 0; continue;
        }
        const L = x > 0 && c[i - 1] === 0, R = x < GW - 1 && c[i + 1] === 0;
        if (!L && !R) { if (s[i]) { s[i] = 0; d[i] = 0; } continue; }
        r = (Math.imul(r, 1664525) + 1013904223) | 0;
        let a = d[i] || (r < 0 ? 1 : -1), j = i, xx = x, yy = y, went = 0; const sp = s[i], roll = v[i] < ROLL;
        if (y < bottom) {
          if (sp === 0 && ((r >>> 8) & 0xffff) >= slideOdds && ((c[i + GW - 1] === 0 && L) || (c[i + GW + 1] === 0 && R))) { moved++; this.touch(x, y); continue; }
          for (let m = 1 + (sp >> 5); m > 0; m--) {
            if (against && a === -up && (this.rnd()) < against) break;
            const X = xx + a, X2 = X + a;
            if (yy < bottom && X >= 0 && X < GW && c[j + a] === 0) {
              if (c[j + a + GW] === 0) { xx = X; yy++; j += a + GW; went = 1; if (yy < bottom && c[j + GW] === 0) break; continue; }
              if (roll && X2 >= 0 && X2 < GW && c[j + 2 * a] === 0 && c[j + 2 * a + GW] === 0) { xx = X2; yy++; j += 2 * a + GW; went = 1; continue; }
            }
            if (!went && m === 1 + (sp >> 5)) {                    // blocked at once: try the other way
              const b = -a, Y = xx + b, Y2 = Y + b;
              if (Y >= 0 && Y < GW && c[j + b] === 0 && (c[j + b + GW] === 0 || (roll && Y2 >= 0 && Y2 < GW && c[j + 2 * b] === 0 && c[j + 2 * b + GW] === 0))) { a = b; m++; if (m > 8) break; continue; }
            }
            break;
          }
        }
        if (went) { this.move(i, j); this.touch(x, y); this.touch(xx, yy); s[j] = Math.min(64, sp + acc * 2); d[j] = a; moved++; continue; }
        if (sp >= 20) {                                            // landed hard with room beside it: skid
          let m = sp >> 4; while (m-- > 0 && xx + a >= 0 && xx + a < GW && c[j + a] === 0 && (yy === bottom || c[j + GW] !== 0)) { j += a; xx += a; }
          if (j !== i) { this.move(i, j); this.touch(x, y); this.touch(xx, yy); moved++; } s[j] = sp >> 1; d[j] = a; if (j === i) s[j] = 0; continue;
        }
        if (sp) s[i] = 0; if (d[i]) d[i] = 0;
      }
    }
    this.r = r; return moved;
  }

  // Tilting and wind: the top layer of every column slides over to the next one, in order, like a sheet.
  shear(a, depth, climb) {
    const { c, f, w, tops } = this; let moved = 0;
    for (let x = 0; x < GW; x++) { let y = 0, i = x; while (y < GH && c[i] === 0) { y++; i += GW; } tops[x] = y; }
    for (let n = GW - 1, x = a > 0 ? GW - 2 : 1; n--; x -= a) {
      const t = tops[x], u = tops[x + a], r = this.rnd(), rise = (r & 1023) < climb * 1024 ? 1 : 0; let m = Math.min(depth - (r >>> 14), (u - t + rise + 1) >> 1, u - 1);
      if (m <= 0) continue; let k = 0; while (k < m && t + k < GH) { const i = (t + k) * GW + x; if (c[i] > SILT || w[i] || f[i]) break; k++; } m = k; if (!m) continue;
      for (let k = m - 1; k >= 0; k--) this.move((t + k) * GW + x, (u - m + k) * GW + x + a); tops[x] = t + m; tops[x + a] = u - m; moved += m;
    }
    for (const o of this.things) if (!o.got && (this.t & 1) && depth > 6) this.shift(o, a);
    return moved;
  }
  tilt(dir) { if (this.tiltT || this.draining) return false; this.tiltDir = dir < 0 ? -1 : 1; this.tiltT = 90; this.wake(); return true; }
  gust(dir, power = 1) { this.gustDir = dir < 0 ? -1 : 1; this.gustPower = power; this.gustT = 64; this.wake(); this.emit({ t: 'gust', dir: this.gustDir }); }

  // ---- treasures and wet lumps: bodies ----
  shift(o, a) { // one grain sideways, if nothing is in the way
    const x = a > 0 ? o.x + o.w : o.x - 1; if (x < 0 || x >= GW) return false; for (let y = Math.max(0, o.y); y < Math.min(GH, o.y + o.h); y++) if (this.c[y * GW + x]) return false;
    this.paint(o, EMPTY); o.x += a; this.paint(o, THING); this.wake(); return true;
  }
  // A grain is being squashed: push it out sideways (never through brass).
  shove(i) {
    const { c } = this, x = i % GW, y = i / GW | 0, flip = this.rnd() & 1 ? 1 : -1; let l = true, r = true;
    for (let k = 1; k < 70; k++) for (const a of [flip, -flip]) {
      if (!(a > 0 ? r : l)) continue; const X = x + a * k; if (X < 0 || X >= GW || c[y * GW + X] === WALL) { if (a > 0) r = false; else l = false; continue; }
      for (const dy of [1, 0, -1, -2]) { const Y = y + dy; if (Y < GH && Y >= 0 && !c[Y * GW + X]) { const j = Y * GW + X; this.move(i, j); this.touch(x, y); this.touch(X, Y); this.s[j] = 20; this.d[j] = a; return true; } }
    }
    return false;
  }
  bodies() {
    const { c, f, w, lab, things } = this; let any = false; const open = this.draining * 1.6;
    for (let pass = 0; pass < 6; pass++) {
      const all = [], live = things.filter(o => !o.got);
      for (const o of live) all.push({ o, sup: false, on: [], n: 0, hard: 0, lo: 999, hi: -1, soft: [] });
      if (this.wet) { if (!pass && this.drying) this.dry(); if (!this.lumps) this.gather(); for (const l of this.lumps) all.push({ l, sup: false, on: [], n: 0, hard: 0, lo: 999, hi: -1, soft: [] }); }
      if (!all.length) return any;
      const look = (B, j) => { // what is below this cell?
        if (j >= N) { if (!(this.draining && Math.abs(j % GW - GW / 2) < open)) { B.hard++; B.sup = true; } return; }
        const k = c[j]; B.n++; if (!k) return; const x = j % GW;
        if (k === THING) { const t = live.findIndex(o => x >= o.x && x < o.x + o.w && (j / GW | 0) >= o.y && (j / GW | 0) < o.y + o.h); if (t >= 0) B.on.push(all[t]); }
        else if (w[j] && !f[j] && lab[j]) B.on.push(all[live.length + lab[j] - 1]);
        else if (k < WALL && !f[j]) B.soft.push(j); else B.hard++;
        B.lo = Math.min(B.lo, x); B.hi = Math.max(B.hi, x);
      };
      for (let b = 0; b < all.length; b++) {
        const B = all[b], o = B.o;
        if (o) for (let x = o.x; x < o.x + o.w; x++) look(B, (o.y + o.h) * GW + x); else for (const j of B.l.feet) look(B, j);
        // Hardly anything holds it up: the grains below give way.
        if (B.soft.length && !B.hard && !B.on.length && B.soft.length < B.n * (o ? .34 : .2)) { B.soft = B.soft.filter(j => !this.shove(j)); any = true; }
        if (B.soft.length || B.hard) B.sup = true;
      }
      for (let go = true; go;) { go = false; for (const B of all) if (!B.sup && B.on.some(k => k.sup)) go = B.sup = true; }
      if (!pass) for (const B of all) if (B.o && B.sup) this.roll(B);
      const fall = all.filter(B => {
        if (B.sup) { if (B.o) B.o.vy = 0; else B.l.v = 0; return false; }
        const me = B.o || B.l, key = B.o ? 'vy' : 'v'; if (!pass) me[key] = Math.min(this.max, me[key] + this.acc);
        return !pass || me[key] >= pass * 16;
      });
      if (!fall.length) return any; any = true;
      for (const B of fall) if (B.o) this.paint(B.o, EMPTY);
      for (const B of fall) if (!B.o) { const L = this.wl.subarray(B.l.a, B.l.b).sort(); for (let h = L.length - 1; h >= 0; h--) { const i = L[h]; if (i + GW < N) this.move(i, i + GW); else c[i] = w[i] = 0; } this.lumps = null; this.fell = B.l.v; }
      for (const B of fall) if (B.o) { B.o.y++; this.paint(B.o, THING); }
      this.wake();
    }
    return any;
  }
  // A treasure that rests on one side only, or on a narrow peg, slides off.
  roll({ o, lo, hi, n, hard, on }) {
    if (!n || hi < 0 || o.y + o.h >= GH) return; const mid = o.x + o.w / 2 - .5; let a = 0;
    if (hi < mid - 1) a = 1; else if (lo > mid + 1) a = -1; else if (hard && hi - lo < o.w * .45) a = Math.abs(mid - (lo + hi) / 2) > .6 ? Math.sign(mid - (lo + hi) / 2) : o.go || (this.rnd() & 1 ? 1 : -1);
    if (a) { o.go = a; if (!this.shift(o, a) && hard && hi - lo < o.w * .45) { o.go = -a; this.shift(o, -a); } }
  }
  // Wet grains that touch hold together as one lump. Worked out again only after something changed.
  gather() {
    const { w, f, lab, wl } = this, v = this.fell; this.fell = 0; lab.fill(0); this.lumps = []; let end = 0;
    for (let i = 0; i < N; i++) if (w[i] && !f[i] && !lab[i]) {
      const id = this.lumps.length + 1, a = end, feet = []; lab[i] = id; wl[end++] = i;
      for (let h = a; h < end; h++) { const j = wl[h], x = j % GW; if (j + GW >= N || !w[j + GW] || f[j + GW]) feet.push(j + GW); for (let k = 0; k < 4; k++) { const n = k === 0 ? j - GW : k === 1 ? j + GW : k === 2 ? (x ? j - 1 : -1) : x < GW - 1 ? j + 1 : -1; if (n >= 0 && n < N && w[n] && !f[n] && !lab[n]) { lab[n] = id; wl[end++] = n; } } }
      this.lumps.push({ a, b: end, feet, v });
    }
    this.wetN = end; if (!end) this.wet = false;
  }
  dry() { // drying spreads through a lump, two grains a tick
    if (!this.lumps) this.gather(); const { w, q, wl: list, wetN: end } = this; let n = 0, at = -1; this.drying = false;
    for (let h = 0; h < end; h++) { const i = list[h]; if (q[i] !== 1) continue; const x = i % GW; for (const k of [-GW, GW, -1, 1, -2, 2, -GW * 2, GW * 2]) { const j = i + k; if (j >= 0 && j < N && Math.abs(j % GW - x) < 3 && w[j] && !this.f[j] && !q[j]) q[j] = 2; } w[i] = 0; q[i] = 0; this.s[i] = 0; n++; if (at < 0 || this.rnd() % n === 0) at = i; }
    for (let h = 0; h < end; h++) { const i = list[h]; if (q[i] === 2 && w[i]) { q[i] = 1; this.drying = true; } }
    if (n) { this.lumps = null; this.wake(); this.emit({ t: 'dry', x: at % GW, y: at / GW | 0 }); }
  }

  // ---- veins ----
  veins() {
    const { c, f, edge, seen, list } = this, mark = ++this.mark; let found = 0;
    for (let s = 0; s < N; s += GW) {
      const k = edge[s] ? c[s] : 0; if (!k || k >= SILT || f[s] || seen[s] === mark) continue;
      let end = 0, right = false; seen[s] = mark; list[end++] = s;
      for (let h = 0; h < end; h++) {
        const i = list[h], X = i % GW; if (edge[i] & 2) right = true;
        for (let dy = -GW; dy <= GW; dy += GW) for (let dx = -1; dx <= 1; dx++) { const j = i + dy + dx; if (j < 0 || j >= N || X + dx < 0 || X + dx >= GW || seen[j] === mark || c[j] !== k || f[j]) continue; seen[j] = mark; list[end++] = j; }
      }
      if (right) { this.combo++; found++; const sum = this.vanish(k, end); this.emit({ t: 'clear', color: k, n: sum.n, silt: sum.silt, combo: this.combo, x: GW / 2, y: sum.y }); }
    }
    return found;
  }
  // The first n cells of `list` light up. The glow runs from the left wall to the right, then they're gone.
  // Crumbs of the same colour right beside them go too, and silt next to them washes away.
  vanish(k, n, from = -1) {
    const { c, f, q, dist, list, edge } = this, src = list.slice(0, n), mark = ++this.mark, seen = this.seen; let end = 0, silt = 0, my = 0, mn = 0;
    const put = (i, D) => { seen[i] = mark; dist[i] = D; list[end++] = i; };
    if (from >= 0) put(from, 0); else for (const i of src) if (edge[i] & 1) put(i, 0);
    for (let h = 0; h < end; h++) {
      const i = list[h], x = i % GW, D = dist[i] + 1; if (Math.abs(x - GW / 2) < 6) { my += i / GW | 0; mn++; }
      for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) { const j = i + dy * GW + dx; if (j < 0 || j >= N || x + dx < 0 || x + dx >= GW || seen[j] === mark || c[j] !== k || f[j]) continue; put(j, D); }
    }
    const light = (i, D) => { f[i] = this.quick ? 1 : 255; this.s[i] = this.d[i] = 0; q[i] = this.quick ? 0 : Math.min(255, from >= 0 ? D / 5 : HOLD + D / WAVE); this.glow[this.glowN++] = i; };
    for (let h = 0; h < end; h++) light(list[h], dist[list[h]]);
    for (let h = 0, e = end; h < e; h++) {
      const i = list[h], x = i % GW; if (c[i - 1] === k && c[i + 1] === k && c[i - GW] === k && c[i + GW] === k) continue;
      for (let dy = -ERODE; dy <= ERODE; dy++) for (let dx = -ERODE; dx <= ERODE; dx++) { const j = i + dy * GW + dx; if (j < 0 || j >= N || x + dx < 0 || x + dx >= GW || c[j] !== SILT || f[j] || dx * dx + dy * dy > ERODE * ERODE) continue; light(j, dist[i] + 8); silt++; }
    }
    this.lumps = null; this.wake(); return { n: end, silt, y: mn ? my / mn | 0 : list[0] / GW | 0 };
  }
  fade() {
    const { c, f, q, w, glow } = this; let n = 0, k = 0;
    for (let h = 0; h < this.glowN; h++) {
      const i = glow[h]; if (q[i]) { q[i]--; glow[n++] = i; continue; } if (f[i] > FADE) { f[i] -= FADE; glow[n++] = i; continue; }
      const x = i % GW, y = i / GW | 0; if (!(this.rnd() % 14)) this.emit({ t: 'gone', x, y, color: c[i] }); c[i] = f[i] = w[i] = 0; k++; this.touch(x, y);
      if (this.wet) for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) { const j = i + dy * GW + dx; if (j >= 0 && j < N && x + dx >= 0 && x + dx < GW && w[j] && !f[j] && !q[j]) { q[j] = 1; this.drying = true; } }
    }
    this.glowN = n; if (k) this.stir(); return k;
  }
  // Takes the whole lump of one colour at x,y (or the nearest grain, fingers are fat). Silt: only a good bite.
  pinch(x, y) {
    const { c, f, list } = this; x |= 0; y |= 0; let best = -1, bd = 82;
    for (let dy = -9; dy <= 9; dy++) for (let dx = -9; dx <= 9; dx++) { const X = x + dx, Y = y + dy; if (X < 0 || Y < 0 || X >= GW || Y >= GH) continue; const i = Y * GW + X, D = dx * dx + dy * dy; if (D < bd && c[i] && c[i] <= SILT && !f[i]) { bd = D; best = i; } }
    if (best < 0) return 0; const k = c[best], mark = ++this.mark, x0 = best % GW, y0 = best / GW | 0; let end = 0; this.seen[best] = mark; list[end++] = best;
    if (k === SILT) {
      for (let h = 0; h < end; h++) { const i = list[h], X = i % GW; for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { const j = i + dy * GW + dx; if (j < 0 || j >= N || X + dx < 0 || X + dx >= GW || this.seen[j] === mark || c[j] !== k || f[j] || (X + dx - x0) ** 2 + ((j / GW | 0) - y0) ** 2 > 700) continue; this.seen[j] = mark; list[end++] = j; } }
      for (let h = 0; h < end; h++) { const i = list[h]; f[i] = 255; this.q[i] = Math.hypot(i % GW - x0, (i / GW | 0) - y0) / 3; this.glow[this.glowN++] = i; } this.wake(); this.taken = { color: k, n: 0, silt: end }; return end;
    }
    const got = this.vanish(k, 1, best); this.taken = { color: k, n: got.n, silt: got.silt }; return got.n;
  }

  // ---- the floor opens ----
  drain() { if (this.draining) return; this.draining = 1; this.tiltT = this.gustT = this.tiltNow = 0; this.w.fill(0); this.q.fill(0); this.wet = false; this.f.fill(0); this.glowN = 0; for (const o of [...this.falling]) this.burst(o, Math.floor(o.y)); this.wake(); }
  pour() {
    const { c } = this, half = this.draining++ * 1.6, rows = Math.min(5, 1 + this.draining / 10 | 0);
    for (let y = GH - rows; y < GH; y++) for (let x = 0; x < GW; x++) if (Math.abs(x - GW / 2) < half && c[y * GW + x] && c[y * GW + x] <= SILT) c[y * GW + x] = 0;
    for (const o of this.things) if (o.y >= GH) o.got = true;
    if (this.draining > 130) { let n = 0; for (let i = 0; i < N; i++) if (c[i] && c[i] <= SILT) { n++; if (!(this.rnd() & 7)) c[i] = 0; } if (n || this.things.some(o => !o.got) && this.draining < 260) this.wake(); else { this.draining = 0; this.awake = 0; this.dirty = false; } } else this.wake();
  }

  // Takes away all sand above row `y` (and lets the rest breathe).
  skim(y) { let n = 0; for (let i = 0; i < y * GW; i++) if (this.c[i] && this.c[i] <= SILT && !this.f[i]) { this.f[i] = 255; this.q[i] = 4 + (this.rnd() & 15); this.glow[this.glowN++] = i; n++; } this.lumps = null; this.wake(); return n; }
  // Highest row with sand at rest in it. GH when empty.
  crest() { const { c, s, f } = this; for (let y = 0; y < GH; y++) { let n = 0; for (let i = y * GW, e = i + GW; i < e; i++) if (c[i] && c[i] <= SILT && !s[i] && !f[i] && (y === bottom || c[i + GW])) n++; if (n > 3) return y; } return GH; }

  step() {
    this.t++; if (!this.busy) { if (this.dirty) { this.dirty = false; this.veins(); } if (!this.busy) { this.combo = 0; return; } }
    if (this.falling.length) this.flyPieces();
    if (this.tiltT) { this.tiltT--; this.wake(); const u = 1 - this.tiltT / 90; this.tiltNow = this.tiltT ? this.tiltDir * Math.sin(Math.PI * u) ** .7 : 0; if (this.tiltT) this.shear(this.tiltDir, Math.round(16 * Math.abs(this.tiltNow)), .9 * Math.abs(this.tiltNow)); }
    if (this.gustT) { this.gustT--; this.wake(); this.shear(this.gustDir, Math.round(5 * this.gustPower), .35); }
    let moved = 0; if (this.awake > 0) { if (this.things.length || this.wet) moved = this.bodies() ? 1 : 0; moved += this.flow(); this.awake--; this.skyOk = false; if (moved) { this.awake = 4; this.dirty = true; } }
    if (this.glowN) this.fade();
    for (const o of this.things) if (!o.got && !this.draining && o.y + o.h >= GH - 1) { o.got = true; this.paint(o, EMPTY); this.wake(); this.emit({ t: 'got', type: o.type, x: o.x + o.w / 2, y: o.y + o.h / 2 }); }
    if (this.draining) this.pour(); else if (this.dirty && this.t % VEIN_EVERY === 0) { this.dirty = moved > 0; this.veins(); }
  }

  clone() {
    const o = Object.create(Sim.prototype); Object.assign(o, this); for (const k of ['c', 'v', 'f', 'w', 's', 'd', 'q', 'glow', 'seen', 'sky']) o[k] = this[k].slice();
    o.lab = new Int16Array(N); o.wl = new Int32Array(N); o.lumps = null; o.tops = new Int16Array(GW); o.things = this.things.map(t => ({ ...t })); o.falling = this.falling.map(t => ({ ...t })); o.events = []; o.on = null; return o;
  }
}
