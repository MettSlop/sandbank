// node tools/pics/build.mjs <world> [name]   SVG drawings -> sand pictures (assets/pics/<world>.json) + previews in /tmp/sandbank-test/pics/<world>/
import fs from 'fs'; import path from 'path'; import { createRequire } from 'module';
import { WORLDS, GW, PH } from '../../src/data.js';
const { chromium } = createRequire(import.meta.url)('playwright'), root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '../..'), [id, only] = process.argv.slice(2), W = WORLDS.find(w => w.id === id);
const dir = path.join(root, 'tools/pics', id), out = path.join(root, 'assets/pics', id + '.json'), prev = `/tmp/sandbank-test/pics/${id}`; fs.mkdirSync(prev, { recursive: true });
const names = fs.readdirSync(dir).filter(f => f.endsWith('.svg')).map(f => f.slice(0, -4)).sort(), all = only && fs.existsSync(out) ? JSON.parse(fs.readFileSync(out)) : {}, b = await chromium.launch(), p = await b.newPage();
for (const n of names) {
  if (only && n !== only) continue; const svg = fs.readFileSync(path.join(dir, n + '.svg'), 'utf8'), title = (svg.match(/<title>(.*?)<\/title>/) || [])[1] || n;
  const { cells, png } = await p.evaluate(async ({ svg, pal, GW, PH }) => {
    const K = 4, im = new Image(); im.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg.replace(/<svg([^>]*?)\s(width|height)="[^"]*"/g, '<svg$1').replace('<svg', `<svg width="${GW * K}" height="${PH * K}"`)); await im.decode();
    const cv = Object.assign(document.createElement('canvas'), { width: GW * K, height: PH * K }), c = cv.getContext('2d', { willReadFrequently: true }); c.drawImage(im, 0, 0, GW * K, PH * K); const d = c.getImageData(0, 0, GW * K, PH * K).data;
    const rgb = pal.map(h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16))), near = (r, g, b) => { let m = 1e9, k = 0; rgb.forEach((q, i) => { const e = (q[0] - r) ** 2 * .3 + (q[1] - g) ** 2 * .59 + (q[2] - b) ** 2 * .11; if (e < m) { m = e; k = i; } }); return k + 1; };
    const a = new Uint8Array(GW * PH); // the colour most of the grain is
    for (let y = 0; y < PH; y++) for (let x = 0; x < GW; x++) { const v = {}; let best = 0, n = 0; for (let j = 0; j < K; j++) for (let i = 0; i < K; i++) { const o = ((y * K + j) * GW * K + x * K + i) * 4, k = d[o + 3] < 128 ? 0 : near(d[o], d[o + 1], d[o + 2]); v[k] = (v[k] || 0) + 1; if (v[k] > n) { n = v[k]; best = k; } } a[y * GW + x] = best; }
    // crumbs of a colour (under 56 grains) are no fun to rub: they join what's around them
    const fam = k => k ? (k - 1) / 3 | 0 : -1, seen = new Int32Array(a.length);
    for (let s = 0; s < a.length; s++) { if (seen[s]) continue; const f = fam(a[s]), q = [s], rim = {}, id = s + 1; seen[s] = id; for (let h = 0; h < q.length; h++) { const i = q[h], x = i % GW; for (const j of [x ? i - 1 : -1, x < GW - 1 ? i + 1 : -1, i - GW, i + GW]) { if (j < 0 || j >= a.length) continue; if (fam(a[j]) === f && !seen[j]) { seen[j] = id; q.push(j); } else if (seen[j] !== id) rim[a[j]] = (rim[a[j]] || 0) + 1; } } if (q.length < 56) { const k = +Object.keys(rim).sort((x, y) => rim[y] - rim[x])[0] || 0; for (const i of q) a[i] = k; } }
    const Z = 2, o = Object.assign(document.createElement('canvas'), { width: GW * Z, height: PH * Z }), g = o.getContext('2d'); a.forEach((k, i) => { if (!k) return; g.fillStyle = pal[k - 1]; g.fillRect(i % GW * Z, (i / GW | 0) * Z, Z, Z); g.fillStyle = `rgba(0,0,0,${Math.random() * .16})`; g.fillRect(i % GW * Z, (i / GW | 0) * Z, Z, Z); });
    return { cells: [...a], png: o.toDataURL() };
  }, { svg, pal: W.sand.flat(), GW, PH });
  const r = []; for (let i = 0; i < cells.length;) { let j = i; while (j < cells.length && j - i < 255 && cells[j] === cells[i]) j++; r.push(cells[i], j - i); i = j; }
  all[n] = { title, rle: Buffer.from(r).toString('base64') }; fs.writeFileSync(`${prev}/${n}.png`, Buffer.from(png.split(',')[1], 'base64'));
  const t = {}; for (const k of cells) { const f = k ? ((k - 1) / 3 | 0) + 1 : 0; t[f] = (t[f] || 0) + 1; } console.log(n.padEnd(18), title.padEnd(26), Object.entries(t).map(([k, v]) => `${k}:${Math.round(v / cells.length * 100)}%`).join(' '));
}
await b.close(); fs.writeFileSync(out, JSON.stringify(all)); console.log(`${Object.keys(all).length} pictures, ${(fs.statSync(out).size / 1024).toFixed(0)} KB -> ${path.relative(root, out)}`);
