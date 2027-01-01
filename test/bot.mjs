// Plays the levels with a sensible bot: looks one piece ahead, likes long veins, fears the ceiling.
//   node test/bot.mjs            all levels, 4 games each
//   node test/bot.mjs 13-24 8    levels 13 to 24, 8 games each
//   node test/bot.mjs 1-60 4 lazy    always drops in the middle (this should not be good enough later on)
//   node test/bot.mjs endless 3
import { Worker, isMainThread, parentPort, workerData } from 'node:worker_threads';
import os from 'node:os';
import { fileURLToPath } from 'node:url';
import { CELL, GW, GH, LIMIT, SILT, WALL, WORLDS } from '../src/data.js';
import { Game } from '../src/rules.js';
import { LEVELS, endless } from '../src/levels.js';

export const settle = (g, max = 420) => { let t = 0; while (t++ < max && g.state === 'play' && (g.sim.busy || g.done)) g.step(); return t; };
const seen = new Int32Array(GW * GH), list = new Int32Array(GW * GH); let mark = 0;

// Lumps of one colour: how big, how far they reach, does sand on top hide them?
function lumps(sim) {
  const c = sim.c, out = []; mark++;
  for (let s = 0; s < c.length; s += 3) { const k = c[s]; if (!k || k >= WALL || seen[s] === mark) continue; let end = 0, lo = GW, hi = 0, open = 0, L = false, R = false; seen[s] = mark; list[end++] = s;
    for (let h = 0; h < end; h++) { const i = list[h], x = i % GW; if (x < lo) lo = x; if (x > hi) hi = x; if (sim.edge[i] & 1) L = true; if (sim.edge[i] & 2) R = true; if (i < GW || !c[i - GW]) open++;
      for (const j of [i - 1, i + 1, i - GW, i + GW]) if (j >= 0 && j < c.length && c[j] === k && seen[j] !== mark && Math.abs(j % GW - x) < 2) { seen[j] = mark; list[end++] = j; } }
    if (end > 40) out.push({ k, n: end, lo, hi, open, L, R, at: list[end >> 1] }); }
  return out;
}
function worth(g) {
  if (g.state === 'lost') return -1e6; if (g.state === 'won' || g.done) return 1e6 - g.used;
  const sim = g.sim, need = {}; let v = 0, things = false;
  for (const q of g.goals) { const k = q.have / q.need; if (q.kind === 'sand') { v += 2600 * k; if (k < 1) need[q.color || 0] = 1; } else if (q.kind === 'thing') { v += 1500 * q.have; if (k < 1) things = true; } else v += 2600 * k; }
  v += g.score * .25; const reach = {};
  for (const l of lumps(sim)) { if (l.k === SILT) { v -= l.n * .02; continue; } const o = reach[l.k] ||= { l: 0, r: 0, m: 0 }, w = l.open > 3 ? 1 : .55; if (l.L) o.l = Math.max(o.l, l.hi * w); if (l.R) o.r = Math.max(o.r, (GW - l.lo) * w); o.m = Math.max(o.m, (l.hi - l.lo) * w); }
  for (const k in reach) { const o = reach[k], p = Math.min(1, Math.max(o.l + o.r, o.m) / GW); v += p * p * (need[k] || need[0] ? 420 : 240); }
  for (const t of sim.things) if (!t.got) v -= (GH - t.y - t.h) * (things ? 7 : 1);
  let mass = 0; for (let i = 0; i < sim.c.length; i += 5) if (sim.c[i] && sim.c[i] < WALL) mass++; v -= mass * .25;
  const c = sim.crest(), near = Math.max(0, LIMIT + 62 - c); return v - near * near * .5;
}
const spots = p => { const out = []; for (let x = 0; x <= GW - p.w * CELL; x += 6) out.push(x); return out; };
// A quick look before trying it for real: same colour below and beside is good, low is good.
function guess(g, p, gx) {
  const c = g.sim.c, at = g.seat(p, gx, 0); if (!at) return null; let y = at.gy; while (y < GH - p.h * CELL && g.sim.fits(p, at.gx, y + 1)) y++;
  let same = 0, n = 0; for (const [bx, by, k] of p.cells) for (const [dx, dy] of [[-8, 6], [20, 6], [6, 20], [2, 16], [10, 26]]) { const X = at.gx + bx * CELL + dx, Y = y + by * CELL + dy; if (X < 0 || X >= GW || Y < 0 || Y >= GH) continue; n++; if (c[Y * GW + X] === k) same++; }
  return { gx: at.gx, gy: Math.max(at.gy, y - 14), s: same / Math.max(1, n) * 90 + y * .55 + Math.random() * 25 };
}
export function think(g) {
  const now = worth(g), tries = []; let best = null;
  const attempt = (act, toll) => { const t = g.clone(); act(t); settle(t, 220); const v = worth(t) - toll; if (!best || v > best.v) best = { v, act, tool: toll > 0 }; };
  g.tray.forEach((p, i) => p && spots(p).forEach(x => { const q = guess(g, p, x); if (q) tries.push({ i, ...q }); }));
  tries.sort((a, b) => b.s - a.s); const pick = tries.slice(0, 5); g.tray.forEach((p, i) => { const q = tries.find(t => t.i === i); if (q && !pick.includes(q)) pick.push(q); });
  for (const q of pick) attempt(t => t.place(q.i, q.gx, q.gy), 0);
  const gain = best ? best.v - now : -1e9;
  if (g.charge.pinch >= 1 && gain < 1200) for (const l of lumps(g.sim).sort((a, b) => b.n - a.n).slice(0, 6)) attempt(t => t.use('pinch', l.at % GW, l.at / GW | 0), 350);
  if (g.charge.tilt >= 1 && gain < 600) for (const d of [-1, 1]) attempt(t => t.use('tilt', 0, d), 260);
  if (g.charge.swap >= 1 && gain < 60 && !best?.tool) return t => t.use('swap');
  return best?.act;
}
function lazy(g) { const i = g.tray.findIndex(Boolean), p = g.tray[i]; return t => t.place(i, (GW - p.w * CELL) / 2, 0); }

function play(level, seed, how, cap = 130) {
  const g = new Game(level, seed); g.sim.quick = true; const t0 = performance.now(); let ticks = 0, moves = 0;
  while (g.state === 'play' && g.used < cap && moves++ < cap * 2) { ticks += settle(g, 900); if (g.state !== 'play') break; const act = how === 'lazy' ? lazy(g) : think(g); if (!act) break; act(g); ticks++; g.step(); }
  ticks += settle(g, 900); return { won: g.state === 'won', used: g.used, score: g.score, best: g.best, clears: g.clears, state: g.state, ticks, ms: performance.now() - t0, goals: g.goals.map(q => `${q.have}/${q.need}`).join(' ') };
}

if (!isMainThread && workerData === 'bot') parentPort.on('message', ({ i, seed, how }) => parentPort.postMessage({ i, r: play(i < 0 ? endless(-1 - i, seed) : LEVELS[i], seed, how, i < 0 ? 400 : 130) }));
else if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const [range = '1-60', games = '4', how = 'bot'] = process.argv.slice(2), jobs = [], res = {}; let [a, b = a] = range.split('-').map(Number);
  if (range === 'endless') for (let w = 0; w < 5; w++) for (let s = 0; s < +games; s++) jobs.push({ i: -1 - w, seed: 77 + s * 13, how });
  else for (let i = a - 1; i < Math.min(b, LEVELS.length); i++) for (let s = 0; s < +games; s++) jobs.push({ i, seed: s ? s * 101 + i : 1000 + i, how }); // the first seed is the one the game itself uses
  const mid = (l, k = .5) => l.sort((x, y) => x - y)[Math.min(l.length - 1, l.length * k | 0)], total = jobs.length; let done = 0;
  const order = [...new Set(jobs.map(j => j.i))]; let at = 0, bad = 0;
  const report = () => { // one line per level, as soon as its games are in
    for (; at < order.length && res[order[at]]?.length === +games; at++) {
      const i = order[at], r = res[i], L = i < 0 ? { title: 'Overtime', world: -1 - i } : LEVELS[i], w = r.filter(x => x.won), u = (w.length ? w : r).map(x => x.used), range = `${Math.min(...u)}/${mid(u)}/${Math.max(...u)}`, score = `score ${mid(r.map(x => x.score))}  combo ${Math.max(...r.map(x => x.best))}  clears ${mid(r.map(x => x.clears))}`, place = WORLDS[L.world].id.padEnd(8);
      if (i < 0) { console.log(`${place} ${L.title}  pieces ${range}  ${score}`); continue; }
      if (!w.length) bad++; const stars = w.map(x => x.used <= L.par[0] ? 3 : x.used <= L.par[1] ? 2 : 1).join('');
      console.log(`${String(i + 1).padStart(2)} ${place} ${L.title.padEnd(25)} won ${String(Math.round(w.length / r.length * 100)).padStart(3)}%  pieces ${range.padEnd(9)} par ${String(L.par).padEnd(6)} stars ${stars.padEnd(+games)}  ${score}${w.length < r.length ? '  lost at ' + r.filter(x => !x.won).map(x => x.used + ' (' + x.goals + ')').join(', ') : ''}`);
    }
    if (done === total && range !== 'endless') console.log(bad ? `${bad} levels never won` : 'every level was won at least once');
  };
  for (let n = 0; n < Math.min(os.cpus().length, jobs.length || 1); n++) { const w = new Worker(new URL(import.meta.url), { workerData: 'bot' }); const next = () => { const j = jobs.shift(); j ? w.postMessage(j) : w.terminate(); }; w.on('message', ({ i, r }) => { (res[i] ||= []).push(r); done++; report(); next(); }); w.on('error', e => { console.error(e); process.exit(1); }); next(); }
}
