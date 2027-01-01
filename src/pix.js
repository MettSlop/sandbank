// Pictures for the interface: loading with stand-ins, small world views, heaps of sand, finished sand pictures.
import { WORLDS, GW, PH } from './data.js';
import { loadPics, unpack } from './pics.js';
export const ART = 'assets/';
const $$ = (s, el) => [...el.querySelectorAll(s)], canvas = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
const rgb = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16));

// An <img> whose file isn't there gets a stand-in, whoever asked for it.
const extra = () => import('./standin.js');
document.addEventListener('error', async e => {
  const im = e.target, src = im.tagName === 'IMG' && im.getAttribute('src'); if (!src || !src.startsWith(ART)) return;
  const s = (await extra()).standin(src); if (im.getAttribute('src') !== src) return; if (s) im.src = s; else im.classList.add('missing');
}, true);
export const load = src => new Promise(ok => { const im = new Image(); im.onload = () => ok(im); im.onerror = async () => { im.onerror = () => ok(null); const s = (await extra()).standin(src); if (s) im.src = s; else ok(null); }; im.src = src; });

// Small copies of the world pictures, so the big ones don't all stay in memory
const photo = {};
const small = w => photo[w] ??= load(`${ART}worlds/${WORLDS[w].id}.webp`).then(im => { const c = canvas(900, 900), x = c.getContext('2d'); x.imageSmoothingQuality = 'high'; if (im) x.drawImage(im, 0, 0, 900, 900); return c; });

// A finished sand picture. name = its key in assets/pics/<world>.json
export async function print(w, name) {
  let title = '', data; try { const p = (await loadPics(WORLDS[w].id))[name]; title = p.title; data = unpack(p.rle); } catch { data = (await extra()).scene(name); }
  const c = canvas(GW, PH), g = c.getContext('2d'), im = g.createImageData(GW, PH), px = new Uint32Array(im.data.buffer), pal = [WORLDS[w].inside[1], ...WORLDS[w].sand.flat()].map(rgb);
  const shades = new Uint32Array(pal.length * 32).map((_, i) => { const r = (i & 31) / 31, n = i < 32 ? 1 : .86 + r * .2 + (r > .95 ? .12 : 0), [R, G, B] = pal[i >> 5].map(v => Math.min(255, v * n)); return (255 << 24 | B << 16 | G << 8 | R) >>> 0; });
  for (let i = 0; i < px.length; i++) px[i] = shades[data[i] << 5 | Math.random() * 32]; g.putImageData(im, 0, 0); return { canvas: c, title };
}
// Fills every <canvas data-world> (data-crop = x,y,width of the square world picture, 0..1) and every <canvas data-pic="world,name"> in el.
export async function develop(el) {
  const draw = (c, s, ...from) => { const g = c.getContext('2d'); g.imageSmoothingQuality = 'high'; g.drawImage(s, ...from, 0, 0, c.width, c.height); c.classList.add('on'); };
  for (const c of $$('canvas[data-world]', el)) small(+c.dataset.world).then(s => { const [x, y, w] = c.dataset.crop.split(',').map(Number), h = w * c.height / c.width; draw(c, s, x * 900, Math.min(y, 1 - h) * 900, w * 900, h * 900); });
  for (const c of $$('canvas[data-pic]', el)) { // one by one, so nothing stutters
    const [w, name] = c.dataset.pic.split(','), p = await print(+w, name); draw(c, p.canvas, 0, 0, GW, PH); const t = c.closest('figure')?.querySelector('figcaption'); if (t) t.textContent = p.title; await new Promise(r => setTimeout(r)); if (!c.isConnected) return;
  }
}

// Loose sand of one colour ([dark, main, light]) as a canvas. The renderer's own is nicer: ui.sand(fn)
const piles = {};
export function grains(colors, w, h) {
  const key = colors + '|' + w + '|' + h; if (piles[key]) return piles[key]; const c = canvas(w, h), g = c.getContext('2d'), r = Math.max(.9, w / 90); g.fillStyle = colors[1]; g.fillRect(0, 0, w, h);
  for (let i = 0; i < w * h / (r * r * 2.2); i++) { const k = Math.random(); g.fillStyle = k < .3 ? colors[0] : k < .78 ? colors[1] : colors[2]; g.globalAlpha = .55 + Math.random() * .45; g.beginPath(); g.arc(Math.random() * w, Math.random() * h, r * (.6 + Math.random() * .5), 0, 7); g.fill(); }
  return piles[key] = c;
}
export const sandUrl = (colors, w, h) => grains(colors, w, h).toDataURL();

// Blotchy ink for the rubber stamps, as CSS masks --worn and --worn2
export function ink() {
  for (const [name, n, size] of [['--worn', 620, 4], ['--worn2', 420, 1.6]]) {
    const c = canvas(160, 160), g = c.getContext('2d'); g.fillRect(0, 0, 160, 160); g.globalCompositeOperation = 'destination-out';
    for (let i = 0; i < n; i++) { g.globalAlpha = Math.random() * .8; g.beginPath(); g.arc(Math.random() * 160, Math.random() * 160, Math.random() ** 3 * size + .4, 0, 7); g.fill(); }
    document.documentElement.style.setProperty(name, `url(${c.toDataURL()})`);
  }
}
