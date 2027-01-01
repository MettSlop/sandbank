// Little drawing kit for the sand pictures. Colours are written 'r0' (red, dark) .. 'w2' (white, light).
import fs from 'fs'; import { WORLDS } from '../../../src/data.js';
const SAND = WORLDS.find(w => w.id === 'desert').sand, F = 'rytpgw'; let uid = 0;
export const col = c => SAND[F.indexOf(c[0])][+c[1]];
export const p = (d, c) => `<path d="${d}" fill="${col(c)}"/>`;
export const l = (d, c, w = 3, cap = 'round') => `<path d="${d}" fill="none" stroke="${col(c)}" stroke-width="${w}" stroke-linecap="${cap}" stroke-linejoin="round"/>`;
export const o = (x, y, r, c, ry = r, rot = 0) => `<ellipse cx="${x}" cy="${y}" rx="${r}" ry="${ry}" fill="${col(c)}"${rot ? ` transform="rotate(${rot} ${x} ${y})"` : ''}/>`;
export const b = (x, y, w, h, c, r = 0) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${col(c)}"/>`;
export const g = (t, ...k) => `<g transform="${t}">${k.flat(9).join('')}</g>`;
export const clip = (d, ...k) => { const i = 'c' + ++uid; return `<clipPath id="${i}"><path d="${d}"/></clipPath><g clip-path="url(#${i})">${k.flat(9).join('')}</g>`; };
const f1 = n => +n.toFixed(2);
// smooth line through points; [x, y, 1] is a sharp corner
export const sm = (q, closed = true) => {
  const n = q.length, at = i => closed ? q[(i + n) % n] : q[Math.max(0, Math.min(n - 1, i))], tan = i => { const c = at(i); if (c[2]) return [0, 0]; const a = at(i - 1), z = at(i + 1); return [(z[0] - a[0]) / 6, (z[1] - a[1]) / 6]; };
  let s = `M${f1(q[0][0])},${f1(q[0][1])}`;
  for (let i = 0; i < (closed ? n : n - 1); i++) { const a = at(i), z = at(i + 1), u = tan(i), v = tan(i + 1); s += `C${f1(a[0] + u[0])},${f1(a[1] + u[1])} ${f1(z[0] - v[0])},${f1(z[1] - v[1])} ${f1(z[0])},${f1(z[1])}`; }
  return s + (closed ? 'Z' : '');
};
export const poly = q => 'M' + q.map(a => a.slice(0, 2).map(f1).join(',')).join('L') + 'Z';
export const ell = (x, y, r, ry = r) => `M${x - r},${y}a${r},${ry} 0 1 0 ${2 * r},0a${r},${ry} 0 1 0 ${-2 * r},0Z`;
// a solid thing: shadow on one side, light on the other. s = where the body shifts away from the shadow, h = away from the light
export const shade = (d, f, s = [-3, -3], h = [3, 3]) => p(d, f + 0) + clip(d, g(`translate(${s})`, p(d, f + 2)), g(`translate(${s})`, clip(d, g(`translate(${h[0] - s[0]} ${h[1] - s[1]})`, p(d, f + 1)))));
export const ball = (x, y, r, f, ry = r, k = .22) => shade(ell(x, y, r, ry), f, [-r * k, -ry * k], [r * k, ry * k]);
// a round rod along a line, lit from side (-1 left, 1 right)
export const tube = (d, f, w, side = -1) => l(d, f + 0, w) + g(`translate(${side * w * .11} ${-w * .07})`, l(d, f + 1, w * .74)) + g(`translate(${side * w * .22} ${-w * .12})`, l(d, f + 2, w * .26));
// left side, sharp peak, right side, and the spine that parts light from shadow
export const dune = (left, peak, right, spine, lit, dark, bot = 132) => { const P = [peak[0], peak[1], 1], e = right[right.length - 1], a = left[0];
  return p(sm([[a[0], bot, 1], [a[0], a[1], 1], ...left.slice(1), P, ...right.slice(0, -1), [e[0], e[1], 1], [e[0], bot, 1]]), lit) + p(sm([P, ...right.slice(0, -1), [e[0], e[1], 1], [e[0], bot, 1], [spine[spine.length - 1][0], bot, 1], ...spine.slice().reverse()]), dark); };
// wind ripple, pointed at both ends
export const rip = (x, y, w, c, k = 3, t = 3) => p(`M${x},${y}Q${x + w / 2},${y - k - t} ${x + w},${y}Q${x + w / 2},${y - k + t} ${x},${y}Z`, c);
export const star = (x, y, r, c, k = .3) => p(poly([...Array(8)].map((_, i) => { const a = i * Math.PI / 4, q = i % 2 ? r * k * 1.15 : r; return [x + Math.sin(a) * q, y - Math.cos(a) * q]; })), c);
export const rays = (x, y, n, cs, R = 190, from = 0) => [...Array(n)].map((_, i) => { const a = from + i / n * 2 * Math.PI, z = from + (i + 1.02) / n * 2 * Math.PI; return p(poly([[x, y], [x + Math.cos(a) * R, y + Math.sin(a) * R], [x + Math.cos(z) * R, y + Math.sin(z) * R]]), cs[i % cs.length]); }).join('');
export const range = (n, fn) => [...Array(n)].map((_, i) => fn(i)).join('');
export const save = (name, title, ...k) => fs.writeFileSync(new URL(name + '.svg', import.meta.url), `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 128" shape-rendering="crispEdges"><title>${title}</title>\n${k.flat(9).join('\n')}\n</svg>\n`);
