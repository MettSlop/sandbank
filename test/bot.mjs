// Plays the levels. Four players:
//   clever  looks at the rim of the picture for the spot that suits the buckets on the belt best, waits when that pays, uses tools in need
//   casual  thinks a little: goes for colours that are on the belt, sloppily, mostly sees big pieces coming, and stops when the counter looks full
//   wild    rubs wherever there's something to rub, without a break, and never looks at the belt
//   patient digs upwards in strokes and only waits as soon as the counter is half full. Shows whether waiting always helps: his longest wait without a grain going into a bucket is printed
//   node test/bot.mjs                     all levels, all four
//   node test/bot.mjs 13-24 clever 4      levels 13 to 24, 4 games each
//   node test/bot.mjs endless clever 2
import { Worker, isMainThread, parentPort, workerData } from 'node:worker_threads';
import fs from 'node:fs'; import os from 'node:os'; import { fileURLToPath } from 'node:url';
import { GW, GH, PH, WORLDS } from '../src/data.js';
import { Game } from '../src/rules.js';
import { LEVELS, endless } from '../src/levels.js';

const SOLID = 10, R = 14;
export const pics = w => { try { return JSON.parse(fs.readFileSync(new URL(`../assets/pics/${WORLDS[w].id}.json`, import.meta.url))); } catch { return {}; } };

export class Bot {
  constructor(g, how = 'clever', seed = 1) { this.g = g; this.how = how; this.x = GW / 2; this.y = PH + 20; this.goal = null; this.wait = 30; this.think = 0; this.stalled = 0; this.quiet = this.longest = 0; this.r = (seed * 99991 + how.length * 77) | 0; }
  rnd() { this.r = (Math.imul(this.r, 1664525) + 1013904223) | 0; return (this.r >>> 8) / 16777216; }
  // Places where solid sand touches open space
  rim(step) { const { a: c, u } = this.g.sim, out = [], o = this.rnd() * step | 0, open = j => c[j] === 0 || (c[j] < SOLID && u[j] !== 0); for (let y = PH - 1; y >= 0; y--) for (let x = (o + y * 7) % step; x < GW; x += step) { const i = y * GW + x; if (c[i] === SOLID && (open(i + GW) || (x && open(i - 1)) || (x < GW - 1 && open(i + 1)) || (y && open(i - GW)))) out.push(i); } return out; }
  // What a brush there would bring down, by colour
  under(x, y, n) { const { a: c, pc } = this.g.sim; n.fill(0); for (let dy = -R + 1; dy < R; dy += 3) for (let dx = -R + 1; dx < R; dx += 3) { const X = x + dx, Y = y + dy; if (X >= 0 && X < GW && Y >= 0 && Y < PH && dx * dx + dy * dy < R * R && c[Y * GW + X] === SOLID) n[pc[Y * GW + X]] += 9; } return n; }
  // What would come down by itself if the brush went there: on a grid of 4 x 4 grains, what has no hold left. By colour.
  falls(x, y, n) {
    const far = Math.hypot(x - this.x, y - this.y) > 60, ax = far ? x : this.x, ay = far ? y : this.y, lx = x - ax, ly = y - ay, len = lx * lx + ly * ly || 1, cut = (px, py) => { const q = Math.max(0, Math.min(1, ((px - ax) * lx + (py - ay) * ly) / len)); return (px - ax - q * lx) ** 2 + (py - ay - q * ly) ** 2 <= (R + 2) ** 2; }; // the finger's way there counts too
    const { a: c, pc } = this.g.sim, W = GW / 4, H = PH / 4, s = this.grid ||= new Uint8Array(W * H), list = this.list ||= new Int32Array(W * H); let end = 0; n.fill(0);
    for (let Y = 0, j = 0; Y < H; Y++) for (let X = 0; X < W; X++, j++) { const px = X * 4 + 2, py = Y * 4 + 2; s[j] = c[py * GW + px] === SOLID && !cut(px, py) ? 1 : 0; if (s[j] && (!X || X === W - 1 || !Y || c[(py + 4) * GW + px] === 8 || c[py * GW + px + 4] === 8 || c[py * GW + px - 4] === 8 || (Y && c[(py - 4) * GW + px] === 8))) { s[j] = 2; list[end++] = j; } }
    while (end) { const j = list[--end], X = j % W; for (const q of [j - W, j + W, X ? j - 1 : -1, X < W - 1 ? j + 1 : -1]) if (q >= 0 && q < W * H && s[q] === 1) { s[q] = 2; list[end++] = q; } }
    let sum = 0; for (let j = 0; j < W * H; j++) if (s[j] === 1) { n[pc[((j / W | 0) * 4 + 2) * GW + j % W * 4 + 2]] += 16; sum += 16; } return sum;
  }
  choose() {
    const g = this.g, { sim } = g, near = i => Math.hypot(i % GW - this.x, (i / GW | 0) - this.y), all = this.rim(5); if (!all.length) { this.wait = 8; return null; }
    if (this.how === 'wild') { let best = null, top = 1e9; for (let n = 0; n < 6; n++) { const i = all[this.rnd() * all.length | 0], d = near(i) + this.rnd() * 90; if (d < top) { top = d; best = i; } } return best; }
    const smart = this.how === 'clever', room = new Float64Array(8).fill(-1), soon = new Float64Array(8).fill(9); let busy = 0;
    for (const b of g.belt) if (!b.chained) room[b.color] = Math.max(0, room[b.color]) + b.need - b.have; for (let k = 1; k < 7; k++) { if (room[k] > 0 && sim.lies[k] > 150) busy += Math.min(room[k], sim.lies[k]); if (room[k] >= 0 && smart) room[k] -= sim.loose[k]; } g.next.forEach((b, i) => { if (!b.hidden && i < 3) soon[b.color] = Math.min(soon[b.color], i); });
    if (sim.t - (this.seenAt ?? -999) > 90) { this.flows = (this.seenLeft ?? 1e9) - g.left > 150; this.seenAt = sim.t; this.seenLeft = g.left; } if (!this.flows) busy = 0; else this.stalled = 0; // waiting only pays while something is running off
    const load = (sim.pile + sim.air) / g.room, n = new Float64Array(8); let best = null, top = -1e9; const cand = [];
    for (let t = smart ? 60 : 16; t > 0; t--) { const i = all[this.rnd() * all.length | 0], x = i % GW, y = i / GW | 0; this.under(x, y, n); let s = 0, sum = 1; for (let k = 1; k < 7; k++) { sum += n[k]; s += n[k] * (room[k] > (smart ? n[k] : 0) ? 1 : room[k] >= 0 && !smart ? .4 : smart ? -1.1 - load + (soon[k] < 3 ? .5 - soon[k] * .12 : 0) : -.8); } s = s / sum * Math.min(1, sum / 200) + (smart ? 0 : this.rnd() * .7) - near(i) * .0012 + y / PH * .08; if (smart) cand.push({ i, s }); else if (s > top && !(this.rnd() < .8 && this.falls(x, y, n) > g.room * (.75 - load * .5))) { top = s; best = i; } } // casual: sees most of the really big pieces coming
    if (smart) { // the best few are thought through to the end
      cand.sort((a, b) => b.s - a.s); for (const q of cand.slice(0, 7)) { if (q.s <= top) break; const down = this.falls(q.i % GW, q.i / GW | 0, n); if (down > 300) { let fit = 0; for (let k = 1; k < 7; k++) fit += Math.min(n[k], Math.max(0, room[k])); q.s -= load + (down - fit * .6) / g.room > .62 ? 4 : (down - fit) / 6000; } if (q.s > top) { top = q.s; best = q.i; } }
      if (!this.flows && this.stalled++ > 12) { if (this.help(load)) { this.stalled = 0; return null; } return best; } // nothing moves any more: then the least bad one
      if (top < -2.5) { if (busy > 250) { this.wait = 6; return null; } if (this.help(load)) return null; }
      const rest = sim.size(sim.layer, true) / (sim.size(sim.layer) || 1), full = rest < .17 ? .42 : .66; // soon the rest comes down in one go: needs room
      if (load > full || (top < 0 && load > full - .2)) { if (busy > 250) { this.wait = 6; return null; } if (this.help(load)) return null; if (load > .9) { this.wait = 10; return null; } }
      else if (top < -.1 && busy > 900 && load > .2) { this.wait = 6; return null; }
    } else if (best === null) { this.wait = 25; this.help(load); return null; } else if (load > .72 && busy > 300) { this.wait = 40 + this.rnd() * 50; return null; } else if (load > .85 && this.help(load)) return null;
    return best;
  }
  help(load) { const g = this.g; if (this.g.sim.shining > 400 && this.g.sim.awake) { this.wait = 10; return true; } if (load > .6 && g.charge.tilt >= 1 && g.use('tilt')) { this.wait = 60; return true; } if (g.charge.swap >= 1 && g.use('swap')) { this.wait = 60; return true; }
    if (g.charge.pinch >= 1) { const c = g.sim.a; for (let i = (GH - 12) * GW; i < c.length; i += 5) if (c[i] && c[i] < 7 && !g.belt.some(b => b.color === c[i] && !b.chained)) { g.use('pinch', i % GW, i / GW | 0); this.wait = 60; return true; } } return false; }
  patient() {
    const g = this.g, { sim } = g, rest = sim.pile + sim.air > g.room * .55, x = GW / 2 + GW * .49 * Math.sin(sim.t / 16); let y = this.y; if (!rest && (y -= .2) < 0) y = PH + 6; if (!rest && Math.abs(y - this.y) < 30) g.rub(this.x, this.y, x, y); this.x = x; this.y = y;
    if (!rest || g.left !== this.left) { this.left = g.left; this.quiet = 0; } else this.longest = Math.max(this.longest, ++this.quiet);
  }
  tick() {
    const g = this.g; if (g.state !== 'play') return; if (this.how === 'patient') return this.patient(); if (this.wait-- > 0) return; const c = g.sim.a;
    if (this.goal === null || c[this.goal] !== SOLID || this.think-- <= 0) { const was = this.goal; this.goal = this.choose(); this.think = this.how === 'clever' ? 12 : 25; if (this.goal === null) return; if (was === null || Math.hypot(this.goal % GW - this.x, (this.goal / GW | 0) - this.y) > 60) { const i = this.goal; this.x = i % GW; this.y = (i / GW | 0) + (c[i + GW] !== SOLID ? 8 : 0); this.wait = this.how === 'wild' ? 5 : 10; return; } } // lifts the finger and puts it down there
    const X = this.goal % GW + (this.how === 'casual' ? (this.rnd() - .5) * 8 : 0), Y = this.goal / GW | 0, d = Math.hypot(X - this.x, Y - this.y), m = Math.min(1, (this.how === 'clever' ? 6 : 8) / (d || 1)), x = this.x + (X - this.x) * m, y = this.y + (Y - this.y) * m; g.rub(this.x, this.y, x, y); this.x = x; this.y = y;
  }
}
export function play(level, seed, how, cap = 60 * 420, set = pics(level.world)) {
  const g = new Game(level, seed, set), bot = new Bot(g, how, seed), cpu = process.cpuUsage(); let t = 0, idle = 0, drops = 0; while (g.state === 'play' && bot.quiet < 1500 && t++ < cap) { bot.tick(); if (bot.wait > 0) idle++; g.step(); for (const e of g.sim.events) if (e.t === 'break') drops++; g.sim.events.length = 0; }
  const used = process.cpuUsage(cpu).user / 1000; return { state: g.state !== 'play' ? g.state : (level.endless || how === 'patient') && bot.quiet < 1500 ? 'slow' : 'stuck', longest: bot.longest / 60, secs: t / 60, idle: idle / t, peak: g.peak, stars: g.stars, left: g.left / g.total, tools: Object.values(g.used).reduce((a, b) => a + b), full: g.full, drops, score: Math.round(g.score), ms: used / t, lost: g.sim.lost, belt: g.belt.map(b => `${b.color}:${b.have}/${b.need}${b.chained ? 'c' : ''}`).join(' '), loose: [...g.sim.loose].slice(1, 7).join(' ') };
}

if (!isMainThread && workerData === 'bot') parentPort.on('message', ({ i, seed, how, more }) => parentPort.postMessage({ i, how, seed, r: play(i < 0 ? endless(-1 - i, seed) : more ? { ...LEVELS[i], ...more, deal: { ...LEVELS[i].deal, ...more.deal } } : LEVELS[i], seed, how, i < 0 ? 60 * 900 : undefined) }));
// Plays a list of { i, seed, how, more } on all cores and calls done(job, result) for each.
export function crew(jobs, done) {
  return new Promise(end => { let open = 0; for (let n = 0; n < Math.min(os.cpus().length, jobs.length); n++) { open++; const w = new Worker(new URL(import.meta.url), { workerData: 'bot' }); let job; const next = () => { job = jobs.shift(); if (job) w.postMessage(job); else { w.terminate(); if (!--open) end(); } }; w.on('message', ({ r }) => { done(job, r); next(); }); w.on('error', e => { console.error(job, e); process.exit(1); }); next(); } });
}
if (isMainThread && process.argv[1] === fileURLToPath(import.meta.url)) {
  const [range = '1-60', who = 'all', games = '2'] = process.argv.slice(2), hows = who === 'all' ? ['clever', 'casual', 'wild', 'patient'] : who.split(','), jobs = [], res = {}, sum = {}; const [a, b = a] = range.split('-').map(Number);
  const list = range === 'endless' ? [-1, -2, -3, -4, -5] : LEVELS.map((_, i) => i).slice(a - 1, b), avg = (l, f) => l.reduce((x, y) => x + f(y), 0) / (l.length || 1); let at = 0, bad = 0;
  for (const i of list) for (const how of hows) for (let s = 0; s < +games; s++) jobs.push({ i, how, seed: i < 0 ? 77 + s * 13 : s ? s * 101 + i : 1000 + i }); // the first seed is the one the game itself uses
  await crew(jobs, ({ i, how }, r) => {
    (res[i + how] ||= []).push(r);
    for (; at < list.length && hows.every(h => res[list[at] + h]?.length === +games); at++) { // one line per level, as soon as its games are in
      const i = list[at], L = i < 0 ? { title: 'Overtime', world: -1 - i } : LEVELS[i]; let line = `${String(i < 0 ? '' : i + 1).padStart(2)} ${WORLDS[L.world].id.padEnd(8)}${L.title.padEnd(24)}`, more = '';
      for (const h of hows) { const r = res[i + h], won = r.filter(x => x.state === 'won'), safe = r.filter(x => x.state === 'won' && x.peak < .9); sum[h] = (sum[h] || 0) + won.length; if (h === 'clever' && !won.length) bad++;
        line += ` | ${h} ${i < 0 ? avg(r, x => x.full).toFixed(0) + ' buckets' : `${won.length}/${r.length}`} ${avg(r, x => x.secs).toFixed(0).padStart(3)}s ${String(Math.round(avg(r, x => x.peak) * 100)).padStart(3)}%` + (h === 'clever' ? ` ${r.map(x => x.stars || '-').join('')} tools ${avg(r, x => x.tools).toFixed(1)} idle ${(avg(r, x => x.idle) * 100).toFixed(0)}% ${avg(r, x => x.ms).toFixed(2)}ms` : h === 'wild' ? ` drops ${avg(r, x => x.drops).toFixed(1)}` : h === 'patient' ? ` longest wait ${Math.max(...r.map(x => x.longest)).toFixed(0)}s` : ` ${r.map(x => x.stars || '-').join('')}`);
        for (const x of r) { if (x.state === 'stuck') more += `\n     ${h} stuck, ${Math.round(x.left * 100)}% left, belt ${x.belt}, loose ${x.loose}`; if (x.lost) more += `\n     ${h}: ${x.lost} grains lost`; } }
      console.log(line + more);
    }
  });
  if (range !== 'endless') console.log(hows.map(h => `${h} won ${sum[h]} of ${list.length * games}`).join(', ') + (hows.includes('clever') ? bad ? `; ${bad} levels never won` : '; every level can be won' : ''));
}
