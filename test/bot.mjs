// Plays the levels. Three players:
//   clever  looks at the rim of the picture for the spot that suits the buckets on the belt best, waits when that pays, uses tools in need
//   casual  thinks a little: goes for colours that are on the belt, sloppily, and stops when the counter looks full
//   wild    rubs wherever there's something to rub and never looks at the belt
//   node test/bot.mjs                     all levels, all three
//   node test/bot.mjs 13-24 clever 4      levels 13 to 24, 4 games each
//   node test/bot.mjs endless clever 2
import { Worker, isMainThread, parentPort, workerData } from 'node:worker_threads';
import fs from 'node:fs'; import os from 'node:os'; import { fileURLToPath } from 'node:url';
import { GW, GH, PH, WORLDS } from '../src/data.js';
import { Game, ROOM } from '../src/rules.js';
import { LEVELS, endless } from '../src/levels.js';

const SOLID = 10, R = 14;
export const pics = w => { try { return JSON.parse(fs.readFileSync(new URL(`../assets/pics/${WORLDS[w].id}.json`, import.meta.url))); } catch { return {}; } };

export class Bot {
  constructor(g, how = 'clever', seed = 1) { this.g = g; this.how = how; this.x = GW / 2; this.y = PH + 20; this.goal = null; this.wait = 30; this.think = 0; this.r = (seed * 99991 + how.length * 77) | 0; }
  rnd() { this.r = (Math.imul(this.r, 1664525) + 1013904223) | 0; return (this.r >>> 8) / 16777216; }
  // Places where solid sand touches open space
  rim(step) { const c = this.g.sim.a, out = [], o = this.rnd() * step | 0; for (let y = PH - 1; y >= 0; y--) for (let x = (o + y * 7) % step; x < GW; x += step) { const i = y * GW + x; if (c[i] === SOLID && (c[i + GW] !== SOLID || (x && c[i - 1] !== SOLID) || (x < GW - 1 && c[i + 1] !== SOLID) || (y && c[i - GW] !== SOLID))) out.push(i); } return out; }
  // What a brush there would bring down, by colour
  under(x, y, n) { const { a: c, pc } = this.g.sim; n.fill(0); for (let dy = -R + 1; dy < R; dy += 3) for (let dx = -R + 1; dx < R; dx += 3) { const X = x + dx, Y = y + dy; if (X >= 0 && X < GW && Y >= 0 && Y < PH && dx * dx + dy * dy < R * R && c[Y * GW + X] === SOLID) n[pc[Y * GW + X]] += 9; } return n; }
  choose() {
    const g = this.g, { sim } = g, near = i => Math.hypot(i % GW - this.x, (i / GW | 0) - this.y), all = this.rim(5); if (!all.length) { this.wait = 8; return null; }
    if (this.how === 'wild') { let best = null, top = 1e9; for (let n = 0; n < 6; n++) { const i = all[this.rnd() * all.length | 0], d = near(i) + this.rnd() * 90; if (d < top) { top = d; best = i; } } return best; }
    const smart = this.how === 'clever', room = new Float64Array(8).fill(-1), soon = new Float64Array(8).fill(9); let busy = 0;
    for (const b of g.belt) if (!b.chained) room[b.color] = Math.max(0, room[b.color]) + b.need - b.have; for (let k = 1; k < 7; k++) { if (room[k] > 0 && sim.lies[k] > 150) busy += Math.min(room[k], sim.lies[k]); if (room[k] >= 0 && smart) room[k] -= sim.loose[k]; } g.next.forEach((b, i) => { if (!b.hidden && i < 3) soon[b.color] = Math.min(soon[b.color], i); });
    const load = (sim.pile + sim.air) / ROOM, n = new Float64Array(8); let best = null, top = -1e9;
    for (let t = smart ? 60 : 16; t > 0; t--) { const i = all[this.rnd() * all.length | 0], x = i % GW, y = i / GW | 0; this.under(x, y, n); let s = 0, sum = 1; for (let k = 1; k < 7; k++) { sum += n[k]; s += n[k] * (room[k] > (smart ? n[k] : 0) ? 1 : room[k] >= 0 && !smart ? .4 : smart ? -1.1 - load + (soon[k] < 3 ? .5 - soon[k] * .12 : 0) : -.8); } s = s / sum * Math.min(1, sum / 200) + (smart ? 0 : this.rnd() * .7) - near(i) * .0012 + y / PH * .08; if (s > top) { top = s; best = i; } }
    if (smart) {
      const rest = sim.size(sim.layer, true) / (sim.size(sim.layer) || 1), full = rest < .17 ? .42 : .66; // soon the rest comes down in one go: needs room
      if (load > full || (top < 0 && load > full - .2)) { if (busy > 250) { this.wait = 6; return null; } if (this.help(load)) return null; if (load > .9) { this.wait = 10; return null; } }
      else if (top < -.1 && busy > 900 && load > .2) { this.wait = 6; return null; }
    } else if (load > .72 && busy > 300) { this.wait = 40 + this.rnd() * 50; return null; } else if (load > .85 && this.help(load)) return null;
    return best;
  }
  help(load) { const g = this.g; if (this.g.sim.glowing.some(n => n > 50)) { this.wait = 10; return true; } if (load > .6 && g.charge.tilt >= 1 && g.use('tilt')) { this.wait = 60; return true; } if (g.charge.swap >= 1 && g.use('swap')) { this.wait = 60; return true; }
    if (g.charge.pinch >= 1) { const c = g.sim.a; for (let i = (GH - 12) * GW; i < c.length; i += 5) if (c[i] && c[i] < 7 && !g.belt.some(b => b.color === c[i] && !b.chained)) { g.use('pinch', i % GW, i / GW | 0); this.wait = 60; return true; } } return false; }
  tick() {
    const g = this.g; if (g.state !== 'play' || this.wait-- > 0) return; const c = g.sim.a;
    if (this.goal === null || c[this.goal] !== SOLID || this.think-- <= 0) { const was = this.goal; this.goal = this.choose(); this.think = this.how === 'clever' ? 12 : 25; if (this.goal === null) return; if (was === null || Math.hypot(this.goal % GW - this.x, (this.goal / GW | 0) - this.y) > 60) { const i = this.goal; this.x = i % GW; this.y = (i / GW | 0) + (c[i + GW] !== SOLID ? 8 : 0); this.wait = this.how === 'wild' ? 5 : 10; return; } } // lifts the finger and puts it down there
    const X = this.goal % GW + (this.how === 'casual' ? (this.rnd() - .5) * 8 : 0), Y = this.goal / GW | 0, d = Math.hypot(X - this.x, Y - this.y), m = Math.min(1, (this.how === 'clever' ? 6 : 8) / (d || 1)), x = this.x + (X - this.x) * m, y = this.y + (Y - this.y) * m; g.rub(this.x, this.y, x, y); this.x = x; this.y = y;
  }
}
export function play(level, seed, how, cap = 60 * 420, set = pics(level.world)) {
  const g = new Game(level, seed, set), bot = new Bot(g, how, seed), cpu = process.cpuUsage(); let t = 0, idle = 0, drops = 0; while (g.state === 'play' && t++ < cap) { bot.tick(); if (bot.wait > 0) idle++; g.step(); for (const e of g.sim.events) if (e.t === 'break') drops++; g.sim.events.length = 0; }
  const used = process.cpuUsage(cpu).user / 1000; return { state: g.state === 'play' ? 'stuck' : g.state, secs: t / 60, idle: idle / t, peak: g.peak, stars: g.stars, left: g.left / g.total, tools: Object.values(g.used).reduce((a, b) => a + b), full: g.full, drops, score: Math.round(g.score), ms: used / t, lost: g.sim.lost, belt: g.belt.map(b => `${b.color}:${b.have}/${b.need}${b.chained ? 'c' : ''}`).join(' '), loose: [...g.sim.loose].slice(1, 7).join(' ') };
}

if (!isMainThread && workerData === 'bot') parentPort.on('message', ({ i, seed, how, more }) => parentPort.postMessage({ i, how, seed, r: play(i < 0 ? endless(-1 - i, seed) : more ? { ...LEVELS[i], ...more, deal: { ...LEVELS[i].deal, ...more.deal } } : LEVELS[i], seed, how, i < 0 ? 60 * 900 : undefined) }));
// Plays a list of { i, seed, how, more } on all cores and calls done(job, result) for each.
export function crew(jobs, done) {
  return new Promise(end => { let open = 0; for (let n = 0; n < Math.min(os.cpus().length, jobs.length); n++) { open++; const w = new Worker(new URL(import.meta.url), { workerData: 'bot' }); let job; const next = () => { job = jobs.shift(); if (job) w.postMessage(job); else { w.terminate(); if (!--open) end(); } }; w.on('message', ({ r }) => { done(job, r); next(); }); w.on('error', e => { console.error(job, e); process.exit(1); }); next(); } });
}
if (isMainThread && process.argv[1] === fileURLToPath(import.meta.url)) {
  const [range = '1-60', who = 'all', games = '2'] = process.argv.slice(2), hows = who === 'all' ? ['clever', 'casual', 'wild'] : who.split(','), jobs = [], res = {}, sum = {}; const [a, b = a] = range.split('-').map(Number);
  const list = range === 'endless' ? [-1, -2, -3, -4, -5] : LEVELS.map((_, i) => i).slice(a - 1, b), avg = (l, f) => l.reduce((x, y) => x + f(y), 0) / (l.length || 1); let at = 0, bad = 0;
  for (const i of list) for (const how of hows) for (let s = 0; s < +games; s++) jobs.push({ i, how, seed: i < 0 ? 77 + s * 13 : s ? s * 101 + i : 1000 + i }); // the first seed is the one the game itself uses
  await crew(jobs, ({ i, how }, r) => {
    (res[i + how] ||= []).push(r);
    for (; at < list.length && hows.every(h => res[list[at] + h]?.length === +games); at++) { // one line per level, as soon as its games are in
      const i = list[at], L = i < 0 ? { title: 'Overtime', world: -1 - i } : LEVELS[i]; let line = `${String(i < 0 ? '' : i + 1).padStart(2)} ${WORLDS[L.world].id.padEnd(8)}${L.title.padEnd(24)}`, more = '';
      for (const h of hows) { const r = res[i + h], won = r.filter(x => x.state === 'won'), safe = r.filter(x => x.state === 'won' && x.peak < .9); sum[h] = (sum[h] || 0) + won.length; if (h === 'clever' && !won.length) bad++;
        line += ` | ${h} ${i < 0 ? avg(r, x => x.full).toFixed(0) + ' buckets' : `${won.length}/${r.length}`} ${avg(r, x => x.secs).toFixed(0).padStart(3)}s ${String(Math.round(avg(r, x => x.peak) * 100)).padStart(3)}%` + (h === 'clever' ? ` ${r.map(x => x.stars || '-').join('')} tools ${avg(r, x => x.tools).toFixed(1)} idle ${(avg(r, x => x.idle) * 100).toFixed(0)}% ${avg(r, x => x.ms).toFixed(2)}ms` : h === 'wild' ? ` drops ${avg(r, x => x.drops).toFixed(1)}` : ` ${r.map(x => x.stars || '-').join('')}`);
        for (const x of r) { if (x.state === 'stuck') more += `\n     ${h} stuck, ${Math.round(x.left * 100)}% left, belt ${x.belt}, loose ${x.loose}`; if (x.lost) more += `\n     ${h}: ${x.lost} grains lost`; } }
      console.log(line + more);
    }
  });
  if (range !== 'endless') console.log(hows.map(h => `${h} won ${sum[h]} of ${list.length * games}`).join(', ') + (hows.includes('clever') ? bad ? `; ${bad} levels never won` : '; every level can be won' : ''));
}
