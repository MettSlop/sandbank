// The buckets: one standing ready per dock, the next two behind it. They fill, get their lid, hop off, and the next one moves up.
// Draws whatever game.docks says; finds out by itself what has changed since the last frame.
import { WORLDS } from './data.js';
import { ART, load, grains } from './pix.js';

const clamp = (v, a, b) => Math.max(a, Math.min(b, v)), soft = (a, b, v) => { v = clamp((v - a) / (b - a), 0, 1); return v * v * (3 - 2 * v); };
const GREY = ['#5f586f', '#9a93a8', '#c9c3d3'];

// Where a bucket is cream enamel, and not brass or glass: that's what gets painted, so the colour can be seen from afar.
function enamel(im) {
  const c = document.createElement('canvas'), w = c.width = im.naturalWidth, h = c.height = im.naturalHeight, g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(im, 0, 0, w, h); const d = g.getImageData(0, 0, w, h), p = d.data;
  for (let i = 0; i < p.length; i += 4) { const hi = Math.max(p[i], p[i + 1], p[i + 2]), lo = Math.min(p[i], p[i + 1], p[i + 2]); p[i + 3] *= soft(.52, .34, 1 - lo / (hi || 1)) * soft(70, 120, hi) * (p[i + 3] > 200); p[i] = p[i + 1] = p[i + 2] = 255; }
  g.putImageData(d, 0, 0); return c;
}

export class Docks {
  constructor(root, sand) {
    this.root = root; this.sand = sand; this.rows = []; this.w = this.h = 0; this.bodies = {}; this.game = null; this.heaps = {};
    this.geo = { w: 400, h: 440, window: [112, 176, 176, 176], mouth: [44, 84, 312] };
    this.ready = Promise.all([fetch(ART + 'ui/bucket.json').then(r => r.ok ? r.json() : null).catch(() => null), ...['bucket', 'bucket-back', 'bucket-lid'].map(n => load(`${ART}ui/${n}.webp`))]).then(([j, body, back, lid]) => {
      if (j) this.geo = j; Object.assign(this, { body, back, lid, paint: [body, back].map(im => im && enamel(im)) }); this.bodies = {}; if (this.game) this.set(this.game); dispatchEvent(new Event('docks'));
    });
  }
  // ---- one bucket ----
  make(dock, spec, p) {
    const el = document.createElement('div'); el.className = 'bucket'; el.innerHTML = '<canvas></canvas>'; if (this.lid) { const l = this.lid.cloneNode(); l.className = 'lid'; el.append(l); }
    const b = { el, cv: el.firstChild, color: spec.color, need: spec.need, have: spec.have, shown: spec.have, poured: -1e9, wait: 0, chained: 0, mark: '' }; dock.el.append(el); this.place(b, p); this.look(b, spec, p); return b;
  }
  place(b, p) { b.p = p; b.el.dataset.p = Math.min(p, 3); }
  look(b, spec, p) { // colour hidden, chained?
    const hide = p > 0 && !!spec.hidden, mark = hide + '|' + spec.color; if (b.mark !== mark) { const was = b.mark; b.mark = mark; b.color = spec.color; b.hide = hide; b.drawn = -1; if (was && !hide) this.again(b.el, 'reveal'); this.draw(b); }
    const ch = spec.chained || 0; if (b.chained !== ch) { const was = b.chained; b.chained = ch; if (ch) { let c = b.el.querySelector('.chained'); if (!c) { b.el.insertAdjacentHTML('beforeend', `<div class="chained"><img src="${ART}ui/bucket-chain.webp" alt=""><b></b></div>`); c = b.el.lastElementChild; } c.lastChild.textContent = typeof ch === 'number' && ch > 1 ? ch : ''; b.el.classList.add('locked'); } else if (was) { b.el.classList.remove('locked'); const c = b.el.querySelector('.chained'); c.classList.add('off'); setTimeout(() => c.remove(), 600); this.again(b.el, 'bump'); } }
  }
  again(el, cls) { el.classList.remove(cls); void el.offsetWidth; el.classList.add(cls); }
  tinted(which, c) { // the bucket (0) or its back (1) in its sand's colour
    const key = which + c[1]; if (this.bodies[key]) return this.bodies[key]; const { W, H } = this, [a, t] = [0, 0].map(() => Object.assign(document.createElement('canvas'), { width: W, height: H })), g = a.getContext('2d'), q = t.getContext('2d'); g.imageSmoothingQuality = q.imageSmoothingQuality = 'high';
    q.drawImage(this.paint[which], 0, 0, W, H); q.globalCompositeOperation = 'source-in'; q.fillStyle = c[1]; q.fillRect(0, 0, W, H); g.drawImage([this.body, this.back][which], 0, 0, W, H); g.globalCompositeOperation = 'multiply'; g.drawImage(t, 0, 0); return this.bodies[key] = a;
  }
  heap(color, c) { // that sand, from the renderer if it's there
    const { W, H } = this, k = Math.min(devicePixelRatio || 1, 3); return this.heaps[color] ??= this.sand?.(color, W / k, H / k) || grains(c, W, H);
  }
  draw(b) {
    if (!this.W || !this.body || !this.back) return; const { W, H, geo } = this, k = W / geo.w, c = b.hide ? GREY : this.pal?.[b.color - 1] || GREY, g = b.cv.getContext('2d'), f = b.shown; if (b.cv.width !== W) { b.cv.width = W; b.cv.height = H; } else g.clearRect(0, 0, W, H); b.drawn = f;
    g.drawImage(this.tinted(1, c), 0, 0);
    if (f > .002) { // sand behind the window, and a heap in the mouth once it is nearly full
      const [wx, wy, ww, wh] = geo.window.map(v => v * k), [mx, my, mw] = geo.mouth.map(v => v * k), up = soft(.72, 1, f), base = wy + wh, level = base - wh * Math.min(1, f * 1.1), im = this.heap(b.color, c);
      const pile = (x0, x1, y, h, bottom) => { g.beginPath(); g.moveTo(x0, bottom - 16 * k); for (let i = 0; i <= 16; i++) { const t = i / 16; g.lineTo(x0 + (x1 - x0) * t, y - h * (Math.exp(-((t - .5) ** 2) * 9) - .1) + Math.sin(i * 2.3 + b.need) * k * 2); } g.lineTo(x1, bottom - 16 * k); g.quadraticCurveTo((x0 + x1) / 2, bottom + 12 * k, x0, bottom - 16 * k); g.closePath(); };
      const lit = y => { const s = g.createLinearGradient(0, y, 0, y + 26 * k); s.addColorStop(0, '#fff6'); s.addColorStop(1, '#fff0'); g.fillStyle = s; g.fill(); };
      g.save(); pile(wx - 3 * k, wx + ww + 3 * k, level, wh * .16 * (1 - f * .6), base + 4 * k); g.clip(); g.drawImage(im, 0, 0, W, H); g.restore(); pile(wx, wx + ww, level, wh * .16 * (1 - f * .6), base); lit(level - wh * .14);
      if (up > 0) { const y = my + (1 - up) * 46 * k; g.save(); pile(mx + 6 * k, mx + mw - 6 * k, y + 8 * k, 40 * k * up, my + 70 * k); g.clip(); g.drawImage(im, 0, 0, W, H); g.restore(); pile(mx + 6 * k, mx + mw - 6 * k, y + 8 * k, 40 * k * up, my + 70 * k); lit(y - 30 * k * up); }
    }
    g.drawImage(this.tinted(0, c), 0, 0);
    if (b.hide) { const [wx, wy, ww, wh] = geo.window.map(v => v * k); g.fillStyle = '#fff3dc'; g.font = `${wh * .86}px Display`; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('?', wx + ww / 2, wy + wh * .54); }
  }

  // ---- all of them ----
  set(game) {
    this.game = game; this.root.replaceChildren(); this.pal = WORLDS[game.level.world].sand; this.bodies = {}; this.heaps = {};
    this.rows = game.docks.map(d => { const el = document.createElement('div'); el.className = 'dock'; this.root.append(el); return { el, line: this.line(d), buckets: [] }; });
    if (this.box) this.layout(this.box); for (const r of this.rows) this.top(r); this.hud(game);
  }
  // A dock's buckets, front first. A full one is as good as gone.
  line(d) { return [d, ...(d.queue || [])].filter(s => s.color && !(s.have >= s.need)).map(({ color, need, have = 0, chained, hidden }) => ({ color, need, have: have / need, chained, hidden })); }
  hud(game) {
    if (this.game !== game) return this.set(game); const now = performance.now(), same = (a, b) => a && b && a.color === b.color && a.need === b.need;
    game.docks.forEach((d, i) => {
      const r = this.rows[i], old = r.line, line = r.line = this.line(d), follow = (a, b) => a.every((s, k) => same(s, b[k]));
      if (!follow(old, line)) {
        const k = old.findIndex((s, j) => !same(s, line[j])), rest = old.filter((_, j) => j !== k);
        if (k === 0 && line.length > 1 && line.length === old.length && follow(rest, line) && same(old[0], line.at(-1))) this.turn(r); else this.leave(r, follow(rest, line) ? k : 0, now);
      }
      this.top(r);
      r.buckets.forEach((b, p) => {
        const s = line[p]; if (!s || now < b.wait) return; this.look(b, s, p); if (s.have > b.have) b.poured = now; b.have = s.have; b.el.classList.toggle('pouring', now - b.poured < 220);
        const gap = b.have - b.shown; if (gap) { b.shown = Math.abs(gap) < .003 ? b.have : b.shown + gap * .25; if (Math.abs(b.shown - b.drawn) > .002) this.draw(b); }
      });
    });
  }
  // Full: lid on, a hop, over the edge of the counter. The ones behind it move up.
  leave(r, k, now) {
    const [b] = r.buckets.splice(k, 1); if (!b) return; b.shown = 1; this.draw(b); b.el.classList.remove('pouring'); b.el.classList.add('full', 'go'); setTimeout(() => b.el.remove(), 900);
    r.buckets.forEach((q, p) => { if (p < k) return; q.el.style.transitionDelay = 360 + p * 60 + 'ms'; setTimeout(() => q.el.style.transitionDelay = '', 500); this.place(q, p); q.wait = now + (p ? 0 : 520); });
  }
  top(r) { while (r.buckets.length < Math.min(3, r.line.length)) { const p = r.buckets.length, b = this.make(r, r.line[p], p); if (r.up) { this.place(b, 3); void b.el.offsetWidth; this.place(b, p); } r.buckets.push(b); } r.up = true; }
  turn(r) { // swapped: the front one goes to the back
    const b = r.buckets.shift(), end = r.line.length - 1; b.el.classList.add('around'); setTimeout(() => b.el.classList.remove('around'), 520); this.place(b, end); if (end < 3) r.buckets.push(b); else setTimeout(() => b.el.remove(), 520); r.buckets.forEach((q, p) => this.place(q, p));
  }

  // box: where the docks stand, in page pixels
  layout(box) {
    this.box = box; const n = this.rows.length || 3, { w: gw, h: gh } = this.geo, cell = box.width / n, h = Math.min(box.height / 1.27, cell * .84 * gh / gw), w = h * gw / gh, W = Math.round(w * Math.min(devicePixelRatio || 1, 3)); this.w = w; this.h = h;
    for (const k of ['left', 'top', 'width', 'height']) this.root.style[k] = box[k] + 'px'; this.root.style.setProperty('--bw', w + 'px'); this.root.style.setProperty('--bh', h + 'px'); this.root.style.setProperty('--win', this.geo.window[1] / gh);
    if (W !== this.W) { this.W = W; this.H = Math.round(W * gh / gw); this.bodies = {}; this.heaps = {}; } for (const r of this.rows) for (const b of r.buckets) this.draw(b);
  }
  // A bucket's opening in page pixels: x is its middle
  mouth(i) { const { box, w, h, geo } = this, n = this.rows.length || 3; if (!box) return { x: 0, y: 0, w: 0 }; const [mx, my, mw] = geo.mouth, k = w / geo.w; return { x: box.left + box.width * (i + .5) / n - w / 2 + (mx + mw / 2) * k, y: box.top + box.height - h + my * k, w: mw * k }; }
}
