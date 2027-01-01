// The how-to: a small picture gets rubbed away, its sand waits on the counter, and buckets collect it. demo(box, sand, onStep) -> stop()
import { WORLDS, GW } from './data.js';
import { loadPics, unpack } from './pics.js';
import { scene } from './standin.js';
import { Belt } from './belt.js';

export function demo(box, sand, onStep) {
  const W = 120, H = 84, FLOOR = H + 9, S = 2, cv = box.querySelector('canvas.art'), fly = box.querySelector('canvas.fly'), hand = box.querySelector('.hand'), root = box.querySelector('.mini'), pal = WORLDS[0].sand, rgb = pal.map(s => s.map(h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16))));
  const bw = box.clientWidth, k = bw / W, dpr = Math.min(devicePixelRatio || 1, 2), belt = new Belt(root, sand), g = cv.getContext('2d'), f = fly.getContext('2d'), bh = bw * .2, tall = FLOOR * k + bh * 1.5; let live = true, raf = 0, t = 0, last = 0, step = -1, lit = 0, id = 0, grains, pic, im, game, from, heap;
  cv.width = W * S; cv.height = H * S; box.style.height = tall + 'px'; root.style.top = H * k + 'px'; fly.width = bw * dpr; fly.height = tall * dpr; const at = { x0: 0, k: bw / GW, end: 6, y: (FLOOR - H) * k + bh * .96, bh, rail: bh * .36, F: [0, 0], D: [0, 0], tilt: 0, small: 1, show: 0 };
  // front: a sun over the evening sea; behind it: the management
  const front = (x, y) => y > 50 + Math.sin(x / 10) * 3 ? [3, Math.sin(y / 2.6 + Math.sin(x / 8) * 2) > .55 ? 2 : y > 74 ? 0 : 1] : Math.hypot(x - 78, y - 26) < 15 ? [0, x - 78 + y - 26 < -8 ? 2 : 1] : [1, y < 12 + Math.sin(x / 9) * 3 ? 0 : 1];
  let boss; const behind = (x, y) => { const q = boss[(y * 2 + 22) * GW + x * 2] - 1; return [q / 3 | 0, q % 3, lit ? 1 : .36]; };
  const dot = (x, y, [c, tone, dim = 1]) => { for (let j = 0; j < S; j++) for (let i = 0; i < S; i++) { const o = ((y * S + j) * W * S + x * S + i) * 4, n = (.84 + Math.random() * .24) * dim, q = rgb[c][tone]; im.data[o] = q[0] * n; im.data[o + 1] = q[1] * n; im.data[o + 2] = q[2] * n; im.data[o + 3] = 255; } };
  function fill() {
    t = lit = 0; grains = []; from = null; heap = new Float32Array(W); im = g.createImageData(W * S, H * S); pic = Array.from({ length: W * H }, (_, i) => front(i % W, i / W | 0)); pic.forEach((q, i) => dot(i % W, i / W | 0, q)); g.putImageData(im, 0, 0); const n = c => pic.filter(q => q[0] === c).length * .985 | 0;
    game = { level: { world: 0 }, belt: [[4, n(3), 190], [2, n(1), 110], [1, n(0), 30], [3, 9999, -50]].map(([color, need, x]) => ({ id: ++id, color, need, have: 0, x })), next: [] }; belt.layout(at); belt.set(game);
  }
  const drop = (i, j) => { const q = pic[j * W + i]; if (!q) return; pic[j * W + i] = 0; dot(i, j, behind(i, j)); grains.push({ x: i, y: j, v: Math.random() * .6, c: q[0], tone: q[1], s: Math.random() }); };
  const wipe = (x, y) => { const R = 12; for (let j = Math.max(0, y - R | 0); j < Math.min(H, y + R); j++) for (let i = Math.max(0, x - R | 0); i < Math.min(W, x + R); i++) if (Math.hypot(i - x, j - y) < R - Math.random() * 3) drop(i, j); };
  const PATH = [8, 76, 112, 74, 110, 58, 8, 56, 8, 40, 112, 40, 112, 24, 8, 22, 8, 8, 112, 8], START = .7, STOP = 5; // where the finger goes
  const along = a => { const n = PATH.length / 2 - 1, i = Math.min(n - 1, a * n | 0), b = a * n - i; return [PATH[i * 2] + (PATH[i * 2 + 2] - PATH[i * 2]) * b, PATH[i * 2 + 1] + (PATH[i * 2 + 3] - PATH[i * 2 + 1]) * b]; };
  function frame(now) {
    if (!live) return; raf = requestAnimationFrame(frame); const dt = Math.min(.05, (now - last) / 1000 || 0); last = now; t += dt; let pos = null;
    if (t >= START && t <= STOP) { pos = along((t - START) / (STOP - START)); const o = from || pos, m = Math.ceil(Math.hypot(pos[0] - o[0], pos[1] - o[1]) / 4) || 1; for (let i = 1; i <= m; i++) wipe(o[0] + (pos[0] - o[0]) * i / m, o[1] + (pos[1] - o[1]) * i / m); g.putImageData(im, 0, 0); from = pos; } else if (t < START && t > .2) pos = [PATH[0], PATH[1] + 24 * (START - t)];
    if (t > STOP && !lit) { for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) drop(i, j); lit = 1; for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) dot(i, j, behind(i, j)); g.putImageData(im, 0, 0); box.classList.remove('lit'); void box.offsetWidth; box.classList.add('lit'); }
    hand.style.opacity = pos ? 1 : 0; if (pos) hand.style.transform = `translate(${pos[0] * k}px,${pos[1] * k}px)`;
    for (const b of game.belt) { b.x += 78 * dt; if (b.x > 282) b.x -= 332; } f.setTransform(dpr * k, 0, 0, dpr * k, 0, 0); f.clearRect(0, 0, W, tall / k); let n = 0; const mouth = (at.y - bh * .8) / k + H; heap.fill(0);
    for (const o of grains) { // falling, waiting on the counter, or on the way into a bucket
      if (o.b) { o.v += 210 * dt; o.y += o.v * dt; o.x += 39 * dt; if (o.y > mouth) { o.b.have = Math.min(o.b.need, o.b.have + 1); continue; } }
      else { const i = Math.max(0, Math.min(W - 1, o.x | 0)), low = FLOOR - Math.min(8, heap[i] * .16); o.v += 210 * dt; o.y += o.v * dt; if (o.y >= low) { heap[i]++; o.y = low; o.v = 0; const b = Math.random() < dt * 14 && game.belt.find(b => b.color === o.c + 1 && b.have < b.need && Math.abs(b.x / 2 - o.x) < 9); if (b) o.b = b; } }
      grains[n++] = o; f.fillStyle = pal[o.c][o.tone]; f.fillRect(o.x, o.y, 1.15, 1.15);
    }
    grains.length = n; belt.hud(game); const s = t < 1.8 ? 0 : t < STOP + .5 ? 1 : 2; if (s !== step) onStep(step = s); if (t > 11 || (lit && !n && t > 8)) fill();
  }
  Promise.all([belt.ready, loadPics('beach').then(j => unpack(j['03-front'].rle)).catch(() => scene('boss'))]).then(([, p]) => { if (!live) return; boss = p; fill(); raf = requestAnimationFrame(frame); });
  return () => { live = false; cancelAnimationFrame(raf); };
}
