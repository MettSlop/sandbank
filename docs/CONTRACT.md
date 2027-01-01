# Who makes what, and how it fits together
Grid: row 0 is the top, index = y * GW + x. All numbers come from `src/data.js`.

**piece** = `{ w, h, cells: [[bx, by, color], ...] }` in blocks, top-left at 0,0. Positions `gx, gy` are in grains (top-left of the piece).

**src/sim.js** `class Sim` (no DOM): typed arrays of GW*GH
`c` what it is, `v` random 0-255 that travels with the grain, `f` glow of a cleared vein (255 fading to 0, then it's gone), `w` 1 = wet.
`things: [{ type, x, y, got }]`, `falling: [{ piece, x, y }]` (still solid), `busy`, `tiltNow` (-1..1), `events` (the game empties it every frame):
`{t:'land',x,y,colors}` `{t:'clear',color,n,combo,x,y}` `{t:'gone',x,y,color}` (sampled, for sparks) `{t:'got',type,x,y}` `{t:'gust',dir}` `{t:'dry',x,y}`.
`fits(piece,gx,gy)`, `drop(piece,gx,gy)`, `tilt(dir)`, `pinch(x,y)` -> grains taken, `drain()` (winning: the floor opens, all sand pours out), `step()` = 1/60 s.

**src/rules.js** `class Game(level, seed)`: `sim`, `level`, `tray` (3 pieces or null), `goals: [{ kind:'sand'|'thing'|'score', color?, type?, need, have }]`,
`score`, `used`, `charge: {pinch,tilt,swap}` (0..1, ready at 1), `danger` (0..1 near the limit), `state` 'play'|'won'|'lost', `stars`,
`place(i,gx,gy)` -> bool, `use(tool, x, y|dir)` -> bool, `second()` (one free rescue per level: takes the top third away), `step()`.
**src/levels.js** `LEVELS` (60: `{ world, n, title, goals, colors, pieces, mask?, things?, start?, gust?, par:[2 numbers] }`), `endless(worldIndex, seed)`.

**src/render.js** `class SandView(canvas)` WebGL2: `resize(w,h,dpr)`, `world(w)`, `draw(sim, t, { ghost:{piece,gx,gy,ok}, danger })`, `pieceImage(piece, pxPerBlock)` -> canvas with the same look.

**assets/vault/** `frame-<world>.webp` 1240x1800, see-through inside, and `frames.json` `{ inside: [x,y,w,h], ledge: y }` in pixels (same for all five). `<thing>.webp` for THINGS, 12 px per grain.
**assets/crab/** sprite sheets and `crab.json` `{ w, h, anims: { idle: { file, frames, cols, fps, loop } } }`; anims: idle, cheer, worry, pinch, wave. `big.webp` portrait, `claw-open.webp`, `claw-shut.webp`.
**assets/worlds/** `<world>.webp` 2048x2048.
**assets/ui/** `logo.webp`, `tool-<tool>.webp`, `star-on.webp`, `star-off.webp`, `medal-open|done|locked.webp`, `lock.webp`. **app/** icon-192, icon-512, mask-512, icon-180 .png

**index.html, css/, src/ui.js, src/save.js, sw.js, manifest.webmanifest**: `class UI(handlers)`. Layout: `#world` (backdrop), `#stage` > `#frame`, `canvas#sand` exactly on the frame's inside, `#crab` canvas on the ledge;
`#goals`, `#tray` > 3 `.slot`, `#tools` > 3 buttons. `ui.show('title'|'map'|'play'|'won'|'lost'|'pause'|'howto', data)`, `ui.hud(game)`, `ui.layout()`, `ui.toast(text)`, `ui.float(text, x, y, color)`.
handlers: `play(i)`, `endless()`, `tool(id)`, `retry()`, `next()`, `second()`, `home()`, `map()`, `resume()`, `pause()`.
**src/main.js, src/crab.js**: the lead (dragging, effects, wiring).
