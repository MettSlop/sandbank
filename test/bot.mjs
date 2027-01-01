// Plays the levels. Three players:
//   calm  rubs what the buckets ask for, digs on when nothing does, uses a tool when the counter gets full
//   loose the same, but sloppy: rubs too much, digs anywhere, never thinks of the tools
//   wild  rubs whatever is under the finger and never looks at a bucket
//   node test/bot.mjs                  all levels, calm
//   node test/bot.mjs 13-24 loose 4    levels 13 to 24, 4 games each
//   node test/bot.mjs endless calm 2
import { Worker, isMainThread, parentPort, workerData } from 'node:worker_threads';
import fs from 'node:fs'; import os from 'node:os'; import { fileURLToPath } from 'node:url';
import { GW, PH, WORLDS } from '../src/data.js';
import { Game } from '../src/rules.js';
import { LEVELS, endless } from '../src/levels.js';

const Z = GW / 120, FULL = GW * PH;
export const pics = w => { try { return JSON.parse(fs.readFileSync(new URL(`../assets/pics/${WORLDS[w].id}.json`, import.meta.url))); } catch { return {}; } };

export class Bot {
  constructor(g, how = 'calm', seed = 1) { this.g = g; this.how = how; this.x = GW / 2; this.y = PH / 2; this.k = 0; this.wait = 20; this.budget = 0; this.r = seed * 99991; }
  rnd() { this.r = (Math.imul(this.r, 1664525) + 1013904223) | 0; return (this.r >>> 8) / 16777216; }
  near(k) { const { pc, pt, t } = this.g.sim, S = 3 * Z; let best = 1e9, at = -1; const o = this.rnd() * S | 0; for (let y = o; y < PH; y += S) for (let x = o; x < GW; x += S) { const i = y * GW + x; if (pc[i] !== k || t - pt[i] < 16) continue; const d = (x - this.x) ** 2 + (y - this.y) ** 2; if (d < best) { best = d; at = i; } } return at; }
  choose() {
    const g = this.g, { sim, docks } = g, see = new Int32Array(8); for (let i = 0; i < sim.pc.length; i += 7) see[sim.pc[i]] += 7; const loose = this.how === 'loose', big = k => see[k] / FULL * 40;
    const pick = (k, n) => { this.budget = n; if (k !== this.k) { this.k = k; this.wait = loose ? 14 : 18; } };
    if (this.how === 'wild') { const k = sim.pc[(this.rnd() * PH | 0) * GW + (this.rnd() * GW | 0)]; if (k) pick(k, FULL * (.02 + this.rnd() * .04)); else for (let k = 1; k < 7; k++) if (see[k]) pick(k, FULL * .03); return; }
    let best = 0, top = -1; for (let k = 1; k < 7; k++) { let room = -(sim.loose[k] - sim.glowing[k]); for (const d of docks) if (d.color === k && !d.chained && !d.away) room += d.need - d.have; if (room > 20 && see[k]) { const s = (k === this.k ? 1e6 : 0) + Math.min(room, see[k]); if (s > top) { top = s; best = k; this.room = room; } } }
    if (best) return pick(best, this.room * (loose ? 1.35 : 1) + 10);
    if (docks.some(d => d.away) || sim.loose.some((n, k) => n > 200 && sim.aim[k])) { this.wait = 6; this.budget = 0; return; } // something is on its way
    if (!loose && g.fill > .7) for (const t of ['tilt', 'pinch', 'swap']) if (g.charge[t] >= 1) { if (t === 'pinch') { const { c } = sim; for (let i = (PH + 10 * Z) * GW; i < c.length; i += 7) if (c[i] && c[i] < 7 && !sim.aim[c[i]]) { g.use('pinch', i % GW, i / GW | 0); break; } } else g.use(t); this.wait = 40; this.budget = 0; return; }
    let soon = 1e9; for (let k = 1; k < 7; k++) { if (!see[k]) continue; let s = 60 - big(k); for (const d of docks) d.queue.forEach((b, i) => { if (b.color === k && !b.hidden) s = Math.min(s, i * 10 - big(k)); }); if (loose) s = this.rnd() * 100; if (s < soon) { soon = s; best = k; } }
    if (best) pick(best, FULL * (loose ? .042 : .026)); else this.wait = 10;
  }
  tick() {
    const g = this.g; if (g.state !== 'play') return; if (this.wait-- > 0) return; if (this.budget <= 0 || !this.k) { this.choose(); this.aim = -1; if (this.budget <= 0) return; }
    if (!(this.aim >= 0) || g.sim.t % 5 === 0 || g.sim.pc[this.aim] !== this.k) { this.aim = this.near(this.k); if (this.aim < 0) { this.budget = 0; this.wait = 5; return; } }
    const X = this.aim % GW, Y = this.aim / GW | 0, d = Math.hypot(X - this.x, Y - this.y), m = Math.min(1, 4.5 * Z / (d || 1)), x = this.x + (X - this.x) * m, y = this.y + (Y - this.y) * m; this.budget -= g.rub(this.x, this.y, x, y, this.k); this.x = x; this.y = y;
  }
}
export function play(level, seed, how, cap = 60 * 600, set = pics(level.world)) {
  const g = new Game(level, seed, set), bot = new Bot(g, how, seed); let t = 0, ms = 0; while (g.state === 'play' && t++ < cap) { bot.tick(); const a = performance.now(); g.step(); ms += performance.now() - a; g.sim.events.length = 0; }
  return { state: g.state === 'play' ? 'stuck' : g.state, secs: t / 60, peak: g.peak, stars: g.stars, plan: g.plan, left: g.left, tools: Object.values(g.used).reduce((a, b) => a + b), full: g.full, score: Math.round(g.score), ms: ms / t, lost: g.sim.lost, colors: g.docks.map(d => `${d.color}:${d.have}/${d.need}`).join(' ') };
}

if (!isMainThread && workerData === 'bot') parentPort.on('message', ({ i, seed, how }) => parentPort.postMessage({ i, r: play(i < 0 ? endless(-1 - i, seed) : LEVELS[i], seed, how, i < 0 ? 60 * 900 : undefined) }));
else if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const [range = '1-60', how = 'calm', games = '1'] = process.argv.slice(2), jobs = [], res = {}; const [a, b = a] = range.split('-').map(Number);
  if (range === 'endless') for (let w = 0; w < 5; w++) for (let s = 0; s < +games; s++) jobs.push({ i: -1 - w, seed: 77 + s * 13, how });
  else for (let i = a - 1; i < Math.min(b, LEVELS.length); i++) for (let s = 0; s < +games; s++) jobs.push({ i, seed: s ? s * 101 + i : 1000 + i, how }); // the first seed is the one the game itself uses
  const order = [...new Set(jobs.map(j => j.i))], total = jobs.length, avg = l => l.reduce((x, y) => x + y, 0) / l.length; let at = 0, done = 0, bad = 0;
  const report = () => { // one line per level, as soon as its games are in
    for (; at < order.length && res[order[at]]?.length === +games; at++) {
      const i = order[at], r = res[i], L = i < 0 ? { title: 'Overtime', world: -1 - i } : LEVELS[i], won = r.filter(x => x.state === 'won'), not = r.filter(x => x.state !== 'won'); if (!won.length) bad++;
      console.log(`${String(i < 0 ? '' : i + 1).padStart(2)} ${WORLDS[L.world].id.padEnd(8)} ${L.title.padEnd(25)} ${i < 0 ? '' : `won ${String(Math.round(won.length / r.length * 100)).padStart(3)}%  `}${avg(r.map(x => x.secs)).toFixed(0).padStart(3)} s  plan ${avg(r.map(x => x.plan)).toFixed(2)}  fullest ${String(Math.round(avg(r.map(x => x.peak)) * 100)).padStart(3)}%  stars ${r.map(x => x.stars).join('')}  buckets ${String(Math.round(avg(r.map(x => x.full)))).padStart(2)}  tools ${avg(r.map(x => x.tools)).toFixed(1)}  score ${Math.round(avg(r.map(x => x.score)))}  ${avg(r.map(x => x.ms)).toFixed(2)} ms${i >= 0 && not.length ? '   ' + not.map(x => `${x.state}, ${x.left} left (${x.colors})`).join('; ') : ''}${r.some(x => x.lost) ? '  paid by hand: ' + r.map(x => x.lost) : ''}`);
    }
    if (done === total && range !== 'endless') console.log(bad ? `${bad} levels never won` : 'every level was won');
  };
  for (let n = 0; n < Math.min(os.cpus().length, jobs.length || 1); n++) { const w = new Worker(new URL(import.meta.url), { workerData: 'bot' }); const next = () => { const j = jobs.shift(); j ? w.postMessage(j) : w.terminate(); }; w.on('message', ({ i, r }) => { (res[i] ||= []).push(r); done++; report(); next(); }); w.on('error', e => { console.error(e); process.exit(1); }); next(); }
}
