// The how-to: a tiny vault with the real sand that plays one move over and over. demo(box, frames, onStep) -> stop()
import { CELL, GW, GH, WORLDS } from './data.js';
import { Sim } from './sim.js';
import { SandView } from './render.js';

export function demo(box, { size: [fw, fh], inside: [ix, iy, iw, ih] }, onStep) {
  const cv = box.querySelector('canvas'), hand = box.querySelector('.hand'), W = box.clientWidth, k = W * iw / fw / GW, px = k * CELL; let sim, raf = 0, t = 0, step = -1, last = 0, dropped = false, live = true;
  Object.assign(cv.style, { left: ix / fw * 100 + '%', top: iy / fh * 100 + '%', width: iw / fw * 100 + '%', height: ih / fh * 100 + '%' });
  const view = new SandView(cv); view.resize(W * iw / fw, W * iw / fw * GH / GW, Math.min(devicePixelRatio || 1, 2)); view.world(WORLDS[0]);
  const piece = { w: 3, h: 2, cells: [[0, 0, 1], [1, 0, 1], [2, 0, 1], [0, 1, 1], [1, 1, 1], [2, 1, 1]] }, GX = 42, GY = 34, im = view.pieceImage(piece, px * 2);
  im.className = 'piece'; im.style.width = piece.w * px + 'px'; box.append(im);
  const say = n => { if (n !== step) onStep(step = n); };
  function fill() {
    sim = new Sim({ gravity: 1, seed: 7 }); t = 0; dropped = false;
    for (let x = 0; x < GW; x++) { const low = GH - 40 - Math.round(Math.sin(x / 15) * 3), gap = x > 41 && x < 79; for (let y = low; y < GH; y++) sim.set(x, y, [3, 2, 4, 5][(x + Math.sin(y / 6) * 4 > 66 ? 1 : 0) + (y > GH - 20 + Math.sin(x / 9) * 3 ? 2 : 0)]); for (let y = low - 20; y < low; y++) if (!gap || y > low - 11) sim.set(x, y, gap ? 4 : 1); }
    for (let i = 0; i < 200 && (sim.step(), sim.busy); i++); sim.events.length = 0;
  }
  const ease = a => a * a * (3 - 2 * a), x0 = W * .5, y0 = W * fh / fw + px * .6, x1 = W * ix / fw + (GX + 18) * k, y1 = W * iy / fw + (GY + 12) * k;
  function frame(now) {
    if (!live) return; raf = requestAnimationFrame(frame); const dt = Math.min(.05, (now - last) / 1000 || 0); last = now; t += dt;
    const a = ease(Math.max(0, Math.min(1, (t - .7) / 1))), x = x0 + (x1 - x0) * a, y = y0 + (y1 - y0) * a, away = dropped ? Math.min(1, (t - 2) * 2.5) : 0;
    im.style.transform = `translate(${x - px * 1.5}px,${y - px}px) scale(${.8 + .2 * a})`; im.style.opacity = dropped ? 0 : Math.min(1, t * 3);
    hand.style.transform = `translate(${x}px,${y - px * .6 - away * 40}px) translate(-50%,-92%)`; hand.style.opacity = Math.min(1, t * 3) * (1 - away);
    if (!dropped && t > 2) { dropped = true; sim.drop(piece, GX, GY); }
    say(t < 2.05 ? 0 : sim.glowN || t > 3.4 ? 2 : 1);
    sim.step(); sim.events.length = 0; view.draw(sim, now / 1000, { ghost: null, danger: 0 });
    if (t > 6.2) fill();
  }
  fill(); raf = requestAnimationFrame(frame);
  return () => { live = false; cancelAnimationFrame(raf); view.gl?.getExtension('WEBGL_lose_context')?.loseContext(); };
}
