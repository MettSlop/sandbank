// node tools/filelist.mjs   Writes the list of everything the game needs into sw.js. Run it before every push:
// a changed list is how phones notice that there is a new version.
import fs from 'fs'; import path from 'path'; import { createHash } from 'crypto';
import { WORLDS, THINGS, TOOLS } from '../src/data.js';
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..'), sum = b => createHash('sha1').update(b).digest('hex').slice(0, 10);
const walk = d => fs.existsSync(path.join(root, d)) ? fs.readdirSync(path.join(root, d), { withFileTypes: true }).flatMap(e => e.isDirectory() ? walk(d + '/' + e.name) : [d + '/' + e.name]) : [];
const keep = /\.(html|css|js|mjs|json|webmanifest|webp|png|jpg|svg|woff2)$/, skip = /\.(tmp|test|bak)\.|\/[._]/;
const files = ['index.html', 'manifest.webmanifest', ...['css', 'src', 'app', 'assets'].flatMap(walk)].filter(f => keep.test(f) && !skip.test(f)).sort((a, b) => rank(a) - rank(b) || (a < b ? -1 : 1));
function rank(f) { return /^(index|manifest|css|src)/.test(f) ? 0 : /font/.test(f) ? 1 : /worlds/.test(f) ? 3 : 2; } // code first, the heavy backdrops last
let bytes = 0; const list = Object.fromEntries(files.map(f => { const b = fs.readFileSync(path.join(root, f)); bytes += b.length; return [f, sum(b)]; }));
const sw = path.join(root, 'sw.js'), t = fs.readFileSync(sw, 'utf8'), body = `/*<files>*/ const FILES = ${JSON.stringify(list, null, 1)}; /*</files>*/`, out = t.replace(/\/\*<files>\*\/[\s\S]*\/\*<\/files>\*\//, () => body);
if (!out.includes(body)) throw Error('sw.js has lost its /*<files>*/ marks'); fs.writeFileSync(sw, out);
const want = [...WORLDS.flatMap(w => [`assets/worlds/${w.id}.webp`, `assets/vault/frame-${w.id}.webp`]), ...WORLDS.map(w => `assets/pics/${w.id}.json`), ...Object.keys(THINGS).map(t => `assets/vault/${t}.webp`), ...Object.keys(TOOLS).map(t => `assets/ui/tool-${t}.webp`), 'assets/vault/frames.json', 'assets/ui/bucket.json', 'assets/crab/crab.json', ...['big', 'claw-open', 'claw-shut'].map(n => `assets/crab/${n}.webp`), ...['logo', 'star-on', 'star-off', 'medal-open', 'medal-done', 'medal-locked', 'lock', 'bucket', 'bucket-back', 'bucket-tint', 'bucket-lid', 'bucket-chain', 'belt', 'belt-rail', 'belt-wheel'].map(n => `assets/ui/${n}.webp`), ...['rules', 'levels', 'sim', 'main'].map(n => `src/${n}.js`), ...['icon-192', 'icon-512', 'mask-512', 'icon-180'].map(n => `app/${n}.png`)];
try { const j = JSON.parse(fs.readFileSync(path.join(root, 'assets/crab/crab.json'))); want.push(...Object.values(j.anims).map(a => 'assets/crab/' + a.file)); } catch {}
const missing = want.filter(f => !list[f]); console.log(`${files.length} files, ${(bytes / 1e6).toFixed(1)} MB, version ${sum(JSON.stringify(list))}`); if (missing.length) console.log('not there yet: ' + missing.join(', '));
