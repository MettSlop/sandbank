// The game: tray, goals, tools, winning and losing. Knows nothing about the screen.
import { CELL, COLS, GW, GH, LIMIT, SILT, WORLDS, TOOLS } from './data.js';
import { Sim } from './sim.js';

const SHAPES = {
  dot: '#', two: '##', tall2: '#/#', three: '###', tall3: '#/#/#', corner: '#./##', corner2: '.#/##', corner3: '##/#.', corner4: '##/.#',
  I: '####', tallI: '#/#/#/#', O: '##/##', T: '.#./###', T2: '###/.#.', T3: '#./##/#.', T4: '.#/##/.#', L: '#./#./##', J: '.#/.#/##', L2: '###/#..', J2: '###/..#', L3: '#../###', J3: '..#/###',
  S: '.##/##.', Z: '##./.##', S2: '#./##/.#', Z2: '.#/##/#.',
  five: '#####', plank: '###/###', U: '#.#/###', plus: '.#./###/.#.', stairs: '#../##./.##', slab: '####/####',
};
const SETS = {
  easy: ['I', 'I', 'three', 'three', 'O', 'O', 'L3', 'J3', 'T', 'plank'],
  normal: ['I', 'I', 'O', 'O', 'T', 'T2', 'T3', 'L', 'J', 'L2', 'J2', 'L3', 'J3', 'S', 'Z', 'S2', 'Z2', 'tallI', 'three'],
  big: ['I', 'five', 'five', 'plank', 'plank', 'U', 'plus', 'stairs', 'O', 'T', 'L', 'J', 'S', 'Z', 'tallI'],
  small: ['two', 'two', 'three', 'three', 'tall2', 'tall3', 'corner', 'corner2', 'corner3', 'corner4', 'O'],
  tall: ['tallI', 'tallI', 'tall3', 'T3', 'T4', 'L', 'J', 'S2', 'Z2', 'O'],
};

// shape: a name or '##/##'. paint: one colour, or two: the second takes the right half (the top half of a tall piece).
export function makePiece(shape, a, b = a, { wet = false, mud = -1 } = {}) {
  const rows = (SHAPES[shape] || shape).split('/'), cells = [];
  rows.forEach((r, y) => [...r].forEach((k, x) => { if (k !== '.') cells.push([x, y, a]); }));
  const w = Math.max(...rows.map(r => r.length)), h = rows.length;
  if (b !== a) { const line = [...cells].sort((p, q) => w >= h ? q[0] - p[0] || p[1] - q[1] : p[1] - q[1] || q[0] - p[0]); for (let i = 0; i < line.length >> 1; i++) line[i][2] = b; }
  if (mud >= 0) cells[mud % cells.length][2] = SILT;
  const p = { w, h, cells }; if (wet) p.wet = true; return p;
}

// Brass in the vault, in grains: ['peg',x,y,r] ['bar',x,y,w,h] ['rod',x1,y1,x2,y2,thickness] ['poly',x,y,x,y,...]
function brass(list) {
  return (px, py) => list.some(([kind, ...a]) => {
    const x = px + .5, y = py + .5;
    if (kind === 'peg') return Math.hypot(x - a[0], y - a[1]) <= a[2];
    if (kind === 'bar') return x > a[0] && x < a[0] + a[2] && y > a[1] && y < a[1] + a[3];
    if (kind === 'rod') { const [x1, y1, x2, y2, t] = a, dx = x2 - x1, dy = y2 - y1, k = Math.max(0, Math.min(1, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy || 1))); return Math.hypot(x - x1 - k * dx, y - y1 - k * dy) <= t / 2; }
    let inside = false; for (let i = 0, j = a.length - 2; i < a.length; j = i, i += 2) if ((a[i + 1] > y) !== (a[j + 1] > y) && x < (a[j] - a[i]) * (y - a[i + 1]) / (a[j + 1] - a[i + 1]) + a[i]) inside = !inside; return inside;
  });
}

const TRICKLE = { pinch: .03, tilt: .05, swap: .07 }; // every piece charges the tools a little, so nobody gets stuck

export class Game {
  constructor(level, seed = 1) {
    this.level = level; this.seed = seed; this.r = (seed * 7919 + 17) >>> 0;
    const world = WORLDS[level.world], sim = this.sim = new Sim({ gravity: world.gravity, seed: seed + 1 });
    this.goals = level.goals.map(g => ({ ...g, have: 0 })); this.rules = { set: 'normal', two: 0, wet: 0, mud: 0, again: .25, ...level.pieces }; this.colors = [...level.colors];
    this.score = 0; this.used = 0; this.charge = { pinch: .35, tilt: .6, swap: 1, ...level.charge }; this.danger = 0; this.state = 'play'; this.stars = 0; this.rescued = false; this.best = 0; this.clears = 0; this.over = 0; this.done = 0; this.rest = 0;
    this.bagC = []; this.bagS = []; this.first = [...(level.first || [])];
    this.wind = level.gust ? { every: level.gust.every, in: level.gust.every, dir: level.gust.dir || 1, power: level.gust.power || 1 } : null; // `in`: this many pieces until the next gust

    if (level.mask) sim.walls(brass(level.mask));
    const rows = level.start || [];
    rows.forEach((row, j) => [...row].forEach((k, x) => { // '1'-'6' colour, 'a'-'f' the same but wet, '7' silt
      if (k === '.' || k === ' ') return; const wet = k >= 'a' ? 1 : 0, color = wet ? k.charCodeAt(0) - 96 : +k, y0 = GH - (rows.length - j) * CELL;
      for (let y = y0; y < y0 + CELL; y++) for (let X = x * CELL; X < (x + 1) * CELL; X++) if (!sim.c[y * GW + X]) sim.set(X, y, color, wet);
    }));
    for (const [type, x, y] of level.things || []) sim.addThing(type, x, y);
    if (rows.length || level.things) for (let t = 0; t < 400 && (sim.step(), sim.busy); t++); // opening time: everything has settled
    sim.events.length = 0; sim.combo = 0; sim.on = e => this.hear(e);
    this.tray = [null, null, null]; this.deal(); this.crest = sim.crest();
  }

  rnd() { let t = this.r = (this.r + 0x6D2B79F5) >>> 0; t = Math.imul(t ^ t >>> 15, t | 1); t ^= t + Math.imul(t ^ t >>> 7, t | 61); return ((t ^ t >>> 14) >>> 0) / 4294967296; }
  shuffle(a) { for (let i = a.length - 1; i > 0; i--) { const j = this.rnd() * (i + 1) | 0; [a[i], a[j]] = [a[j], a[i]]; } return a; }

  // ---- pieces ----
  // Colours come out of a bag, so none stays away for long. Colours you still need are in it twice.
  // `again`: how often the same colour comes twice in a row. A vault that's nearly full gets what it needs more often.
  color(not) {
    const top = this.danger > .5 && this.rnd() < .45 ? this.facing() : 0; if (top && top !== not) return this.last = top;
    if (!not && this.last && this.rnd() < this.rules.again) { const k = this.last; this.last = 0; return k; }
    if (!this.bagC.length) this.bagC = this.shuffle([...this.colors, ...this.goals.filter(g => g.kind === 'sand' && g.color < SILT && g.have < g.need && this.colors.includes(g.color)).map(g => g.color)]);
    const i = this.bagC.findLastIndex(c => c !== not); return this.last = i < 0 ? this.colors.find(c => c !== not) ?? not : this.bagC.splice(i, 1)[0];
  }
  facing() { const sky = this.sim.skyline(), n = {}; let best = 0; for (let x = 0; x < GW; x++) if (sky[x] < GH) { const k = this.sim.c[sky[x] * GW + x]; if (k < SILT && this.colors.includes(k) && (n[k] = (n[k] || 0) + 1) > (n[best] || 0)) best = k; } return best; }
  make() {
    if (this.first.length) { const [shape, a, b, o] = this.first.shift(); return makePiece(shape, a, b || a, o); }
    const P = this.rules, ease = this.danger > .6 ? .4 : 1; // nearly full: kinder pieces
    if (!this.bagS.length) this.bagS = this.shuffle([...SETS[P.set]]);
    const shape = this.bagS.pop(), a = this.color(), b = this.rnd() < P.two * ease ? this.color(a) : a, wet = this.rnd() < P.wet * ease, mud = this.rnd() < P.mud * ease ? this.rnd() * 9 | 0 : -1;
    return makePiece(shape, a, b, { wet, mud });
  }
  deal() { for (let i = 0; i < 3; i++) this.tray[i] = this.make(); }

  // The nearest free spot for a piece at gx,gy: inside the walls, and up out of the sand.
  seat(p, gx, gy) {
    gx = Math.max(0, Math.min(GW - p.w * CELL, Math.round(gx))); gy = Math.min(GH - p.h * CELL, Math.round(gy));
    while (gy > -p.h * CELL && !this.sim.fits(p, gx, gy)) gy--; return this.sim.fits(p, gx, gy) ? { gx, gy } : null;
  }
  place(i, gx, gy) {
    const p = this.tray[i]; if (!p || this.state !== 'play' || this.done) return false; const at = this.seat(p, gx, gy); if (!at || !this.sim.drop(p, at.gx, at.gy)) return false;
    this.tray[i] = null; this.used++; for (const k in TRICKLE) this.charge[k] = Math.min(1, this.charge[k] + TRICKLE[k]);
    if (this.wind && --this.wind.in <= 0) { const w = this.wind; this.sim.gust(w.dir, w.power); w.in = w.every; if (!this.level.gust.dir) w.dir = -w.dir; }
    if (this.level.endless) this.grow();
    if (!this.tray.some(Boolean)) this.deal(); return true;
  }

  // ---- tools ----
  use(tool, x, y) {
    if (this.state !== 'play' || this.done || !(this.charge[tool] >= 1)) return false; const sim = this.sim;
    if (tool === 'pinch') { const n = sim.pinch(x, y); if (!n) return false; this.bank(sim.taken.color, sim.taken.n, sim.taken.silt); this.score += Math.round(n / 20); }
    else if (tool === 'tilt') { if (!sim.tilt(y < 0 ? -1 : 1)) return false; }
    else if (tool === 'swap') this.tray = this.tray.map(p => p && this.make());
    else return false;
    this.charge[tool] = 0; return true;
  }
  second() { if (this.rescued || this.state !== 'lost') return false; this.rescued = true; this.state = 'play'; this.over = 0; this.sim.skim(GH / 3 | 0); return true; }

  // ---- bookkeeping ----
  bank(color, n, silt = 0) { for (const g of this.goals) if (g.kind === 'sand') g.have = Math.min(g.need, g.have + (g.color === SILT ? silt : !g.color || g.color === color ? n : 0)); }
  hear(e) {
    if (this.state !== 'play') return;
    if (e.t === 'clear') {
      this.bank(e.color, e.n, e.silt); this.score += Math.round((e.n + e.silt) / 10) * e.combo; this.best = Math.max(this.best, e.combo); this.clears++;
      for (const k in TOOLS) this.charge[k] = Math.min(1, this.charge[k] + e.n / TOOLS[k].cost);
    } else if (e.t === 'got') {
      const g = this.goals.find(g => g.kind === 'thing' && g.type === e.type && g.have < g.need); if (g) g.have++; this.score += 250;
      if (this.level.endless) { const k = Object.keys(TOOLS).sort((a, b) => this.charge[a] - this.charge[b])[0]; this.charge[k] = 1; }
    } else return;
    for (const g of this.goals) if (g.kind === 'score') g.have = Math.min(g.need, this.score);
  }
  step() {
    const sim = this.sim; sim.step(); if (this.state !== 'play') return;
    if (!this.done && this.goals.length && this.goals.every(g => g.have >= g.need)) this.done = 1;
    if (this.done) { // let the last vein shine before the floor opens
      if (++this.done > 75 || !sim.busy) { const [a, b] = this.level.par || [0, 0]; this.stars = this.used <= a ? 3 : this.used <= b ? 2 : 1; this.state = 'won'; this.danger = 0; sim.drain(); } return;
    }
    if (sim.t % 4 === 0) this.crest = sim.crest();
    const k = Math.max(0, Math.min(1, 1 - (this.crest - LIMIT) / (4.5 * CELL))); this.danger += (k - this.danger) * .08;
    // Too full: only once the sand has come to rest and nothing is about to clear.
    this.over = this.crest < LIMIT && !sim.glowN && !sim.tiltT ? this.over + 1 : 0; this.rest = sim.busy ? 0 : this.rest + 1;
    if (this.over > 20 && this.rest > 6 || this.over > 150) { this.state = 'lost'; this.danger = 1; }
  }

  // Endless: the vault gets busier, and now and then a treasure drops in. Bringing it down fills a tool.
  grow() {
    for (const s of this.level.steps) if (s.at === this.used) { if (s.colors) this.colors = [...s.colors]; Object.assign(this.rules, s.pieces); if (s.gust) this.wind = { in: s.gust.every, dir: 1, power: 1, ...s.gust }; }
    const gifts = this.level.gifts; if (this.used % 14 === 7 && this.sim.things.filter(o => !o.got).length < 2 && this.crest > 60) {
      const type = gifts[this.rnd() * gifts.length | 0]; for (let n = 0; n < 12; n++) { const x = this.rnd() * (GW - 30) | 0; let free = true; for (let y = 0; y < 28 && free; y++) for (let i = 0; i < 28; i++) if (this.sim.c[y * GW + x + i]) { free = false; break; } if (free && !this.sim.falling.some(o => o.y < 40 && o.x < x + 28 && o.x + o.piece.w * CELL > x)) { this.sim.addThing(type, x, 1); break; } }
    }
  }
  clone() { const g = Object.create(Game.prototype); Object.assign(g, this); g.sim = this.sim.clone(); g.sim.on = e => g.hear(e); g.goals = this.goals.map(o => ({ ...o })); g.charge = { ...this.charge }; g.tray = [...this.tray]; g.bagC = [...this.bagC]; g.bagS = [...this.bagS]; g.first = [...this.first]; g.rules = { ...this.rules }; g.wind = this.wind && { ...this.wind }; return g; }
}
