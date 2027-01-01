import fs from 'fs';
// Shapes are arrays of points, so they can be moved, turned and used for their own shading.
const S = { r: ['#c23a2b', '#f2644b', '#ff9a7c'], y: ['#c98a12', '#ffc63a', '#ffe58a'], b: ['#12788a', '#27b5c4', '#8be6ea'], p: ['#5a3aa6', '#8d63e0', '#c3a4ff'], g: ['#3d8a2e', '#74c84a', '#bdf08a'], w: ['#c9bda6', '#f5ecd8', '#ffffff'] };
export const col = c => S[c[0]][+c[1]];
const n = v => +v.toFixed(1), T = Math.PI * 2;
export const d = s => 'M' + s.map(q => n(q[0]) + ' ' + n(q[1])).join('L') + 'Z';
// --- shapes
export const ell = (x, y, rx, ry = rx, rot = 0, N = 64) => { const a = rot * Math.PI / 180, c = Math.cos(a), s = Math.sin(a); return Array.from({ length: N }, (_, i) => { const t = i / N * T, u = Math.cos(t) * rx, v = Math.sin(t) * ry; return [x + u * c - v * s, y + u * s + v * c]; }); };
export const box = (x, y, w, h, r = 0) => r ? [[x + r, y, 0], [x + w - r, y, 270], [x + w, y + h - r, 0]] && [[x + w - r, y + r, -90], [x + w - r, y + h - r, 0], [x + r, y + h - r, 90], [x + r, y + r, 180]].flatMap(([cx, cy, a]) => [0, 1, 2, 3, 4].map(i => { const t = (a + i * 22.5) * Math.PI / 180; return [cx + r * Math.cos(t), cy + r * Math.sin(t)]; })) : [[x, y], [x + w, y], [x + w, y + h], [x, y + h]];
export const curve = (pts, closed = false, N = 9) => { // smooth through the points; a third value of 1 makes a corner
  const m = pts.length, at = i => closed ? pts[(i + m) % m] : pts[Math.max(0, Math.min(m - 1, i))], out = [];
  for (let i = 0; i < (closed ? m : m - 1); i++) { const a = at(i), b = at(i + 1), a0 = at(i - 1), b1 = at(i + 2), ta = a[2] ? [0, 0] : [(b[0] - a0[0]) / 2, (b[1] - a0[1]) / 2], tb = b[2] ? [0, 0] : [(b1[0] - a[0]) / 2, (b1[1] - a[1]) / 2];
    for (let k = 0; k < N; k++) { const t = k / N, t2 = t * t, t3 = t2 * t; out.push([0, 1].map(j => (2 * t3 - 3 * t2 + 1) * a[j] + (t3 - 2 * t2 + t) * ta[j] + (3 * t2 - 2 * t3) * b[j] + (t3 - t2) * tb[j])); } }
  if (!closed) out.push(pts[m - 1].slice(0, 2)); return out; };
export const blob = (...pts) => curve(pts, true);
export const line = (pts, w0, w1 = w0, { smooth = true, cap = true } = {}) => { const c = smooth ? curve(pts) : pts, L = [], R = [], m = c.length - 1, w = i => Array.isArray(w0) ? w0[Math.round(i / m * (w0.length - 1))] : w0 + (w1 - w0) * i / m;
  c.forEach((q, i) => { const a = c[Math.max(0, i - 1)], b = c[Math.min(m, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, nx = -(b[1] - a[1]) / l, ny = (b[0] - a[0]) / l, h = w(i) / 2; L.push([q[0] + nx * h, q[1] + ny * h]); R.unshift([q[0] - nx * h, q[1] - ny * h]); });
  const C = (i, o) => { const a = c[o ? m - 1 : 1], q = c[i], t = Math.atan2(q[1] - a[1], q[0] - a[0]), h = w(i) / 2; return cap ? [-60, -30, 0, 30, 60].map(g => [q[0] + h * Math.cos(t - g * Math.PI / 180), q[1] + h * Math.sin(t - g * Math.PI / 180)]) : []; };
  return [...L, ...C(m, 1), ...R, ...C(0, 0)]; };
export const mv = (s, x, y) => s.map(q => [q[0] + x, q[1] + y]);
export const turn = (s, deg, x, y) => { const a = deg * Math.PI / 180, c = Math.cos(a), k = Math.sin(a); return s.map(q => [x + (q[0] - x) * c - (q[1] - y) * k, y + (q[0] - x) * k + (q[1] - y) * c]); };
export const size = (s, kx, ky, x, y) => s.map(q => [x + (q[0] - x) * kx, y + (q[1] - y) * ky]);
export const flip = (s, x = 60) => s.map(q => [2 * x - q[0], q[1]]);
// wavy band from y (left to right) down to the bottom
export const wave = (y, amp, len, ph = 0, to = 130, tilt = 0) => { const t = []; for (let x = -4; x <= 124; x += 2) t.push([x, y + amp * Math.sin((x / len + ph) * T) + tilt * (x - 60) / 60]); return [...t, [124, to], [-4, to]]; };
// --- drawing
export const F = (s, c) => `<path d="${Array.isArray(s[0][0]) ? s.map(d).join('') : d(s)}" fill="${col(c)}"/>`;
let id = 0; export const reset = () => { id = 0; };
export const clip = (s, ...k) => { const i = 'c' + id++; return `<clipPath id="${i}"><path d="${d(s)}"/></clipPath><g clip-path="url(#${i})">${k.flat(9).join('')}</g>`; };
export const rim = (s, c, x, y, k = 1) => { const b = s.reduce((a, q) => [a[0] + q[0] / s.length, a[1] + q[1] / s.length], [0, 0]), o = mv(k === 1 ? s : size(s, k, k, b[0], b[1]), x, y); return clip(s, `<path fill-rule="evenodd" d="M-300 -300H400V400H-300Z${d(o)}" fill="${col(c)}"/>`); }; // what a moved copy leaves uncovered
export const lit = (s, f, x = -3, y = -3, h = 0) => F(s, f + 1) + rim(s, f + 0, x, y) + (h ? rim(s, f + 2, -x * h, -y * h) : ''); // light from the top left
export const g = (t, ...k) => `<g transform="${t}">${k.flat(9).join('')}</g>`;
const inside = (s, x, y) => { let r = false; for (let i = 0, j = s.length - 1; i < s.length; j = i++) { const [a, b] = s[i], [e, f] = s[j]; if ((b > y) !== (f > y) && x < (e - a) * (y - b) / (f - b) + a) r = !r; } return r; };
const rnd = (x, y) => { const v = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return v - Math.floor(v); };
const h = v => String(+v.toFixed(1)).replace(/^(-?)0\./, '$1.');
export const soft = (s, c, fn) => { let o = '', px = 0, py = 0; const X = s.map(q => q[0]), Y = s.map(q => q[1]), a = Math.max(0, Math.floor(Math.min(...X) * 2)), b = Math.min(239, Math.max(...X) * 2), y1 = Math.min(255, Math.max(...Y) * 2), on = (x, y) => { const u = x / 2 + .25, v = y / 2 + .25; return rnd(x, y) < fn(u, v) && inside(s, u, v); }; // sprinkle single grains: fn = share of them
  for (let y = Math.max(0, Math.floor(Math.min(...Y) * 2)); y <= y1; y++) for (let x = a; x <= b; x++) { let n = 0; while (x + n <= b && on(x + n, y)) n++; if (n) { o += `m${h(x / 2 - px)} ${h(y / 2 - py)}h${h(n / 2)}v.5h${h(-n / 2)}z`; px = x / 2; py = y / 2; x += n; } } return o ? `<path d="${o.replace(/^m/, 'M')}" fill="${col(c)}"/>` : ''; };
export const rays = (x, y, N, R, c, off = 0, share = .5, r0 = 0) => F(Array.from({ length: N }, (_, i) => { const a = (i + off) / N * T, b = a + share / N * T; return r0 ? [[x + r0 * Math.cos(a), y + r0 * Math.sin(a)], [x + R * Math.cos(a), y + R * Math.sin(a)], [x + R * Math.cos(b), y + R * Math.sin(b)], [x + r0 * Math.cos(b), y + r0 * Math.sin(b)]] : [[x, y], [x + R * Math.cos(a), y + R * Math.sin(a)], [x + R * Math.cos(b), y + R * Math.sin(b)]]; }), c);
export const all = box(0, 0, 120, 128), bg = c => F(box(-1, -1, 122, 130), c);
export const pics = {}; export const pic = (name, title, f) => { pics[name] = [title, f]; };
export const save = (only) => { for (const [k, [t, f]] of Object.entries(pics)) { if (only && !only.includes(k)) continue; reset(); fs.writeFileSync(`/home/user/sandbank/tools/pics/beach/${k}.svg`, `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 128">\n<title>${t}</title>\n${f().replace(/(<g|<path)/g, '\n$1')}\n</svg>\n`.replace(/\n\n/g, '\n')); } };

// --- things that turn up more than once
export const gull = (x, y, s, c) => F(size(mv(blob([-12, -2, 1], [-6, -7], [0, -1], [6, -7], [12, -2, 1], [6, -3.5], [0, 4], [-6, -3.5]), x, y), s, s, x, y), c);
export const cloud = (x, y, s = 1, f = 'w') => { const c = size(mv(blob([-22, 6, 1], [-20, 0], [-14, -1], [-10, -9], [0, -11], [7, -5], [14, -6], [19, 0], [24, 6, 1]), x, y), s, s, x, y); return F(c, f + 1) + rim(c, f + 0, 0, -3.5 * s) + rim(c, f + 2, 3 * s, 3.5 * s); };
export const clawShape = () => blob([-3.5, 2], [-9.5, -4], [-12.5, -13], [-11, -22], [-5, -29], [4, -31, 1], [-.5, -26], [-2.5, -20], [-.5, -14.5, 1], [3.5, -18], [8.5, -25, 1], [12, -18], [11.5, -9], [8, -3], [3.5, 2]);
export const claw = (x, y, rot = 0, s = 1, mir = 1, cuff = 'w') => { const c = clawShape(); return g(`translate(${x} ${y}) rotate(${rot}) scale(${s * mir} ${s})`, F(c, 'r1'), rim(c, 'r0', -2.6, -1.6), rim(c, 'r2', 2.6, 1.4), cuff ? [F(box(-5.5, -.5, 11, 5.5, 1.5), cuff + 1), F(box(1, -.5, 4.5, 5.5, 1.5), cuff + 0)] : ''); };
// Pinch, about 64 wide at s = 1, body centre at x, y
export const pinch = ({ x, y, s = 1, rot = 0, look = [0, 0], eyes = 'open', mouth = 'smile', claws = [[-30, -12, -12, 1], [30, -12, 12, 1]], legs = true, visor = 'g', bow = 'p', iris = 'p', arms = true, visorAt = null, lid = 'r' }) => {
  const body = blob([-25, 1], [-21, -11], [-10, -18], [0, -19.5], [10, -18], [21, -11], [25, 1], [19, 12], [8, 17.5], [0, 18.5], [-8, 17.5], [-19, 12]), o = [];
  if (legs) for (const m of [1, -1]) for (const [a, b, e, f] of [[22, 3, 37, 21], [19, 8, 31, 26], [14, 12, 23, 29]]) o.push(F(line([[a * m, b], [(e + 1) * m, (b + f) / 2 - 3], [e * m, f]], 5.4, 2.6), m > 0 ? 'r0' : 'r1'));
  if (arms) for (const [cx, cy] of claws) { const m = Math.sign(cx); o.push(F(line([[19 * m, -4], [(Math.abs(cx) + 20) / 2 * m + m * 3, cy / 2 + 2], [cx, cy + 3]], 7.5), m > 0 ? 'r0' : 'r1')); }
  o.push(F(line([[-8, -14], [-9, -24]], 7), 'r1'), F(line([[8, -14], [9, -24]], 7), 'r0'));
  o.push(F(body, 'r1'), rim(body, 'r0', -3.5, -4), clip(body, F(ell(-10, -9, 8, 4, -28), 'r2')), clip(body, F(blob([-30, 6], [-14, 10], [0, 11], [14, 10], [30, 6], [30, 30], [-30, 30]), 'w1'), F(blob([8, 11], [18, 9], [30, 5], [30, 30], [0, 30], [2, 17]), 'w0')));
  if (mouth === 'smile') o.push(F(blob([-10, -3, 1], [0, 0], [10, -3, 1], [7, 4.5], [0, 7], [-7, 4.5]), 'r0'), clip(blob([-10, -3, 1], [0, 0], [10, -3, 1], [7, 4.5], [0, 7], [-7, 4.5]), F(ell(0, 7, 5, 3), 'r2')));
  if (mouth === 'oh') o.push(F(ell(0, 1, 5, 5.5), 'r0'), F(ell(0, 4, 3, 2), 'r2')); if (mouth === 'sleep') o.push(F(ell(3, 2, 3.5, 3), 'r0'));
  if (bow) { const b = [[0, 12, 1], [-9, 7, 1], [-10, 13], [-9, 18.5, 1], [0, 14, 1], [9, 18.5, 1], [10, 13], [9, 7, 1]]; o.push(F(curve(b, true), bow + 1), clip(curve(b, true), F(box(-12, 13.5, 24, 8), bow + 0)), F(ell(0, 12.8, 2.8), bow + 0)); }
  for (const m of [-1, 1]) { const ex = 9.6 * m, ey = -26, e = ell(ex, ey, 9.6);
    if (eyes === 'closed') { o.push(F(e, 'r1'), rim(e, 'r0', -2, -2), F(line([[ex - 5.6, ey + 1.5], [ex, ey + 5], [ex + 5.6, ey + 1.5]], 2.9), 'p0')); continue; }
    o.push(F(ell(ex, ey, 10.4), m > 0 ? lid + 0 : lid + 1), F(ell(ex, ey, 8.6), 'w2'), clip(ell(ex, ey, 8.6), F(ell(ex + 3, ey + 4, 9), 'w1')), F(ell(ex + look[0], ey + look[1], 5.9), iris + 0), F(ell(ex + look[0] - 1.9, ey + look[1] - 2, 2.5), 'w2')); }
  if (visor) { const v = blob([-21, -27, 1], [-19, -36], [-11, -42], [0, -44], [11, -42], [19, -36], [21, -27, 1], [11, -32.5], [0, -34], [-11, -32.5]); o.push(g(visorAt || '', F(v, visor + 1), rim(v, visor + 0, 0, -3), clip(v, F(line([[-15, -37], [-9, -40.5]], 4), visor + 2), F(line([[-3, -42], [-2, -42]], 3.5), visor + 2)))); }
  for (const [cx, cy, r, k = 1] of claws) o.push(claw(cx, cy, r, k, cx < 0 ? 1 : -1));
  return g(`translate(${x} ${y}) rotate(${rot}) scale(${s})`, o); };
