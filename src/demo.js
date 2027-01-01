// The how-to: a small sand picture that gets rubbed away, over and over. demo(box, sand, onStep) -> stop()
import { WORLDS, GW } from './data.js';
import { loadPics, unpack } from './pics.js';
import { scene } from './standin.js';
import { Docks } from './docks.js';

export function demo(box, sand, onStep) {
  const W = 120, H = 88, S = 2, cv = box.querySelector('canvas.art'), fly = box.querySelector('canvas.fly'), hand = box.querySelector('.hand'), root = box.querySelector('.mini'), pal = WORLDS[0].sand, rgb = pal.map(s => s.map(h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16))));
  const bw = box.clientWidth, k = bw / W, dpr = Math.min(devicePixelRatio || 1, 2), docks = new Docks(root, sand), g = cv.getContext('2d'), f = fly.getContext('2d'); let live = true, raf = 0, t = 0, last = 0, step = -1, grains, pic, im, game, seen = 0, from;
  const tall = bw * 1.32; cv.width = W * S; cv.height = H * S; box.style.height = tall + 'px'; fly.width = bw * dpr; fly.height = tall * dpr; const at = { left: 0, top: tall - bw * .5, width: bw, height: bw * .5 };
  // front: a sun over the evening sea; behind it: the management
  const front = (x, y) => y > 52 + Math.sin(x / 10) * 3 ? [3, Math.sin(y / 2.6 + Math.sin(x / 8) * 2) > .55 ? 2 : y > 76 ? 0 : 1] : Math.hypot(x - 78, y - 26) < 14 ? [0, x - 78 + y - 26 < -8 ? 2 : 1] : [1, y < 12 + Math.sin(x / 9) * 3 ? 0 : 1];
  let boss; const behind = (x, y) => { const q = boss[(y * 2 + 22) * GW + x * 2] - 1; return [q / 3 | 0, q % 3]; };
  const dot = (x, y, [c, tone]) => { for (let j = 0; j < S; j++) for (let i = 0; i < S; i++) { const o = ((y * S + j) * W * S + x * S + i) * 4, n = .84 + Math.random() * .24, q = rgb[c][tone]; im.data[o] = q[0] * n; im.data[o + 1] = q[1] * n; im.data[o + 2] = q[2] * n; im.data[o + 3] = 255; } };
  function fill() {
    t = 0; grains = []; from = null; im = g.createImageData(W * S, H * S); pic = Array.from({ length: W * H }, (_, i) => front(i % W, i / W | 0)); pic.forEach((q, i) => dot(i % W, i / W | 0, q)); g.putImageData(im, 0, 0); const n = c => pic.filter(q => q && q[0] === c).length * .86 | 0;
    game = { level: { world: 0 }, docks: [{ color: 4, need: n(3), have: 0, queue: [{ color: 1, need: n(0) }, { color: 3, need: 900 }] }, { color: 2, need: n(1), have: 0, queue: [{ color: 3, need: 2000 }, { color: 1, need: 900 }] }] }; docks.layout(at); docks.set(game); docks.layout(at);
  }
  const wipe = (x, y, c) => { const R = 11; for (let j = Math.max(0, y - R | 0); j < Math.min(H, y + R); j++) for (let i = Math.max(0, x - R | 0); i < Math.min(W, x + R); i++) { const q = pic[j * W + i]; if (!q || q[0] !== c || Math.hypot(i - x, j - y) > R - Math.random() * 3) continue; pic[j * W + i] = 0; dot(i, j, behind(i, j)); grains.push({ x: i, y: j, v: Math.random() * .6, c, tone: q[1], s: Math.random() }); } };
  // where the finger is: to and fro over one colour, then the next
  const ROUTE = [[3, .7, 2.5, [8, 60, 112, 60, 112, 72, 8, 72, 8, 83, 114, 83]], [1, 2.9, 5, [112, 8, 8, 8, 8, 24, 112, 24, 112, 42, 8, 44]], [0, 5.3, 5.9, [66, 18, 90, 20, 66, 32, 90, 36]]];
  const along = (p, a) => { const n = p.length / 2 - 1, i = Math.min(n - 1, a * n | 0), b = a * n - i; return [p[i * 2] + (p[i * 2 + 2] - p[i * 2]) * b, p[i * 2 + 1] + (p[i * 2 + 3] - p[i * 2 + 1]) * b]; };
  function frame(now) {
    if (!live) return; raf = requestAnimationFrame(frame); const dt = Math.min(.05, (now - last) / 1000 || 0); last = now; t += dt; let pos = null, touched = false;
    for (const [c, a, b, p] of ROUTE) { if (t >= a && t <= b) { pos = along(p, (t - a) / (b - a)); const o = from || pos, m = Math.ceil(Math.hypot(pos[0] - o[0], pos[1] - o[1]) / 4) || 1; for (let i = 1; i <= m; i++) wipe(o[0] + (pos[0] - o[0]) * i / m, o[1] + (pos[1] - o[1]) * i / m, c); touched = true; } else if (t < a && !pos) { const q = Math.max(0, 1 - (a - t) / .4); pos = [p[0], p[1] + 14 * (1 - q)]; break; } else if (t > b) from = null; }
    from = touched ? pos : null; if (touched) g.putImageData(im, 0, 0); hand.style.opacity = pos ? 1 : 0; if (pos) hand.style.transform = `translate(${pos[0] * k}px,${pos[1] * k}px)`;
    f.setTransform(dpr * k, 0, 0, dpr * k, 0, 0); f.clearRect(0, 0, W, tall / k); let n = 0;
    for (const o of grains) {
      const i = game.docks.findIndex(d => d.color === o.c + 1), d = game.docks[i]; o.v += 210 * dt; o.y += o.v * dt + .2; if (i < 0) { if (o.y > H + 3) { o.y = H + 3 - o.s * 3; o.v = 0; } grains[n++] = o; }
      else { const m = docks.mouth(i), mx = m.x / k + (o.s - .5) * m.w / k * .5, my = m.y / k + 3; if (o.y > H - 14) o.x += (mx - o.x) * Math.min(1, dt * 9); if (o.y > my && Math.abs(o.x - mx) < 8) { d.have = Math.min(d.need, d.have + 1); continue; } if (o.y > my) o.y = my; grains[n++] = o; }
      f.fillStyle = pal[o.c][o.tone]; f.fillRect(o.x, o.y, 1.15, 1.15);
    }
    grains.length = n; for (const d of game.docks) if (d.have >= d.need && !d.at) d.at = t; docks.hud(game);
    game.docks.forEach((d, i) => { if (d.at && t > d.at + .4 && d.queue.length) { const q = d.queue.shift(); game.docks[i] = { ...q, have: 0, queue: d.queue }; } });
    const s = t < 1.2 ? 0 : t < 5.9 ? 1 : 2; if (s !== step) onStep(step = s); if (t > 9) fill();
  }
  Promise.all([docks.ready, loadPics('beach').then(j => unpack(j['03-front'].rle)).catch(() => scene('boss'))]).then(([, p]) => { if (!live) return; boss = p; fill(); raf = requestAnimationFrame(frame); });
  return () => { live = false; cancelAnimationFrame(raf); };
}
