// Who and what turns up more than once in the desert
import { p, l, o, b, g, clip, sm, poly, ell, shade, ball, tube, range } from './lib.mjs';
// camel, looks right, feet at y 58, about 66 wide. fat = leg thickness
export const camel = (f, { cloth, load, fat = 4.6, step = 0, eye = true } = {}) => {
  const body = sm([[2, 30], [4, 21], [10, 13], [15.5, 6.5], [21, 13], [25, 18], [29, 13], [34, 6.5], [39, 14], [43, 22], [47, 23], [50, 17], [51, 8], [53, 2], [58, 1.5], [65, 7], [66.5, 11], [63, 14], [58, 14], [57, 22], [54, 32], [47, 37.5], [38, 38], [27, 36], [16, 38], [6, 38]]);
  const leg = (x, k, c) => { const d = sm([[x, 31], [x + k * .4 + .8, 43], [x + k, 56]], false); return l(d, c, fat) + o(x + k + 1, 56.6, fat * .78, c, fat * .42); };
  return [leg(14, 4 + step, f + 0), leg(39, -4 - step, f + 0), l(sm([[3, 26], [-2, 32], [-2, 38]], false), f + 0, 3), leg(8, -3 - step, f + 1), leg(46, 3 + step, f + 1), shade(body, f, [-1.5, -3.2], [1, 3]), shade(sm([[53, 4.5, 1], [49, 4.6], [45.6, 2], [49, .4], [54, 2.2, 1]]), f, [0, -1.2], [0, 1]),
    eye ? l('M57,6.5L60,7', f + 0, 1.8) : '', l('M62,11.5L66,11.2', f + 0, 1.3),
    cloth ? clip(body, p(sm([[20, 8, 1], [30, 8, 1], [33, 20], [34, 31, 1], [25, 34], [16, 31, 1], [17, 20]]), cloth + 1), p(sm([[19, 8, 1], [22, 8, 1], [20, 20], [20, 33, 1], [16, 31, 1], [16, 20]]), cloth + 2), p(sm([[29, 8, 1], [33, 8, 1], [34, 20], [34, 31, 1], [30, 33, 1], [30, 20]]), cloth + 0)) : '',
    load ? shade(sm([[19, 16], [17, 8], [21, 1], [29, 1], [33, 8], [31, 16], [25, 18]]), load, [-2, -2], [2, 2]) + l('M22,-1L19,-5M25,-1L25,-5M28,-1L31,-5', load + 1, 3) + l('M21,1L29,1', load + 0, 2) : ''];
};
// the bank tent, 44 wide, 36 high, stands on 0,0
export const tent = (flag = 'p', door = 'p0') => { const e = [-22, -14, -5, 5, 14, 22], w = [-19, -12, -4.5, 4.5, 12, 19], c = ['r2', 'w2', 'r1', 'w1', 'r0'], d = ['w1', 'r1', 'w1', 'r0', 'w0'];
  return [range(5, i => p(poly([[w[i], -17], [w[i + 1] + .3, -17], [w[i + 1] * 1.08 + .3, 0], [w[i] * 1.08, 0]]), d[i])), p(sm([[0, -15, 1], [7, 0, 1], [-7, 0, 1]]), door), range(5, i => p(sm([[0, -37, 1], [e[i] * .45, -25], [e[i], -16, 1], [(e[i] + e[i + 1]) / 2, -11.5], [e[i + 1], -16, 1], [e[i + 1] * .45, -25]]), c[i])),
    l('M0,-36V-48', 'w0', 2.4, 'butt'), p(poly([[0, -49], [14, -45.5], [0, -41]]), flag + 1), p(poly([[0, -45.3], [14, -45.5], [0, -41]]), flag + 0)]; };
// saguaro: trunk from y1 up to y0, arms [side, y where it leaves, reach, top]
export const cactus = (x, y1, y0, w, arms = [], { side = -1, bud } = {}) => [arms.map(([s, y, r, t, k = .68]) => tube(`M${x},${y}H${x + s * (r - 5)}Q${x + s * r},${y} ${x + s * r},${y - 6}V${t}`, 'g', w * k, side) + (bud ? o(x + s * r, t - w * k * .48, 3, bud) : '')),
  tube(`M${x},${y1}V${y0}`, 'g', w, side), l(`M${x + w * .14},${y0 + w * .3}V${y1}`, 'g0', Math.max(1.3, w * .09), 'butt'), bud ? ball(x, y0 - w * .48, 4, bud) : ''];
// palm leaf from 0,0 to tip
export const leaf = (x, y, tx, ty, up, c, c2, fat = 7) => { const mx = (x + tx) / 2, my = (y + ty) / 2 - up; return p(`M${x},${y}Q${mx},${my - fat * .6} ${tx},${ty}Q${mx},${my + fat} ${x},${y}Z`, c) + (c2 ? p(`M${x},${y}Q${mx},${my - fat * .6} ${tx},${ty}Q${mx},${my + fat * .15} ${x},${y}Z`, c2) : ''); };
