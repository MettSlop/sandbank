// Plays the levels. Three players:
//   clever  rubs what the buckets ask for, digs towards what comes next, uses a tool when the counter gets full
//   naive   rubs colours that have a bucket until the bucket is gone. None to be seen? Then it digs anywhere. No plan, no tools
//   wild    rubs whatever is under the finger and never looks at a bucket
//   node test/bot.mjs                     all levels, clever and naive
//   node test/bot.mjs 13-24 naive 4       levels 13 to 24, 4 games each
//   node test/bot.mjs endless clever 2
import { Worker, isMainThread, parentPort, workerData } from 'node:worker_threads';
import fs from 'node:fs'; import os from 'node:os'; import { fileURLToPath } from 'node:url';
import { GW, PH, WORLDS } from '../src/data.js';
import { Game } from '../src/rules.js';
import { LEVELS, endless } from '../src/levels.js';

const Z = GW / 120, FULL = GW * PH;
export const pics = w => { try { return JSON.parse(fs.readFileSync(new URL(`../assets/pics/${WORLDS[w].id}.json`, import.meta.url))); } catch { return {}; } };

export class Bot {
  constructor(g, how = 'clever', seed = 1) { this.g = g; this.how = how; this.x = GW / 2; this.y = PH / 2; this.k = 0; this.wait = 20; this.budget = 0; this.r = seed * 99991; }
  rnd() { this.r = (Math.imul(this.r, 1664525) + 1013904223) | 0; return (this.r >>> 8) / 16777216; }
  near(k) { // closest spot of colour k; looks roughly first, then at every grain
    const { pc, pt, t } = this.g.sim; for (const S of [3 * Z, 1]) { let best = 1e9, at = -1; const o = this.rnd() * S | 0, q = this.rnd() * S | 0; for (let y = o; y < PH; y += S) for (let x = q; x < GW; x += S) { const i = y * GW + x; if (pc[i] !== k || t - pt[i] < 16) continue; const d = (x - this.x) ** 2 + (y - this.y) ** 2; if (d < best) { best = d; at = i; } } if (at >= 0) return at; } return -1;
  }
  choose() {
    const g = this.g, { sim, docks } = g, see = new Int32Array(8); for (let i = 0; i < sim.pc.length; i += 7) see[sim.pc[i]] += 7; const big = k => see[k] / FULL * 40;
    const pick = (k, n) => { this.budget = n; if (k !== this.k) { this.k = k; this.wait = 16; } }, any = () => { const all = [1, 2, 3, 4, 5, 6].filter(k => see[k] > 200); return all.length ? all[this.rnd() * all.length | 0] : see.findIndex((n, k) => k && n); }, flowing = docks.some(d => d.away) || sim.loose.some((n, k) => n > 200 && sim.aim[k]);
    if (this.how === 'wild') { const k = sim.pc[(this.rnd() * PH | 0) * GW + (this.rnd() * GW | 0)] || any(); if (k > 0) pick(k, FULL * (.02 + this.rnd() * .04)); return; }
    if (this.how === 'naive') {
      const want = docks.filter(d => d.color && !d.chained && !d.away && see[d.color]).map(d => d.color); if (want.length) return pick(want.includes(this.k) ? this.k : want[this.rnd() * want.length | 0], FULL * .01);
      if (flowing) { this.wait = 12; this.budget = 0; return; } const k = any(); return k > 0 ? pick(k, FULL * .04) : void (this.wait = 10);
    }
    let best = 0, top = -1; for (let k = 1; k < 7; k++) { let room = -(sim.loose[k] - sim.glowing[k]); for (const d of docks) if (d.color === k && !d.chained && !d.away) room += d.need - d.have; if (room > 20 && see[k]) { const s = (k === this.k ? 1e6 : 0) + Math.min(room, see[k]); if (s > top) { top = s; best = k; this.room = room; } } }
    if (best) return pick(best, this.room + 10);
    if (flowing) { this.wait = 6; this.budget = 0; return; } // something is on its way
    if (g.fill > .7) for (const t of ['tilt', 'pinch', 'swap']) if (g.charge[t] >= 1) { if (t === 'pinch') { const { c } = sim; for (let i = (PH + 10 * Z) * GW; i < c.length; i += 7) if (c[i] && c[i] < 7 && !sim.aim[c[i]]) { g.use('pinch', i % GW, i / GW | 0); break; } } else g.use(t); this.wait = 40; this.budget = 0; return; }
    let soon = 1e9; for (let k = 1; k < 7; k++) { if (!see[k]) continue; let s = 60 - big(k); for (const d of docks) d.queue.forEach((b, i) => { if (b.color === k && !b.hidden) s = Math.min(s, i * 10 - big(k)); }); if (s < soon) { soon = s; best = k; } }
    if (best) pick(best, FULL * .026); else this.wait = 10;
  }
  tick() {
    const g = this.g; if (g.state !== 'play') return; if (this.wait-- > 0) return; if (this.budget <= 0 || !this.k) { this.choose(); this.aim = -1; if (this.budget <= 0) return; }
    if (!(this.aim >= 0) || g.sim.t % 5 === 0 || g.sim.pc[this.aim] !== this.k) { this.aim = this.near(this.k); if (this.aim < 0) { this.budget = 0; this.wait = 5; return; } }
    const X = this.aim % GW, Y = this.aim / GW | 0, d = Math.hypot(X - this.x, Y - this.y), m = Math.min(1, 4.5 * Z / (d || 1)), x = this.x + (X - this.x) * m, y = this.y + (Y - this.y) * m; this.budget -= g.rub(this.x, this.y, x, y, this.k); this.x = x; this.y = y;
  }
}
export function play(level, seed, how, cap = 60 * 600, set = pics(level.world)) {
  const g = new Game(level, seed, set), bot = new Bot(g, how, seed); let t = 0, ms = 0; while (g.state === 'play' && t++ < cap) { bot.tick(); const a = performance.now(); g.step(); ms += performance.now() - a; g.sim.events.length = 0; }
  return { state: g.state === 'play' ? 'stuck' : g.state, secs: t / 60, peak: g.peak, stars: g.stars, plan: g.plan.mess, smart: g.plan.smart, left: g.left, tools: Object.values(g.used).reduce((a, b) => a + b), full: g.full, score: Math.round(g.score), ms: ms / t, lost: g.sim.lost, colors: g.docks.map(d => `${d.color}:${d.have}/${d.need}`).join(' ') };
}

if (!isMainThread && workerData === 'bot') parentPort.on('message', ({ i, seed, how }) => parentPort.postMessage({ i, how, r: play(i < 0 ? endless(-1 - i, seed) : LEVELS[i], seed, how, i < 0 ? 60 * 900 : undefined) }));
else if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const [range = '1-60', who = 'both', games = '2'] = process.argv.slice(2), hows = who === 'both' ? ['clever', 'naive'] : [who], jobs = [], res = {}, sum = {}; const [a, b = a] = range.split('-').map(Number);
  const list = range === 'endless' ? [-1, -2, -3, -4, -5] : LEVELS.map((_, i) => i).slice(a - 1, b);
  for (const i of list) for (const how of hows) for (let s = 0; s < +games; s++) jobs.push({ i, how, seed: i < 0 ? 77 + s * 13 : s ? s * 101 + i : 1000 + i }); // the first seed is the one the game itself uses
  const avg = (l, f) => l.reduce((x, y) => x + f(y), 0) / (l.length || 1); let at = 0, bad = 0;
  const report = () => { // one line per level, as soon as its games are in
    for (; at < list.length && hows.every(h => res[list[at] + h]?.length === +games); at++) {
      const i = list[at], L = i < 0 ? { title: 'Overtime', world: -1 - i } : LEVELS[i]; let line = `${String(i < 0 ? '' : i + 1).padStart(2)} ${WORLDS[L.world].id.padEnd(8)}${L.title.padEnd(24)}`, more = '';
      for (const h of hows) { const r = res[i + h], won = r.filter(x => x.state === 'won'); sum[h] = (sum[h] || 0) + won.length; if (h === 'clever' && !won.length) bad++;
        line += ` | ${h} ${i < 0 ? '' : `${won.length}/${r.length} `}${avg(r, x => x.secs).toFixed(0).padStart(3)}s full ${String(Math.round(avg(r, x => x.peak) * 100)).padStart(3)}% ${r.map(x => '-*'.charAt(x.stars > 0) + (x.stars || '')).join(' ')}${h === 'naive' ? '' : ` tools ${avg(r, x => x.tools).toFixed(1)} plan ${avg(r, x => x.smart).toFixed(2)}/${avg(r, x => x.plan).toFixed(2)} buckets ${avg(r, x => x.full).toFixed(0)} score ${avg(r, x => x.score).toFixed(0)}`} ${avg(r, x => x.ms).toFixed(2)}ms`;
        for (const x of r) { if (x.state === 'stuck') more += `\n     ${h} stuck, ${x.left} left: ${x.colors}`; if (x.lost) more += `\n     ${h}: ${x.lost} grains paid in by hand`; } }
      console.log(line + more);
    }
    if (at === list.length && range !== 'endless') console.log(hows.map(h => `${h} won ${sum[h]} of ${list.length * games}`).join(', ') + (hows.includes('clever') ? bad ? `; ${bad} levels never won` : '; every level can be won' : ''));
  };
  for (let n = 0; n < Math.min(os.cpus().length, jobs.length || 1); n++) { const w = new Worker(new URL(import.meta.url), { workerData: 'bot' }); const next = () => { const j = jobs.shift(); j ? w.postMessage(j) : w.terminate(); }; w.on('message', ({ i, how, r }) => { (res[i + how] ||= []).push(r); report(); next(); }); w.on('error', e => { console.error(e); process.exit(1); }); next(); }
}
