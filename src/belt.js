// The conveyor belt: buckets ride along under the vault, fill, get their lid and leave. The next few wait on a ramp at the left.
// Shows whatever game.belt and game.next say, and finds out by itself what has changed. Everything moves by transform only.
import { WORLDS, GW } from './data.js';
import { ART, load, grains } from './pix.js';

const clamp = (v, a, b) => Math.max(a, Math.min(b, v)), soft = (a, b, v) => { v = clamp((v - a) / (b - a), 0, 1); return v * v * (3 - 2 * v); }, mix = (a, b, t) => a + (b - a) * t;
const GREY = ['#6c6579', '#a7a0b3', '#cfc9d8'], rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)), BOARD = .5, LAND = 3; // a hop from the ramp takes so many seconds and ends at this place on the belt
export const DEEP = .38; // how deep the belt's surface looks, in bucket heights. The buckets stand in the middle of it
const tint = (c, k) => `rgb(${rgb(c).map(v => Math.round(v + (255 - v) * k))})`;
const GEO = { w: 400, h: 456, window: [52, 189, 296, 246], mouth: [62, 173, 276], poly: [[94, 398], [200, 435], [306, 398], [348, 189], [200, 239], [52, 189]], lock: [200, 353, 78] };

export class Belt {
  constructor(root, sand) {
    this.root = root; this.sand = sand; this.game = null; this.heaps = {}; this.painted = {}; this.riding = new Map(); this.waiting = []; this.gone = []; this.off = 0; this.v = 0; this.last = 0;
    root.innerHTML = '<div class="run"><div class="slats"></div></div><div class="floor"></div><div class="rail"></div><div class="ramp"></div><b class="more"></b>'; [this.run, this.floor, this.rail, this.ramp, this.more] = root.children; this.slats = this.run.firstChild; this.wheels = [];
    // A bucket is a stack of grey layers, coloured once for every kind of sand: back, sand, body, and a lid or a chain on top. bucket.json says what is where.
    this.geo = GEO; this.ready = fetch(ART + 'ui/bucket.json').then(r => r.ok ? r.json() : null).catch(() => null).then(async j => {
      const [body, back, tint, lid, chain] = await Promise.all(['bucket', 'bucket-back', 'bucket-tint', 'bucket-lid', 'bucket-chain'].map(n => load(`${ART}ui/${n}.webp`)));
      this.geo = { ...GEO, ...j }; Object.assign(this, { body, back, tint, lid, chain }); this.W = 0; if (this.game) this.set(this.game); dispatchEvent(new Event('belt'));
    });
  }

  // ---- one bucket ----
  make(s) {
    const el = document.createElement('div'); el.className = 'bucket'; el.innerHTML = '<div class="b"><canvas></canvas></div>'; const inner = el.firstChild;
    const have = (s.have || 0) / s.need, b = { el, inner, cv: inner.firstChild, color: 0, need: s.need, have, shown: have, drawn: -1, poured: -1e9, src: s, chained: 0, x: 0, y: 0, s: 1, r: 0, o: 1 }; this.root.append(el); this.look(b, s); return b;
  }
  look(b, s) {
    const hide = !!s.hidden; if (b.color !== s.color || b.hide !== hide) { const was = b.color; b.color = s.color; b.hide = hide; this.draw(b); if (was) this.again(b.inner, 'reveal'); } b.need = s.need;
    const n = s.chained || 0; if (b.chained === n) return; const was = b.chained; b.chained = n; let c = b.inner.querySelector('.chained:not(.off)');
    if (n) { if (!c) { c = document.createElement('div'); c.className = 'chained'; if (this.chain) c.append(this.chain.cloneNode()); c.append(document.createElement('b')); b.inner.append(c); } c.lastChild.textContent = +n > 1 ? +n : ''; if (was) this.again(b.inner, 'bump'); } else if (c) { c.classList.add('off'); setTimeout(() => c.remove(), 600); this.again(b.inner, 'bump'); }
  }
  again(el, cls) { el.classList.remove(cls); void el.offsetWidth; el.classList.add(cls); }
  fill(b, s, now) {
    const have = clamp((s.have || 0) / s.need, 0, 1); if (have > b.have) b.poured = now; b.have = have; b.inner.classList.toggle('pouring', now - b.poured < 200);
    const gap = have - b.shown; if (gap) b.shown = Math.abs(gap) < .003 ? have : b.shown + gap * .25; if (Math.abs(b.shown - b.drawn) > .002) this.draw(b);
  }
  heap(color, c) { // that sand, from the renderer if it's there
    const { W, H } = this, k = Math.min(devicePixelRatio || 1, 3); return this.heaps[color] ??= this.sand?.(color, W / k, H / k) || grains(c, W, H);
  }
  // The bucket's layers in one colour. The tint's alpha is how strongly the colour goes there: all of it on the rim, most of it on the body, none on the handle.
  paint(c) {
    const { W, H } = this, px = im => { const g = Object.assign(document.createElement('canvas'), { width: W, height: H }).getContext('2d', { willReadFrequently: true }); g.imageSmoothingQuality = 'high'; g.drawImage(im, 0, 0, W, H); return [g, g.getImageData(0, 0, W, H)]; }, t = px(this.tint)[1].data, q = rgb(c[1]).map(v => v / 255);
    const layer = (im, all) => { const [g, d] = px(im), p = d.data; for (let i = 0; i < p.length; i += 4) { const a = all ? 1 : Math.min(1, t[i + 3] / 255 * 1.6); for (let k = 0; k < 3; k++) p[i + k] *= 1 - a + a * q[k]; } g.putImageData(d, 0, 0); return g.canvas; }; return { back: layer(this.back), body: layer(this.body), lid: layer(this.lid, true) };
  }
  parts(b) { return this.painted[b.hide ? 0 : b.color] ??= this.paint(b.hide ? GREY : this.pal?.[b.color - 1] || GREY); }
  draw(b) {
    if (!this.W || !this.body) return; const { W, H, geo } = this, k = W / geo.w, c = b.hide ? GREY : this.pal?.[b.color - 1] || GREY, g = b.cv.getContext('2d'), f = b.shown, part = this.parts(b); b.drawn = f;
    if (b.cv.width !== W || b.cv.height !== H) { b.cv.width = W; b.cv.height = H; } g.clearRect(0, 0, W, H); const [wx, wy, ww, wh] = geo.window.map(v => v * k), [mx, my, mw] = geo.mouth.map(v => v * k), sand = f > .002 && this.heap(b.color, c);
    const pile = (x0, x1, y, h, bottom) => { g.beginPath(); g.moveTo(x0, bottom); for (let i = 0; i <= 16; i++) { const s = i / 16; g.lineTo(x0 + (x1 - x0) * s, y - h * (Math.exp(-((s - .5) ** 2) * 9) - .1) + Math.sin(i * 2.3 + b.need) * k * 2.5); } g.lineTo(x1, bottom); g.closePath(); };
    const inside = alpha => { // the sand behind the see-through body: darker than the body, with a light crest
      g.save(); g.beginPath(); for (const [x, y] of geo.poly) g.lineTo(x * k, y * k); g.clip(); g.globalAlpha = alpha; pile(wx, wx + ww, wy + wh * (1 - f) * .84 + 44 * k * (1 - f), 34 * k * (1 - f * .6), H); g.strokeStyle = c[2]; g.lineWidth = 12 * k; g.stroke(); g.clip(); g.drawImage(sand, 0, 0, W, H); g.globalCompositeOperation = 'multiply'; g.fillStyle = tint(c[0], .4); g.fillRect(0, 0, W, H); g.restore();
    };
    g.drawImage(part.back, 0, 0); if (sand) inside(1); const up = sand ? soft(.78, 1, f) : 0; if (up) { g.save(); pile(mx + 6 * k, mx + mw - 6 * k, my + (22 - up * 14) * k, 58 * k * up, my + 40 * k); g.clip(); g.drawImage(sand, 0, 0, W, H); g.restore(); } // nearly full: a heap shows in the opening
    g.drawImage(part.body, 0, 0); if (sand) inside(.55);
    if (b.hide) { g.fillStyle = '#fff'; g.font = `${wh * .74}px Display`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('?', wx + ww / 2, wy + wh * .58); }
  }
  put(b) { b.el.style.transform = `translate3d(${b.x.toFixed(2)}px,${b.y.toFixed(2)}px,0) rotate(${b.r.toFixed(2)}deg) scale(${b.s.toFixed(3)})`; if (b.o !== b.op) b.el.style.opacity = b.op = b.o; }

  // ---- where things are, in page pixels (a bucket's place is the middle of its foot) ----
  // x in grains: along the belt, and over its ends, down behind the front
  ride(x) {
    const g = this.box, far = x > GW / 2 ? x - GW - g.end : -g.end - x, side = x > GW / 2 ? 1 : -1, end = g.x0 + (side > 0 ? GW + g.end : -g.end) * g.k; if (far <= 0) return { x: g.x0 + x * g.k, y: g.y, s: 1, r: 0 };
    const R = g.bh * .24, a = far * g.k / R; return { x: end + side * R * Math.sin(Math.min(a, 1.57)), y: g.y + R * (1 - Math.cos(Math.min(a, 1.57))) + Math.max(0, a - 1) * g.bh * .9, s: 1, r: side * Math.min(a, 1.4) * 26 };
  }
  slot(i) { const { F, D, tilt, small } = this.box; return { x: F[0] + D[0] * i, y: F[1] + D[1] * i, s: small, r: tilt }; }

  // ---- every frame ----
  set(game) {
    this.game = game; for (const b of [...this.riding.values(), ...this.waiting, ...this.gone]) b.el.remove(); this.riding.clear(); this.waiting = []; this.gone = []; this.pal = WORLDS[game.level.world].sand; this.heaps = {}; this.painted = {}; this.left = new Set(); this.places = {}; this.last = 0; this.fresh = true; if (this.box) { this.layout(this.box); this.hud(game); }
  }
  hud(game) {
    if (this.game !== game) return this.set(game); if (!this.box) return; const now = performance.now(), dt = this.last ? Math.min(.05, (now - this.last) / 1000) : 0; this.last = now; const g = this.box, here = new Set();
    let moved = null, hold = 0; for (const s of game.belt) {
      if (this.left.has(s.id)) continue; here.add(s.id); let b = this.riding.get(s.id);
      if (!b) { // off the ramp, if it stood there
        const w = this.waiting.findIndex((w, i) => w.src === s || (!i && w.color === s.color && w.need === s.need)); if (w >= 0) { b = this.waiting.splice(w, 1)[0]; b.from = { x: b.x, y: b.y, s: b.s, r: b.r }; b.since = s.x < LAND ? -1 : 0; b.o = 1; b.el.classList.replace('wait', 'board'); } else b = this.make(s); b.src = s; b.gx = b.at = s.x; this.riding.set(s.id, b);
      }
      const d = s.x - b.at; if (Math.abs(d) > GW / 2) b.gx = s.x; else if (moved === null) moved = d; b.at = s.x; this.look(b, s); this.fill(b, s, now); this.places[s.id] = s.x; if (s.have >= s.need) { here.delete(s.id); this.left.add(s.id); }
    }
    if (dt && moved !== null) this.v += (moved / dt - this.v) * Math.min(1, dt * 6); const step = this.v * dt; this.off += step * g.k; // evened out, so it also runs smoothly where the screen is faster than the game
    for (const [id, b] of this.riding) {
      b.gx += step + (b.at - b.gx - step) * Math.min(1, dt * 14 + (this.fresh ? 1 : 0)); Object.assign(b, this.ride(b.from ? Math.max(b.gx, LAND) : b.gx));
      if (b.from) { // it waits for its place to come round, then hops and lands in step with the belt
        const t = b.since < 0 ? clamp(1 - (LAND - b.gx) / (Math.max(this.v, 10) * BOARD), 0, 1) : Math.min(1, (b.since += dt) / BOARD), e = t * t * (3 - 2 * t); for (const k of ['x', 'y', 's', 'r']) b[k] = mix(b.from[k], b[k], e); b.y -= Math.sin(t * Math.PI) * g.bh * .35; if (t < .25) hold++; if (t >= 1) { b.from = null; b.el.classList.remove('board'); }
      }
      if (!here.has(id)) { this.riding.delete(id); this.leave(b, b.src.have >= b.src.need); } this.put(b);
    }
    for (const b of this.gone) { if ((b.age += dt) < .26) { b.x += step * g.k; this.put(b); } else if (!b.full) { b.y += dt * g.bh * 5; this.put(b); } } this.gone = this.gone.filter(b => b.age < 1.1 || void b.el.remove());
    // the ones waiting
    const next = game.next || [], n = Math.min(g.show, next.length), was = this.waiting; this.waiting = next.slice(0, n).map((s, i) => { const k = was.findIndex(b => b.src === s); if (k >= 0) return was.splice(k, 1)[0]; const b = this.make(s); b.el.classList.add('wait'); Object.assign(b, this.slot(this.fresh ? i : i + .8)); b.o = this.fresh ? 1 : 0; return b; });
    for (const b of was) { b.el.classList.remove('wait'); this.leave(b, b.src.have >= b.src.need); this.put(b); } const e = 1 - Math.exp(-dt * 8);
    this.waiting.forEach((b, i) => { this.look(b, b.src); this.fill(b, b.src, now); const p = this.slot(i + hold); for (const k of ['x', 'y', 's', 'r']) b[k] = mix(b[k], p[k], e); b.o = Math.min(1, b.o + dt * 4); this.put(b); });
    const more = next.length - n; if (more !== this.moreAt) { this.moreAt = more; this.more.textContent = more > 0 ? '+' + more : ''; }
    this.slats.style.transform = `translate3d(${((this.off % this.tile + this.tile) % this.tile - this.tile).toFixed(2)}px,0,0)`; const a = (this.off / (this.wheel / 2) * 57.3 % 360).toFixed(1); for (const w of this.wheels) w.style.transform = `rotate(${a}deg)`; this.fresh = false;
  }
  // Full: lid on, a hop, and off it rolls over the front. Or just away, if it was sent back.
  leave(b, full) {
    b.age = 0; b.full = full; this.gone.push(b); b.el.classList.remove('board'); if (!full) return; b.shown = 1; this.draw(b); const l = this.W && this.body && b.cv.cloneNode(); if (l) { l.getContext('2d').drawImage(this.parts(b).lid, 0, 0); l.className = 'lid'; b.inner.append(l); void l.offsetWidth; } b.inner.classList.remove('pouring'); b.el.classList.add('leaving'); b.inner.classList.add('full');
  }

  // box: { x0, k: page x of grain 0 and pixels per grain, end: so many grains the belt goes on past the vault, y: the belt's surface, bh: a bucket's height, rail: height of its front,
  //        F, D, tilt, small, show: the ramp (front place, step to the one behind it, slope, size, how many) }
  layout(box) {
    this.box = box; const { w: gw, h: gh } = this.geo, h = box.bh, w = h * gw / gh, W = Math.round(w * Math.min(devicePixelRatio || 1, 3)), a = box.x0 - box.end * box.k, z = box.x0 + (GW + box.end) * box.k, px = (el, o) => { for (const k in o) el.style[k] = o[k] + 'px'; }, deep = h * DEEP; this.w = w;
    this.root.style.setProperty('--bw', w + 'px'); this.root.style.setProperty('--bh', h + 'px'); px(this.run, { left: a - deep * .5, width: z - a + deep, top: box.y - deep * .6, height: deep }); const tile = (el, h, w) => (el.style.backgroundSize = `${w = Math.round(h * w)}px 100%`, w); this.tile = tile(this.slats, deep, 512 / 90); tile(this.rail, box.rail, 512 / 110); px(this.slats, { width: z - a + deep + this.tile }); px(this.rail, { left: a - deep * .5, width: z - a + deep, top: box.y + deep * .4, height: box.rail }); px(this.floor, { top: box.y + deep * .4 + box.rail * .55 });
    const d = this.wheel = Math.round(box.rail * .6), n = Math.max(3, Math.round((z - a) / (d * 2.6))), lock = this.geo.lock; if (this.wheels.length !== n) { this.rail.innerHTML = '<i></i>'.repeat(n); this.wheels = [...this.rail.children]; } this.wheels.forEach((w, i) => px(w, { width: d, height: d, left: deep * .5 + (z - a - d) * i / (n - 1), top: box.rail * .53 - d / 2 })); this.root.style.setProperty('--lx', lock[0] / gw); this.root.style.setProperty('--ly', lock[1] / gh);
    const { F, D, show, small } = box, q = w * small; px(this.ramp, { left: Math.min(F[0], F[0] + D[0] * (show - 1)) - q * .62, width: Math.abs(D[0]) * (show - 1) + q * 1.24, top: F[1] + D[1] * (show - 1) / 2 }); this.ramp.hidden = !show; this.ramp.style.transform = `rotate(${box.tilt}deg)`; px(this.more, { left: F[0] + D[0] * (show - 1) + Math.sign(D[0]) * q * .64, top: F[1] + D[1] * (show - 1) - q * .5 }); this.more.classList.toggle('behind', D[0] < 0);
    if (W !== this.W) { this.W = W; this.H = Math.round(W * gh / gw); this.heaps = {}; this.painted = {}; for (const b of [...this.riding.values(), ...this.waiting]) this.draw(b); } this.waiting.forEach((b, i) => { Object.assign(b, this.slot(i)); this.put(b); });
  }
  // A bucket's opening in page pixels: x is its middle. Also for one that's still waiting (swept-up sand finds it there) or has just left.
  mouth(id) {
    const g = this.box, { h: gh, mouth: [, my, mw] } = this.geo, w = this.waiting.find(b => b.src.id === id), x = this.places?.[id]; if (!g || (!w && x === undefined)) return null; const p = w || this.ride(x), k = g.bh / gh * p.s; return { x: p.x, y: p.y + (my * k - g.bh * p.s), w: mw * k };
  }
}
