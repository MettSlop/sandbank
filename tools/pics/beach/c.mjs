import { pic, F, bg, all, ell, box, blob, line, curve, mv, turn, size, flip, wave, clip, rim, lit, g, soft, rays, gull, cloud, claw, pinch } from './kit.mjs';
const clamp = v => Math.max(0, Math.min(1, v));
const weave = (s, x0, y0, w, h, u = 8, v = 4) => { const a = [], b = []; for (let r = 0; r * v < h; r++) for (let c = -1; c * u < w; c++) { const x = x0 + c * u + (r % 2) * u / 2, y = y0 + r * v; a.push(box(x, y, 2.2, v)); b.push(box(x + 3.4, y, 3, 2)); } return [F(s, 'y1'), clip(s, F(a, 'y0'), F(b, 'y2'))]; };
const stripes = (s, x0, w, n, t, a = 'r', b = 'w') => clip(s, Array.from({ length: n }, (_, i) => F(box(x0 + i * w, -10, w + .2, 160), (i % 2 ? b : a) + t)));
const awning = (x0, y0, w, n, h, t = 1) => Array.from({ length: n }, (_, i) => { const x = x0 + i * w, s = [[x, y0], [x + w, y0], ...curve([[x + w, y0 + h - w * .3], [x + w * .8, y0 + h], [x + w / 2, y0 + h + 1.4], [x + w * .2, y0 + h], [x, y0 + h - w * .3]])], f = i % 2 ? 'w' : 'r'; return F(s, f + t) + clip(s, F(box(x, y0, w, h * .3), f + 2), F(box(x + w * .72, y0, w, h + 4), f + 0)); });

pic('07-front', 'Vacancies', () => {
  const o = [bg('b1'), soft(box(0, 0, 120, 30), 'b0', (x, y) => clamp((16 - y) / 10)), soft(box(0, 20, 120, 40), 'b2', (x, y) => clamp((y - 30) / 18)), cloud(14, 36, .9), cloud(110, 24, 1)];
  o.push(F(box(0, 56, 120, 14), 'b0'), F(wave(61, 1, 24, .1, 72), 'b1'), F(wave(68, 1, 40, .3, 74), 'b2'));
  const sand = blob([-6, 72, 1], [20, 73], [60, 71], [96, 66], [126, 60, 1], [126, 134, 1], [-6, 134, 1]); o.push(F(sand, 'w1'), rim(sand, 'w2', 0, 5), soft(sand, 'w0', (x, y) => clamp((y - 100) / 40) * .5));
  for (const [x, y, w] of [[10, 92, 26], [112, 88, 20], [18, 120, 40], [98, 122, 44]]) o.push(F(line([[x - w / 2, y], [x - w / 6, y - 2], [x + w / 5, y + 1], [x + w / 2, y - 1]], 3.2), 'w0'));
  // grass
  for (const [x, y, k] of [[108, 84, 1], [9, 98, .8]]) for (const [a, h, c] of [[-16, 30, 'g0'], [13, 31, 'g0'], [-8, 40, 'g1'], [6, 44, 'g1'], [-1, 34, 'g2'], [19, 20, 'g1'], [-21, 18, 'g1']]) o.push(F(line([[x + a * .22, y + 2], [x + a * .45 * k, y - h * .55 * k], [x + a * k * 1.15, y - h * k]], 4.2, 1.8), c));
  o.push(F(blob([26, 110], [60, 106], [104, 104], [122, 109], [104, 118], [50, 120]), 'w0'));
  // the chair
  const hood = [...curve([[22, 110, 1], [23, 70], [20, 36], [25, 21], [40, 15, 0], [80, 15], [95, 21], [100, 36], [97, 70], [98, 110, 1]])]; o.push(...weave(hood, 16, 13, 90, 100), rim(hood, 'y0', -4, 0), rim(hood, 'y2', 3, 2.6));
  const ins = box(30, 24, 60, 64, 4); o.push(F(ins, 'y0'));
  for (const x of [31, 60.6]) { const b = blob([x, 76, 1], [x, 46], [x + 3, 38], [x + 14, 35], [x + 25, 38], [x + 28.4, 46], [x + 28.4, 76, 1]); o.push(F(b, 'w1'), stripes(b, x - 3, 7, 5, 1), clip(b, F(box(x - 1, 30, 31, 14), 'w0'), Array.from({ length: 3 }, (_, i) => F(box(x - 3 + i * 14, 30, 7.2, 14), 'r0')))); }
  for (const x of [30, 60.3]) { const c = box(x, 72, 29.6, 14, 4); o.push(F(c, 'w2'), stripes(c, x - 2, 7, 5, 2), clip(c, F(box(x, 81, 30, 6), 'w0'), Array.from({ length: 3 }, (_, i) => F(box(x - 2 + i * 14, 81, 7.2, 6), 'r0'))), clip(c, Array.from({ length: 3 }, (_, i) => F(box(x - 2 + i * 14, 76, 7.2, 5.2), 'r1')))); }
  o.push(awning(27, 24, 9.43, 7, 12));
  o.push(F(box(28, 86, 64, 4), 'y0'), F(box(28, 86, 64, 2), 'y2'));
  for (const x of [32, 62]) { o.push(F(box(x, 99, 26, 12, 2), 'y0'), F(box(x, 99, 26, 7.5, 3), 'w2'), stripes(box(x, 99, 26, 7.5, 3), x - 2, 7, 4, 1)); }
  o.push(F(ell(60, 20, 8.4), 'y0'), F(ell(60, 19.6, 7.4), 'w2'), F([[56, 15], [64, 15], [64, 17.4], [61, 25], [58, 25], [60.6, 17.8], [56, 17.8]], 'r0'));
  return o.join('');
});

pic('07-behind', 'No Vacancies', () => {
  const o = [bg('w1')]; for (let i = 0; i < 7; i++) o.push(F(box(i * 20 - 5, 0, 10, 130), 'r1'), F(box(i * 20 - 5, 0, 3.2, 130), 'r2'), F(box(i * 20 + 5, 0, 3.2, 130), 'w2'));
  o.push(clip(box(0, 20, 120, 20), F(box(0, 20, 120, 20), 'w0'), Array.from({ length: 7 }, (_, i) => F(box(i * 20 - 5, 20, 10, 20), 'r0'))));
  // seat
  o.push(F(box(0, 106, 120, 24), 'w2')); for (let i = 0; i < 7; i++) o.push(F(box(i * 20 - 5, 106, 10, 24), 'r2')); o.push(clip(box(0, 117, 120, 12), F(box(0, 117, 120, 12), 'w0'), Array.from({ length: 7 }, (_, i) => F(box(i * 20 - 5, 117, 10, 12), 'r1'))));
  for (const s of [box(-2, 0, 11, 130), box(111, 0, 11, 130)]) o.push(...weave(s, s[0][0] - 2, 0, 16, 130), rim(s, 'y0', -2.6, 0));
  // the guest
  const tail = blob([92, 98], [100, 88], [102, 78], [96, 66], [98, 56], [106, 62], [110, 70], [115, 60], [120, 56], [121, 68], [116, 80], [113, 94], [104, 108]); o.push(F(tail, 'p0'), rim(tail, 'p1', -4, -2));
  const b = blob([20, 74], [26, 92], [36, 106], [58, 115], [84, 114], [104, 104], [106, 92], [96, 86], [84, 78], [74, 66], [66, 50], [60, 38], [46, 32], [30, 34], [20, 44], [17, 58]); o.push(F(b, 'p1'), rim(b, 'p0', -4, -6), rim(b, 'p2', 4, 1.5), soft(b, 'p0', (x, y) => clamp((x + y - 172) / 24) * .8));
  const be = blob([34, 84], [48, 76], [64, 80], [80, 92], [88, 102], [74, 108], [52, 106], [38, 98]); o.push(F(be, 'p2'));
  const mz = blob([20, 62], [27, 57], [36, 58], [45, 56], [53, 61], [52, 70], [44, 74], [36, 72], [27, 74], [20, 69]); o.push(F(mv(mz, .6, 2.4), 'p0'), F(mz, 'p2'), F(blob([30.5, 57], [36, 55], [41.5, 57], [36, 62.5]), 'p0'), F(line([[36, 62], [36, 66], [30, 68.5]], 2.6), 'p0'), F(line([[36, 66], [43, 68.5]], 2.6), 'p0'));
  const gl = [blob([18, 43, 1], [26, 42], [34, 43.5, 1], [33, 51], [27, 55], [20, 52]), blob([37, 43.5, 1], [46, 42], [55, 43, 1], [54, 51], [47, 55], [39, 52])]; for (const s of gl) o.push(F(s, 'g0'), rim(s, 'g1', 2, 4)); o.push(F(line([[17, 44], [36, 43.5], [59, 44]], 3.4), 'g0'));
  // the minibar
  const fl = blob([58, 84], [70, 78], [84, 72], [93, 70], [94, 76], [84, 84], [72, 92], [62, 94]); const gs = [[78, 52], [100, 52], [96, 80], [82, 80]];
  o.push(F(line([[88, 76], [93, 40], [103, 34]], 3.4), 'y1'), F(gs, 'g1'), clip(gs, F(box(76, 50, 8, 32), 'g2'), F(box(93, 50, 8, 32), 'g0'), F(box(76, 50, 26, 4), 'g2')), F(blob([70, 52, 1], [72, 44], [80, 40], [88, 44], [91, 51, 1], [80, 49]), 'y1'), F(blob([80, 40], [88, 44], [91, 51, 1], [80, 49, 1]), 'y0'));
  o.push(F(mv(fl, 1, 2.6), 'p0'), F(fl, 'p1'), rim(fl, 'p2', 1, 3));
  o.push(...weave(box(-2, -2, 124, 14), -2, 0, 126, 14), F(box(-2, 9, 124, 3.4), 'y0'), awning(-5, 12, 10, 13, 13));
  return o.join('');
});

const kite = () => { const A = [0, -40], B = [27, -9], C = [0, 40], D = [-27, -9], M = [0, -9], o = []; o.push(F([A, D, M], 'r1'), F([A, B, M], 'y1'), F([D, C, M], 'y1'), F([B, C, M], 'p1'));
  o.push(F([A, D, [-10, -9]], 'r2'), F([A, M, [9, -9]], 'y2'), F([D, C, [-15, -9]], 'y2'), F([B, C, [12, -9]], 'p0')); o.push(F(line([A, C], 3, 3, { smooth: false }), 'r0'), F(line([D, B], 3, 3, { smooth: false }), 'r0'), F([[0, -25], [11, -9], [0, 9], [-11, -9]], 'w0'), F([[0, -25], [0, 9], [-11, -9]], 'w2')); return o; };
const bow = (x, y, a, f, s = 1) => g(`translate(${x} ${y}) rotate(${a}) scale(${s})`, F(blob([0, 0, 1], [-8, -5.5, 1], [-9, 0], [-8, 5.5, 1]), f + 1), F(blob([0, 0, 1], [8, -5.5, 1], [9, 0], [8, 5.5, 1]), f + 0), F(ell(0, 0, 2.6), f + 2));

const puffs = (ps, f) => { const u = ps.map(([x, y, r]) => ell(x, y, r)); return [F(u.map(s => mv(s, 0, 0)), f + 2), ps.map(([x, y, r]) => F(ell(x + r * .16, y + r * .24, r * .86), f + 1)), ps.map(([x, y, r]) => F(ell(x + r * .3, y + r * .56, r * .62), f + 0))]; };
pic('08-front', 'Upward Trend', () => {
  const o = [bg('b1'), soft(box(0, 0, 120, 50), 'b0', (x, y) => clamp((26 - y - x * .1) / 14))];
  for (const [x, y, w] of [[22, 46, 52], [14, 22, 30], [106, 70, 40], [108, 16, 30]]) o.push(F(blob([x - w / 2, y + 2, 1], [x - w / 6, y - 3.8], [x + w / 2, y - 3, 1], [x + w / 6, y + 2.8]), 'b2'));
  o.push(puffs([[4, 116, 16], [30, 124, 15], [54, 128, 13], [78, 124, 15], [100, 114, 17], [118, 110, 15]], 'w'));
  o.push(F(line([[72, 42], [92, 76], [124, 96]], 3), 'r0'), F(line([[52, 76], [44, 84], [28, 80], [16, 70], [8, 82], [17, 96], [34, 98], [52, 104]], 3.2), 'r0'));
  o.push(g('translate(71 41) rotate(27) scale(1.08)', kite()));
  o.push(bow(37, 84, 14, 'p', 1.5), bow(11, 76, 70, 'y', 1.4), bow(20, 97, 6, 'r', 1.45), bow(53, 103, 24, 'p', 1.4));
  return o.join('');
});

pic('08-behind', 'Still Holding', () => {
  const o = [bg('b1')];
  // far below: coast
  const coast = k => curve([[-6, 80 + k], [14, 86 + k], [34, 97 + k * .9], [56, 95 + k * .9], [78, 103 + k], [100, 95 + k], [126, 101 + k]]), land = k => [...coast(k), [126, 134], [-6, 134]];
  o.push(soft(box(0, 0, 120, 60), 'b0', (x, y) => clamp((40 - y) / 22)), F(land(-13), 'b2'), F(land(-9), 'b1'), F(land(-5), 'w2'), F(land(0), 'y0'), F(land(3), 'y1'));
  const du = blob([-6, 121], [14, 116], [30, 123], [50, 121], [66, 126], [84, 121], [104, 123], [126, 116], [126, 134], [-6, 134]); o.push(F(du, 'g1'), rim(du, 'g2', 0, 3));
  for (const [x, y, r] of [[11, 103, 6.6], [29, 111, 6], [110, 109, 6.6]]) { const e = ell(x, y, r); o.push(F(ell(x + 2.4, y + 2.4, r), 'y0'), F(e, 'w1'), rim(e, 'w2', 2, 2)); const k = ell(x, y, r * .7); o.push(F(k, 'r1'), clip(k, [0, 1, 2].map(i => { const a = i * Math.PI * 2 / 3 - .5, b = a + Math.PI / 3; return F([[x, y], [x + 12 * Math.cos(a), y + 12 * Math.sin(a)], [x + 12 * Math.cos(b), y + 12 * Math.sin(b)]], 'r2'); }))); }
  o.push(cloud(13, 52, 1), cloud(107, 74, .9));
  // what is above, the line, and what is on it
  o.push(F(line([[30, 20], [38, 22], [45, 30], [40, 40]], 3), 'r0'), g('translate(-5 -3) rotate(-58) scale(1.12)', kite()));
  o.push(pinch({ x: 61, y: 74, s: 1, rot: 14, look: [0, 2.6], eyes: 'open', mouth: 'oh', iris: 'p', bow: null, visor: null, claws: [[-31, -24, 8, 1], [33, -6, 48, 1]] }), F(line([[32, 20], [38, 22], [43, 27]], 3), 'r0'));
  const v = blob([-21, -27, 1], [-19, -36], [-11, -42], [0, -44], [11, -42], [19, -36], [21, -27, 1], [11, -32.5], [0, -34], [-11, -32.5]); o.push(g('translate(92 24) rotate(28) scale(1.05) translate(0 36)', F(v, 'g1'), rim(v, 'g0', 0, -3), F(line([[-14, -37], [-8, -40]], 4), 'g2')));
  for (const [a, b, e, f] of [[78, 38, 86, 30], [101, 46, 107, 37]]) o.push(F(line([[a, b], [e, f]], 3), 'b2'));
  return o.join('');
});

// one dome, two careers
const dome = (x, y, rx, ry, a, b, n = 7) => Array.from({ length: n }, (_, i) => { const A = k => (-90 + k * 180 / n) * Math.PI / 180, e = k => Array.from({ length: 13 }, (_, j) => { const p = j / 12 * Math.PI / 2; return [x + rx * Math.sin(p) * Math.sin(A(k)), y - ry * Math.cos(p) + 5 * Math.sin(p) * Math.cos(A(k))]; }), L = e(i), R = e(i + 1), p = L[12], q = R[12], w = q[0] - p[0], s = [...L, ...curve([p, [p[0] + w * .25, p[1] * .7 + q[1] * .3 + 4], [p[0] + w * .75, p[1] * .3 + q[1] * .7 + 4], q]), ...R.reverse()], f = i % 2 ? b : a;
  return F(s, f + 1) + (i < 3 ? clip(s, F(ell(x - rx * .46, y - ry * .62, rx * .62, ry * .44, -38), f + 2)) : '') + (i >= n - 2 ? F(s, f + 0) : i === n - 3 ? soft(s, f + 0, (u, v) => clamp((u - x - rx * .25) / (rx * .25))) : ''); });

pic('09-front', 'Umbrella Fund', () => {
  const o = [bg('b2'), rays(60, 74, 18, 150, 'b1', .2, .5)];
  o.push(F(box(0, 74, 120, 14), 'b0'), F(wave(79, 1, 28, .2, 90), 'b1'), F(wave(85, 1.2, 50, .2, 92), 'b2'));
  const s = wave(91, 2.4, 120, .3); o.push(F(s, 'y1'), rim(s, 'y2', 0, 4), soft(s, 'y0', (x, y) => clamp((y - 108) / 40) * .6));
  o.push(F(blob([20, 112], [50, 106], [90, 104], [116, 108], [112, 117], [70, 124], [34, 122]), 'y0'));
  // towel
  const t = [[22, 108], [62, 101], [84, 116], [40, 126]]; o.push(F(mv(t, 1, 3), 'g0'), F(t, 'g1')); const L = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k]; for (const k of [.12, .42, .72]) o.push(F([L(t[0], t[1], k), L(t[0], t[1], k + .15), L(t[3], t[2], k + .15), L(t[3], t[2], k)], 'g2'));
  const ball = ell(101, 107, 12); o.push(F(ell(106, 117, 13, 4), 'y0'), F(ball, 'r1'), clip(ball, F(blob([101, 92], [92, 100], [90, 112], [97, 122], [100, 110]), 'w2'), F(blob([104, 92], [112, 98], [116, 108], [110, 122], [108, 108]), 'w0')), rim(ball, 'r0', -3, -3), F(ell(97, 100, 3), 'w2'));
  o.push(F(ell(60, 62, 50, 9), 'r0'), F(box(57.4, 50, 5.6, 66), 'y1'), F(box(60.6, 50, 2.6, 66), 'y0'), F(ell(60, 115, 8, 3), 'y0'));
  o.push(dome(60, 60, 55, 48, 'r', 'w'), F(ell(60, 10, 4.2), 'y1'), F(ell(61.6, 11, 2.4), 'y0'));
  return o.join('');
});

pic('09-behind', 'Hidden Charges', () => {
  const o = [bg('b0')];
  o.push(F([[30, -4], [90, -4], [150, 134], [-30, 134]], 'b1'), soft(box(0, 50, 120, 78), 'b0', (x, y) => clamp((y - 84) / 34)), F(ell(60, 46, 60, 52), 'b1'), soft(ell(60, 46, 62, 54), 'b2', (x, y) => clamp(1 - Math.abs(Math.hypot(x - 60, (y - 46) * 1.15) - 50) / 7) * .9));
  for (const [x, h, m] of [[6, 40, 1], [17, 26, -1], [113, 44, -1], [102, 26, 1]]) o.push(F(line([[x, 132], [x + 5 * m, 128 - h * .3], [x - 4 * m, 128 - h * .65], [x + 3 * m, 128 - h]], 8, 3), m > 0 ? 'g1' : 'g0'));
  // arms
  for (const [x, c, l, k] of [[22, 'p1', 40, 1], [98, 'p1', 42, -1], [34, 'p2', 58, -1], [86, 'p2', 56, 1]]) o.push(F(line([[x, 58], [x + 6 * k, 58 + l * .3], [x - 5 * k, 58 + l * .62], [x + 4 * k, 58 + l]], 6, 3), c));
  for (const [x, c, l, k, w] of [[47, 'r1', 62, 1, 9], [73, 'r0', 60, -1, 9], [60, 'w1', 70, 1, 10]]) { const s = line([[x, 56], [x + 7 * k, 56 + l * .22], [x - 6 * k, 56 + l * .5], [x + 6 * k, 56 + l * .78], [x, 56 + l]], [w, w * 1.1, w * .9, w * .7, 2.4]); o.push(F(s, c), rim(s, c[0] + (c[1] === '0' ? 1 : 0), -3, 0), c[1] === '1' ? rim(s, c[0] + 2, 2.6, 0) : ''); }
  o.push(F(ell(60, 56, 50, 9), 'p0'), dome(60, 54, 54, 46, 'r', 'w'));
  // the smaller investors
  for (const [x, y, m] of [[13, 80, 1], [105, 92, -1], [24, 110, 1]]) { const q = blob([-11, -5, 1], [-6, -1], [0, -6], [8, -3.5], [11, 0], [8, 3.8], [0, 6], [-6, 1.5], [-11, 5.5, 1]), z = size(mv(m > 0 ? q : flip(q, 0), x, y), 1.25, 1.25, x, y); o.push(F(z, 'y1'), rim(z, 'y0', 0, -3), rim(z, 'y2', 0, 3)); }
  return o.join('');
});
