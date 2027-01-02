# Who makes what, and how it fits together
Grid: row 0 is the top, index = y * GW + x. All numbers come from `src/data.js`.

**Scale**: 240 x 336 grains, twice as fine as the 120-unit drawings, so a brush is about 14 grains in radius and a bucket holds thousands.

**Pictures** `tools/pics/<world>/<name>.svg`, viewBox 0 0 120 128, `<title>` = its name, drawn in the exact `sand` hex colours of their world (dark, main, light of colours 1-6, see `src/data.js`).
`node tools/pics/build.mjs <world>` turns them into `assets/pics/<world>.json` = `{ name: { title, rle } }` and a preview; `unpack(rle)` in `src/pics.js` gives a Uint8Array of GW*PH:
0 = bare, else `(color - 1) * 3 + tone + 1`, tone 0 dark, 1 main, 2 light. All three tones of a colour go in the same bucket.

**src/sim.js** `class Sim` (no DOM). Loose sand, in the same plane as the picture (packed picture grains are solid for it), typed arrays of GW*GH:
`c` what it is, `v` 0-255 tone that travels with the grain (picture dark 0-79, main 80-175, light 176-255, random inside that), `f` glow, `w` wet. WALL for pegs, THING for treasures.
The picture, GW*PH: `pc` colour you see (0 = rubbed through everything), `pv` its tone, `pd` which picture it belongs to (0 front, 1 behind, ...), `pw` 1 = still wet; `picDirty` true when changed (the renderer resets it).
`things`, `tiltNow`, `busy`, `step()` = 1/60 s, `events` (the game empties it every frame):
`{t:'rub',x,y,color,n}` `{t:'pour',id,color,n,x}` (sand leaving through the floor at x) `{t:'full',id,color,x}` `{t:'enter',id}` (a new bucket rolls in) `{t:'shown',layer}` (a hidden picture is mostly visible) `{t:'got',type,x,y}` `{t:'nope',x,y}` (rubbed where nothing is open).
Also `{t:'break',x,y,n}` (a cut-off piece comes down) `{t:'bare'}` `{t:'lift'}` (pinch) `{t:'free',type,x,y}` `{t:'open',id}` (a chain falls off, also in the queue). `enter` has `swapped`, `full` has `queued`. `sim.a` is everything (10 = solid picture), `sim.c` only what's loose.

**src/rules.js** `class Game(level, seed, pics)`: `sim`, `level`, `belt: [{ id, color, need, have, x, chained, hidden }]` (x = the bucket's middle in grains, runs from left of 0 to right of GW; a bucket that leaves on the right comes round again on the left), `next: [{ color, need, chained, hidden }]` (still waiting to get on), `speed`, `left` / `total` (grains), `things: [{ type, need, have }]`,
Treasures go off when they reach the counter: `{t:'gift',type,kind,color,tool,x}`, kind `color` (pays in the colour there's most of), `all` (gold bar), `tools` (key) or `tool` (hardly any sand there). Stars are live: `stars` starts at 3, `par` = [.65, .85] of the counter, `{t:'star',left}` when one is lost; the UI hangs it on its line. Nothing comes down by itself at the end, only scraps of crumb size. Loose sand is drawn paler than the picture (`dry()` in render.js).
Also `limit` (the row where the counter is full, differs per level), `room` (grains that fit), `fill`, `peak`, `par` (star limits). The first 3 of `next` keep their order, but a bucket that's needed may jump the queue. Waiting always helps: once next to nothing has gone into a bucket for about 4 s, what lies on the counter decides what comes next. Levels (`src/levels.js`): `deal` (belt, size, mix, `help`, `counter`, `hide`, `chain`), `deep`, `mask` (brass), `things`, `wet`, `tip`, `par`.
`score`, `charge: {pinch,tilt,swap}` (0..1, ready at 1), `danger` 0..1, `state` 'play'|'won'|'lost', `stars`,
`colorAt(x,y)`, `rub(x0,y0,x1,y1)` (every colour) -> grains loosened, `use(tool,x,y)` -> bool, `second()` (one free rescue), `step()`.
**src/levels.js** `LEVELS` (60: `{ world, n, title, pics: [front, behind, ...], docks, ... }`), `endless(worldIndex, seed)`.

**src/render.js** `class SandView(canvas)` WebGL2: `resize(w,h,dpr)`, `world(w)`, `draw(sim, t, { brush: {x,y,down}, danger })`, `sandImage(color, w, h)` -> canvas of that sand (for the buckets).

**assets/vault/** `frame-<world>.webp` 1240x1800, see-through inside, and `frames.json` `{ inside: [x,y,w,h], ledge: y }` in pixels (same for all five). `<thing>.webp` for THINGS, 6 px per grain.
**assets/crab/** sprite sheets and `crab.json` `{ w, h, anims: { idle: { file, frames, cols, fps, loop } } }`; anims: idle, cheer, worry, pinch, wave. `big.webp` portrait, `claw-open.webp`, `claw-shut.webp`.
**assets/worlds/** `<world>.webp` 2048x2048.
**assets/ui/** `logo.webp`, `tool-<tool>.webp`, `star-on.webp`, `star-off.webp`, `medal-open|done|locked.webp`, `lock.webp`. `bucket.webp` (see-through window), `bucket-back.webp`, `bucket-tint.webp` (white where the sand's colour goes), `bucket-lid.webp`, `belt.webp` (seamless belt surface), `belt-rail.webp` (seamless front with rollers), `belt-wheel.webp`, `bucket.json` `{ w, h, window: [x,y,w,h], mouth: [x,y,w] }`. **app/** icon-192, icon-512, mask-512, icon-180 .png

**index.html, css/, src/ui.js, src/save.js, sw.js, manifest.webmanifest**: `class UI(handlers)`. Layout: `#world` (backdrop), `#stage` > `#frame`, `canvas#sand` exactly on the frame's inside, `#crab` canvas on the ledge;
`#goals`, `#belt` (the conveyor belt with its buckets, and the next few waiting to get on), `#tools`. `ui.show('title'|'map'|'play'|'won'|'lost'|'pause'|'howto', data)`, `ui.hud(game)` every frame, `ui.layout()`, `ui.toast(text)`, `ui.float(text, x, y, color)`,
`ui.mouth(id)` -> `{x, y, w}` page pixels of that bucket's opening, for the falling stream. handlers: `play(i)`, `endless(w)`, `tool(id)`, `retry()`, `next()`, `second()`, `home()`, `map()`, `resume()`, `pause()`.
**src/main.js, src/crab.js, src/fx.js**: the lead (rubbing, streams into the buckets, effects, wiring).
