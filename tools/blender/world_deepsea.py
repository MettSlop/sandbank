"""Deep sea world: assets/worlds/deepsea.webp (2048x2048).
  run.sh world_deepsea.py           quick 512 px test      PCT=50 gives a 1024 px one
  CROP=.2,.6,.8,.95 renders only that part (x0,y0,x1,y1 from the top left)
  run.sh world_deepsea.py comp      only redo the light, haze and grade on the last render
Blender renders surfaces (haze is baked into every material), numpy adds shafts, glow and marine snow in linear light."""
from kit import *
import numpy as np, warnings; warnings.filterwarnings('ignore', category=DeprecationWarning)
np.seterr(all='ignore')
SIZE, LENS, CZ = 2048, 35, 2.7
T = 18 / LENS
SHAFT = (.43, 1.10)                                   # where the surface light sits, image coords with v up
RAW = '/tmp/sandbank-test/deepsea_' + ('final' if FINAL else 'test')
norm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
sstep = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))

def at(px, py, d):
    """World point that shows up at image position (0..1 from top left) at distance d."""
    return np.array([(px - .5) * 2 * T * d, d, CZ + ((.5 - py) * 2 + .2) * T * d])

# ---------- noise ----------
def noise(p, seed=0):
    p = np.asarray(p, float); i = np.floor(p).astype(np.int64); f = p - i; u = f * f * f * (f * (f * 6 - 15) + 10); out = 0
    for k in range(8):
        d = np.array([k & 1, k >> 1 & 1, k >> 2 & 1]); c = i + d
        h = (c[..., 0] * 374761393 + c[..., 1] * 668265263 + c[..., 2] * 1274126177 + seed * 974634777) & 0xffffffff
        h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff; h ^= h >> 16
        g = np.stack([h & 1023, h >> 10 & 1023, h >> 20 & 1023], -1) / 511.5 - 1
        out = out + np.prod(np.where(d, u, 1 - u), -1) * np.sum(g * (f - d), -1)
    return out * 1.3

def fbm(p, o=5, seed=0, ridge=False):
    a, s = .5, 0
    for k in range(o):
        n = noise(np.asarray(p) * 2.03 ** k, seed + k); s = s + a * ((1 - 2 * np.abs(n)) if ridge else n); a *= .5
    return s

# ---------- meshes: every builder returns (V, F quads, tip, glow) ----------
def mk(parts, m, name='o', link=True):
    if isinstance(parts, tuple): parts = [parts]
    V, F, A, G, k = [], [], [], [], 0
    for p in parts:
        V.append(p[0]); F.append(p[1] + k); A.append(p[2]); G.append(p[3] if len(p) > 3 else p[2] ** 4); k += len(p[0])
    V, F, A, G = np.concatenate(V), np.concatenate(F), np.concatenate(A), np.concatenate(G)
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f').ravel())
    n = F.shape[1]; me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.astype('i').ravel()); me.polygons.add(len(F))
    me.polygons.foreach_set('loop_start', np.arange(0, F.size, n, dtype='i')); me.update(calc_edges=True)
    for nm, a in (('tip', A), ('glow', G)): me.attributes.new(nm, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(a, 'f'))
    me.polygons.foreach_set('use_smooth', [True] * len(F)); me.materials.append(m); o = bpy.data.objects.new(name, me)
    if link: bpy.context.collection.objects.link(o)
    return o

def grid(nu, nv, wrap=True):
    i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv if wrap else nv - 1), indexing='ij'); k = (j + 1) % nv
    return np.stack([i * nv + j, (i + 1) * nv + j, (i + 1) * nv + k, i * nv + k], -1).reshape(-1, 4)

def tube(P, R, seg=8, tip=None, cap=True):
    P = np.asarray(P, float); R = np.broadcast_to(R, len(P)).astype(float); t = np.linspace(0, 1, len(P)) if tip is None else np.asarray(tip, float)
    if cap:
        d = norm(P[-1] - P[-2]); a = np.radians([30, 60, 88])
        P = np.vstack([P, P[-1] + d * R[-1] * np.sin(a)[:, None]]); t = np.r_[t, [t[-1]] * 3]; R = np.r_[R, R[-1] * np.cos(a)]
    D = norm(np.gradient(P, axis=0)); ref = np.eye(3)[np.argmin(np.abs(D).max(0))]; N = norm(np.cross(D, ref)); B = np.cross(D, N)
    th = np.arange(seg) / seg * math.tau; V = P[:, None] + R[:, None, None] * (np.cos(th)[None, :, None] * N[:, None] + np.sin(th)[None, :, None] * B[:, None])
    return V.reshape(-1, 3), grid(len(P), seg), np.repeat(t, seg)

def staghorn(seed, n0=7, lev=3, L=.75, r0=.075, spread=.8):
    r = np.random.default_rng(seed); parts = []
    def grow(p, d, L, rad, lv):
        n = 7; pts, ds = [p], [d]
        for i in range(n): d = norm(d + r.normal(0, .11, 3) + [0, 0, .09]); p = p + d * L / n; pts.append(p); ds.append(d)
        rr = np.linspace(rad, rad * .66, n + 1); s = np.linspace(0, 1, n + 1); parts.append(tube(pts, rr, 9, s ** 3 * (1 if lv < 2 else .5)))
        if lv:
            for k in range(r.integers(2, 5)): i = r.integers(3, n + 1); grow(pts[i], norm(ds[i] + r.normal(0, .55, 3) + [0, 0, .2]), L * r.uniform(.5, .8), rr[i] * .86, lv - 1)
    for k in range(n0):
        a = k / n0 * math.tau + r.uniform(-.3, .3); s = spread * r.uniform(.3, 1); grow(np.array([math.cos(a) * .08, math.sin(a) * .08, -.05]), norm(np.array([math.cos(a) * s, math.sin(a) * s, 1])), L, r0, lev)
    return parts

def fan(seed, n=1700, w=1.05, h=1.15):
    r = np.random.default_rng(seed); q = r.uniform(-1, 1, (n * 2, 2)); a = np.arctan2(q[:, 0], q[:, 1]); q = q[np.hypot(*q.T) < .78 + .2 * np.sin(a * 3 + seed)]
    A = np.c_[q[:, 0] * w, h + .1 + q[:, 1] * h]; N, par = [np.zeros(2)], [-1]; st = .036
    for it in range(330):
        P = np.array(N); d = np.sqrt(np.maximum((A ** 2).sum(1)[:, None] + (P ** 2).sum(1)[None] - 2 * A @ P.T, 0)); near = d.argmin(1); dm = d.min(1); A, near, dm = A[dm > st * 1.3], near[dm > st * 1.3], dm[dm > st * 1.3]
        if not len(A): break
        ok = dm < (.4 if len(N) > 14 else 9); new = 0
        for k in np.unique(near[ok]):
            v = norm(norm(A[ok][near[ok] == k] - P[k]).sum(0) + r.normal(0, .15, 2)); c = P[k] + v * st
            if np.linalg.norm(P - c, axis=1).min() > st * .55: N.append(c); par.append(int(k)); new += 1
        if not new: break
    P = np.array(N); cnt = np.ones(len(P))
    for i in range(len(P) - 1, 0, -1): cnt[par[i]] += cnt[i]
    y = .22 * np.sin(P[:, 0] * 1.7 + seed) * P[:, 1] + .05 * noise(np.c_[P * 3, P[:, :1] * 0], seed); Q = np.c_[P[:, 0], y, P[:, 1]]; R = .0068 * cnt ** .38; tp = np.clip(1 - cnt ** .5 / 9, 0, 1)
    return [tube([Q[par[i]], Q[i]], [min(R[par[i]], R[i] * 1.25), R[i]], 5, [tp[par[i]], tp[i]], False) for i in range(1, len(P))]

def sponge(seed, n=6, h=1.4, rad=.2, flute=.03, k=9):
    r = np.random.default_rng(seed); parts = []; nt = 44; th = np.arange(nt) / nt * math.tau
    for q in range(n):
        a = q / n * math.tau + r.uniform(-.4, .4); H = h * r.uniform(.45, 1); R = rad * r.uniform(.75, 1.15); off = rad * 1.25 * (n > 1) * r.uniform(.7, 1.3); s = np.linspace(0, 1, 30)
        so = np.r_[s, [1.015, 1.02, 1.01], np.linspace(.97, .35, 12)]; pr = np.r_[.62 + .42 * s ** .8 + .1 * np.sin(s * 9 + q), [1.0, .93, .84], np.linspace(.78, .6, 12)]
        gl = np.r_[s ** 6 * .5, [.8, 1, 1], np.linspace(1, .5, 12)]; z = so * H; lean = off * .9 * so ** 1.6 * (H / h)
        rr = R * pr[:, None] * (1 + flute * np.cos(th * k + 2 * np.sin(z[:, None] * 2)) * np.minimum(1, so[:, None] * 3))
        V = np.stack([np.cos(a) * (off + lean)[:, None] + rr * np.cos(th), np.sin(a) * (off + lean)[:, None] + rr * np.sin(th), np.repeat(z[:, None], nt, 1) - .08], -1).reshape(-1, 3)
        V = V + (fbm(V * 5, 3, seed + q)[:, None] * .05 + fbm(V * 17, 2, seed)[:, None] * .016) * norm(V - [np.cos(a) * off, np.sin(a) * off, .4]); parts.append((V, grid(len(so), nt), np.repeat(np.clip(so, 0, 1), nt), np.repeat(gl, nt)))
    return parts

def ruffle(seed, n=6, R=.75):
    r = np.random.default_rng(seed); parts = []; nr, nt = 22, 180; s = np.linspace(.04, 1, nr)[:, None]; th = (np.arange(nt) / nt * math.tau)[None]
    for q in range(n):
        u = q / max(n - 1, 1); Rq = R * (1 - .55 * u); f = np.stack([np.cos(th) * 1.3, np.sin(th) * 1.3, th * 0 + q * 3.1], -1)
        wob = np.sin(th * 9 + 3 * noise(f, seed)) * .6 + np.sin(th * 17 + 5 * noise(f + 9, seed)) * .4; rad = Rq * s * (1 + .16 * noise(f * 1.2, seed + 3)) * (1 + .05 * wob * s ** 3)
        z = .1 + u * .5 + Rq * (.25 + .9 * u) * s ** 1.7 + .17 * Rq * wob * s ** 3.2
        parts.append((np.stack([rad * np.cos(th), rad * np.sin(th), z], -1).reshape(-1, 3), grid(nr, nt), np.repeat(s[:, 0], nt), np.repeat(s[:, 0], nt) ** 14))
    return parts

def ball(nu=110, nv=220):
    ph = np.linspace(.001, math.pi - .001, nu)[:, None]; th = (np.arange(nv) / nv * math.tau)[None]
    return np.stack([np.sin(ph) * np.cos(th), np.sin(ph) * np.sin(th), np.cos(ph) * np.ones_like(th)], -1).reshape(-1, 3), grid(nu, nv)

def brain(seed):
    V, F = ball(); w = V + .25 * np.c_[noise(V * 2.5, seed), noise(V * 2.5, seed + 1), noise(V * 2.5, seed + 2)]; g = sstep(.02, .3, np.abs(np.sin(noise(w * 3.1, seed + 5) * 9)))
    return V * (1 + .1 * fbm(V * 1.5, 3, seed)[:, None] + .045 * g[:, None]) * [1, 1, .78], F, g, (1 - g) ** 2

def bubblecoral(seed, n=300):
    r = np.random.default_rng(seed); S, F = ball(8, 10); parts = []
    for k in range(n):
        z = 1 - k / n * 1.02; a = k * 2.39996; q = math.sqrt(max(0, 1 - z * z)); c = np.array([q * math.cos(a), q * math.sin(a), z * .72]); c = c * (1 + .25 * noise(c * 1.6, seed)); parts.append((S * r.uniform(.07, .115) + c, F, np.clip(S[:, 2] * .5 + .5, 0, 1), np.clip(S @ norm(c), 0, 1) ** 5))
    return parts

def anemone(seed, n=170):
    r = np.random.default_rng(seed); parts = []
    for k in range(n):
        q = math.sqrt((k + .5) / n); a = k * 2.39996; d = np.array([math.cos(a), math.sin(a), 0]); L = .75 * r.uniform(.7, 1.1); s = np.linspace(0, 1, 13)[:, None]; w = r.normal(0, .12, 3)
        P = d * q * .33 + [0, 0, .42 - .1 * q * q] + s * L * (d * (.25 + q) * .8 + [0, 0, 1 - .45 * q]) + s ** 2 * w - s ** 3 * L * .4 * q * np.array([0, 0, 1]) + np.sin(s * 5 + k) * .03; rr = .034 * (1 - .45 * s[:, 0]) + .016 * (s[:, 0] > .9)
        parts.append(tube(P, rr, 7, s[:, 0]) + (np.repeat(np.r_[s[:, 0], 1, 1, 1] ** 7, 7),))
    s = np.linspace(0, 1, 12); th = np.arange(40) / 40 * math.tau; rr = .42 - .14 * np.sin(s * math.pi) ** .8; parts.append((np.stack([rr[:, None] * np.cos(th), rr[:, None] * np.sin(th), np.repeat((s * .45 - .03)[:, None], 40, 1)], -1).reshape(-1, 3), grid(12, 40), np.repeat(s * .3, 40)))
    return parts

def table(seed, R=1.0):
    r = np.random.default_rng(seed); parts = []; nt = 160; th = np.arange(nt) / nt * math.tau; f = np.c_[np.cos(th), np.sin(th), th * 0]; ed = R * (1 + .2 * noise(f * 1.6, seed) + .06 * noise(f * 6, seed))
    pr = np.array([(.16, -.05), (.12, .25), (.2, .42), (.5, .52), (.85, .58), (.98, .62), (1, .655), (.97, .68), (.7, .665), (.4, .65), (.02, .64)]); rr = pr[:, :1] * np.where(pr[:, :1] > .3, ed[None], R)
    parts.append((np.stack([rr * np.cos(th), rr * np.sin(th), np.repeat(pr[:, 1:], nt, 1)], -1).reshape(-1, 3), grid(len(pr), nt), np.repeat(np.clip(pr[:, 0], 0, 1) * .6, nt)))
    for k in range(420):
        q = math.sqrt((k + .5) / 420) * .99; a = k * 2.39996; e = np.interp(a % math.tau, th, ed, period=math.tau) * q; c = np.array([e * math.cos(a), e * math.sin(a), .64]); d = norm(np.array([math.cos(a) * q * .9, math.sin(a) * q * .9, 1]) + r.normal(0, .2, 3)); h = r.uniform(.06, .13)
        parts.append(tube([c, c + d * h * .5, c + d * h], [.032, .028, .02], 6, [.3, .6, 1]))
    return parts

def grass(seed, n=26, h=1.6, w=.05):
    r = np.random.default_rng(seed); parts = []; s = np.linspace(0, 1, 16)
    for k in range(n):
        a = r.uniform(0, math.tau); c = np.array([*r.normal(0, .16, 2), -.05]); H = h * r.uniform(.5, 1); b = r.uniform(.1, .45) * H; ph = r.uniform(0, 6); x = b * s ** 2 + .05 * H * np.sin(s * 6 + ph) * s
        P = c + np.c_[x * math.cos(a), x * math.sin(a), s * H]; W = (w * (1 - s ** 3) * (.5 + s) + .003)[:, None]; side = np.array([-math.sin(a), math.cos(a), .0]); mid = P + np.array([math.cos(a), math.sin(a), 0]) * W * .35
        parts.append((np.stack([P - side * W, mid, P + side * W], 1).reshape(-1, 3), grid(16, 3, False), np.repeat(s, 3), np.repeat(s ** 5, 3)))
    return parts

def kelp(seed, h=12):
    r = np.random.default_rng(seed); parts = []; n = 60; s = np.linspace(0, 1, n); ph = r.uniform(0, 6, 2)
    P = np.c_[.06 * h * np.sin(s * 5 + ph[0]) * s ** .5, .03 * h * np.sin(s * 4 + ph[1]) * s, s * h]; parts.append(tube(P, .05 * (1 - .6 * s), 6, s))
    for k in range(4, n, 1):
        for sg in (-1, 1):
            a = k * 1.1 + sg * 1.57 + r.uniform(-.4, .4); L = h * .1 * r.uniform(.7, 1.25) * (1 - .4 * s[k]); t = np.linspace(0, 1, 12); d = np.array([math.cos(a), math.sin(a), 0]); side = np.array([-math.sin(a), math.cos(a), 0])
            Q = P[k] + d * (t * L)[:, None] + np.c_[t * 0, t * 0, L * (.55 * t - .75 * t * t)]; W = (.085 * L / 1.2 * 1.6 * np.sin(np.clip(t * 1.02 + .04, 0, 1) * math.pi) ** .7 + .004)[:, None]; fr = np.c_[t * 0, t * 0, .05 * np.sin(t * 22 + k)] * W * 8
            parts.append((np.stack([Q - side * W + fr, Q, Q + side * W - fr], 1).reshape(-1, 3), grid(12, 3, False), np.repeat(s[k] * .5 + t * .5, 3), np.repeat(t ** 4 * .5, 3)))
    return parts

def jelly(seed, arms=5, tent=26):
    r = np.random.default_rng(seed); bell, inner, soft = [], [], []; nt = 96; th = np.arange(nt) / nt * math.tau; s = np.linspace(.005, 1, 36)
    def cup(k, sc, zf):
        rr = k * np.sin(np.minimum(s * 1.75, 1.62)) ** .85 * (1 - .1 * sstep(.86, 1, s)); z = k * zf * (np.cos(s * 1.95) * .8 - .18 * s); w = 1 + sc * np.cos(th * 16)[None] * s[:, None] ** 7
        return np.stack([rr[:, None] * w * np.cos(th), rr[:, None] * w * np.sin(th), z[:, None] + .05 * k * np.cos(th * 16)[None] * s[:, None] ** 9], -1).reshape(-1, 3)
    rib = np.abs(np.cos(th * 8)) ** 14; bell.append((cup(1, .035, 1), grid(36, nt), np.repeat(s, nt), (rib[None] * .5 * sstep(.15, .7, s)[:, None] + s[:, None] ** 16 * .9).ravel()))
    inner.append((cup(.72, 0, .9) - [0, 0, .06], grid(36, nt), np.repeat(s, nt), np.repeat(.25 + .4 * (1 - s), nt)))
    for k in range(4):
        a = k * math.pi / 2 + .4; t = np.linspace(0, math.tau, 26); c = np.array([math.cos(a), math.sin(a), 0]); P = c * (.3 + .16 * np.cos(t))[:, None] + np.array([-c[1], c[0], 0]) * (.17 * np.sin(t))[:, None] + np.c_[t * 0, t * 0, .42 - .1 * np.cos(t)]; inner.append(tube(P, .045, 8, t * 0 + .1, False) + (np.ones(26 * 8),))
    for k in range(arms):
        a = k / arms * math.tau + .5; L = r.uniform(1.8, 2.9); t = np.linspace(0, 1, 70); u = np.linspace(-1, 1, 9); ph = r.uniform(0, 6)
        P = np.c_[math.cos(a) * .16 + .16 * np.sin(t * 5 + ph) * t, math.sin(a) * .16 + .16 * np.cos(t * 4 + ph) * t, .15 - t * L]; W = .17 * (1 - t) ** .6 + .012; d = np.stack([np.cos(a + t * 5), np.sin(a + t * 5), t * 0], 1); e = np.stack([-d[:, 1], d[:, 0], t * 0], 1)
        V = P[:, None] + d[:, None] * (u[None, :, None] * W[:, None, None]) + e[:, None] * (np.sin(t * 46 + ph)[:, None] * np.abs(u)[None] ** 1.5 * .07 * (1 - t)[:, None])[..., None]; soft.append((V.reshape(-1, 3), grid(70, 9, False), np.repeat(t, 9), (np.abs(u)[None] ** 3 * (1 - t)[:, None]).ravel()))
    for k in range(tent):
        a = k / tent * math.tau; L = r.uniform(2.2, 4.6); t = np.linspace(0, 1, 46); ph = r.uniform(0, 1) + k * .2; q = .88 * (1 - .25 * t); P = np.c_[math.cos(a) * q + .2 * np.sin(t * 6 + ph) * t, math.sin(a) * q + .2 * np.cos(t * 5 + ph) * t, -.42 - t * L]
        soft.append(tube(P, .013 * (1 - .6 * t), 5, t, False) + (np.repeat((1 - t) * (.35 + .65 * (np.sin(t * 60) > .55)), 5),))
    return bell, inner, soft

def fish(tall=.26):
    s = np.linspace(0, 1, 30); h = tall * np.sin(math.pi * np.clip(s * .93 + .03, 0, 1) ** .62) ** .75 * (1 - .25 * s) + .012; w = h * .42; th = np.arange(16) / 16 * math.tau
    V = np.stack([np.repeat(s[:, None], 16, 1), w[:, None] * np.cos(th), h[:, None] * np.sin(th)], -1).reshape(-1, 3); parts = [(V, grid(30, 16), np.repeat(s, 16), (np.exp(-((np.sin(th)[None] + .1) / .25) ** 2) * (np.sin(s * 44)[:, None] > .2)).ravel())]
    u = np.linspace(0, 1, 9); q = np.linspace(-1, 1, 11); X, Z = np.meshgrid(u, q, indexing='ij'); parts.append((np.stack([.95 + X * .3 * (.45 + .55 * np.abs(Z)), .02 * np.sin(X * 4), Z * (.05 + X * .26)], -1).reshape(-1, 3), grid(9, 11, False), np.ones(99), np.zeros(99) + .2))
    for zs, a, b, hh in ((1, .28, .8, .16), (-1, .5, .82, .11)):
        x = a + (b - a) * u; top = np.interp(x, s, h) * .9; f = hh * np.sin(u * math.pi) ** .6 * (1.2 - u * .6); V = np.stack([np.stack([x + k * f * .5, 0 * x, zs * (top + k * f)], -1) for k in (0, .5, 1)], 1).reshape(-1, 3); parts.append((V, grid(9, 3, False), np.ones(27) * .9, np.zeros(27)))
    return parts

def manta():
    u = np.linspace(-1, 1, 121); v = np.linspace(0, 1, 32); U, Q = np.meshgrid(u, v, indexing='ij'); A = np.abs(U); lead = -.42 + .62 * A ** 1.35; ch = (1 - A) ** .72 * .98 * (1 - .25 * np.sin(A * 3.1)) + .012
    X, Y = U * 1.25, lead + Q * ch; Z = .30 * A ** 1.8 - .1 * np.sin(A * 3); th = .11 * np.maximum(1 - A, 0) ** 1.6 * np.sin(np.clip(Q, 0, 1) ** .7 * math.pi) ** .8 + .004
    g = np.exp(-((Q - .80) / .022) ** 2) * (np.sin(A * 60) > .55) * (1 - A) + np.exp(-((Q - .08) / .03) ** 2) * .4; parts = [(np.stack([X, Y, Z + k * th], -1).reshape(-1, 3), grid(121, 32, False), np.full(U.size, .5 + k * .5), g.ravel()) for k in (1, -1)]
    for k in (-1, 1): t = np.linspace(0, 1, 8); parts.append(tube(np.c_[k * (.15 + .03 * np.sin(t * 3)), -.36 - t * .24, -.02 - .06 * t], .045 * (1 - .5 * t), 8, t) + (np.zeros(88),))
    t = np.linspace(0, 1, 24); parts.append(tube(np.c_[.12 * np.sin(t * 3), .5 + t * 1.3, .08 * np.sin(t * 4)], .022 * (1 - .8 * t), 6, t) + (np.zeros(162),)); return parts

def star(seed):
    n, nt = 14, 100; s = np.linspace(.01, 1, n)[:, None]; th = (np.arange(nt) / nt * math.tau)[None]; R = .38 + .62 * np.abs(np.cos(th * 2.5)) ** 2.4; r = s * R * .5
    z = .13 * (1 - s ** 2.4) ** .6 * (.45 + .55 * R) * (1 - .35 * s) + .01; V = np.stack([r * np.cos(th), r * np.sin(th), z * np.ones_like(th)], -1).reshape(-1, 3); return V + np.c_[V[:, :2] * 0, .02 * noise(V * 22, seed)], grid(n, nt), np.repeat(1 - s[:, 0], nt) ** 2

# ---------- materials ----------
class N:
    """Tiny node helper."""
    def __init__(s, m): m.use_nodes = True; s.t = m.node_tree; s.b = s.t.nodes.get('Principled BSDF')
    def new(s, kind, *inp, out=0, **props):
        n = s.t.nodes.new(kind)
        for k, v in props.items(): setattr(n, k, v)
        for i, v in enumerate(inp):
            if v is None: continue
            if hasattr(v, 'links'): s.t.links.new(v, n.inputs[i])
            else: n.inputs[i].default_value = v
        return n.outputs[out]
    def m(s, op, a, b=None, c=None): return s.new('ShaderNodeMath', a, b, c, operation=op)
    def attr(s, name): return s.new('ShaderNodeAttribute', out=2, attribute_name=name)
    def mix(s, f, a, b, blend='MIX'):
        n = s.t.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = blend; I = [n.inputs[0], n.inputs[6], n.inputs[7]]
        for i, v in zip(I, (f, a, b)):
            if hasattr(v, 'links'): s.t.links.new(v, i)
            else: i.default_value = v
        return n.outputs[2]
    def noise(s, scale, detail=5, out=0, co='Object'): tc = s.t.nodes.new('ShaderNodeTexCoord'); n = s.t.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail; s.t.links.new(tc.outputs[co], n.inputs['Vector']); return n.outputs[out]
    def remap(s, x, a, b, c=0, d=1): return s.new('ShaderNodeMapRange', x, a, b, c, d, interpolation_type='SMOOTHSTEP')
    def set(s, name, v):
        i = s.b.inputs[name]
        if hasattr(v, 'links'): s.t.links.new(v, i)
        else: i.default_value = v

def coral(name, base, tip, glow=.6, gcol=None, rough=.65, bump=.5, bs=30, hue=.03, sss=.0, trans=0):
    """Colour runs from base to tip along the 'tip' attribute, 'glow' lights up."""
    m = bpy.data.materials.new(name); n = N(m); rnd = n.new('ShaderNodeObjectInfo', out=5); f = n.m('ADD', n.attr('tip'), n.m('MULTIPLY', n.m('SUBTRACT', n.noise(5), .5), .5))
    c = n.mix(n.remap(f, .05, .95), lin(base), lin(tip)); h = n.t.nodes.new('ShaderNodeHueSaturation'); n.t.links.new(c, h.inputs['Color']); n.t.links.new(n.remap(rnd, 0, 1, .5 - hue, .5 + hue), h.inputs['Hue']); n.t.links.new(n.remap(n.noise(2.2), .3, .7, .7, 1.25), h.inputs['Value'])
    n.set('Base Color', h.outputs[0]); n.set('Roughness', rough); n.set('Sheen Weight', .25); n.set('Coat Weight', .12); n.set('Coat Roughness', .3)
    n.set('Emission Color', lin(gcol or tip)); n.set('Emission Strength', n.m('MULTIPLY', n.attr('glow'), glow * 1.7))
    if sss: n.set('Subsurface Weight', sss); n.set('Subsurface Radius', (.12, .06, .05))
    if trans: n.set('Transmission Weight', 0)
    if bump: n.set('Normal', n.new('ShaderNodeBump', bump, .02, None, n.noise(bs)))
    return m

def rockmat(name, base='#5b6f7d', dark='#26364a', top='#d8c79a', pink='#b0567d', sand_amt=.75, pinks=.5):
    m = bpy.data.materials.new(name); n = N(m); nz = n.new('ShaderNodeSeparateXYZ', n.new('ShaderNodeNewGeometry', out=1), out=2); big, fine = n.noise(.55, 6), n.noise(7, 8)
    c = n.mix(n.remap(fine, .3, .7), lin(dark), lin(base)); c = n.mix(n.m('MULTIPLY', n.remap(big, .5, .6), pinks), c, lin(pink)); c = n.mix(n.m('MULTIPLY', n.remap(n.noise(1.3, 7), .54, .62), .7), c, lin('#2f7f6f'))
    c = n.mix(n.m('MULTIPLY', n.remap(n.m('ADD', nz, n.m('MULTIPLY', n.m('SUBTRACT', fine, .5), .7)), .55, .85), sand_amt), c, lin(top)); n.set('Base Color', c); n.set('Roughness', .9)
    n.set('Normal', n.new('ShaderNodeBump', .9, .06, None, n.m('ADD', fine, n.m('MULTIPLY', n.noise(30, 6), .5)))); return m

def sandmat():
    m = bpy.data.materials.new('seabed'); n = N(m); c = n.mix(n.remap(n.noise(.35, 5), .35, .65), lin('#b3a892'), lin('#dcd2ba')); c = n.mix(n.m('MULTIPLY', n.remap(n.noise(90, 3), .55, .75), .5), c, lin('#7d6c58')); n.set('Base Color', c); n.set('Roughness', .95); n.set('Sheen Weight', .2)
    n.set('Normal', n.new('ShaderNodeBump', .55, .03, None, n.m('ADD', n.noise(120, 4), n.noise(14, 5)))); return m

def stone(name, base, vein, grow=.5, bump=.35):
    """Old bank marble with sand and growth on top."""
    m = bpy.data.materials.new(name); n = N(m); nz = n.new('ShaderNodeSeparateXYZ', n.new('ShaderNodeNewGeometry', out=1), out=2); v = n.m('ABSOLUTE', n.m('SUBTRACT', n.noise(1.1, 9), .5))
    c = n.mix(n.remap(v, 0, .05), lin(vein), lin(base)); c = n.mix(n.m('MULTIPLY', n.remap(n.noise(2.4, 8), .48, .66), grow), c, lin('#3c8272')); c = n.mix(n.m('MULTIPLY', n.remap(n.noise(1.7, 8, out=0), .56, .66), grow), c, lin('#a85a80')); n.set('Base Color', c); n.set('Roughness', .6)
    n.set('Normal', n.new('ShaderNodeBump', bump, .04, None, n.noise(11, 8))); return m

def ghost(name, col, glowcol, body=.16, rim=.8, k=1.0, fade=False):
    """See-through glowing skin for jellyfish."""
    m = bpy.data.materials.new(name); n = N(m); fc = n.new('ShaderNodeLayerWeight', .35, out=1); nz = n.new('ShaderNodeSeparateXYZ', n.new('ShaderNodeNewGeometry', out=1), out=2); g, t = n.attr('glow'), n.attr('tip')
    a = n.m('ADD', n.m('ADD', body, n.m('MULTIPLY', n.m('POWER', fc, 1.8), rim)), n.m('MULTIPLY', g, .75))
    if fade: a = n.m('MULTIPLY', a, n.m('POWER', n.m('SUBTRACT', 1.02, t), .8))
    e = n.new('ShaderNodeEmission', n.mix(n.m('MINIMUM', g, 1.), lin(col), lin(glowcol)), n.m('MULTIPLY', n.m('ADD', n.m('ADD', .55, n.m('MULTIPLY', n.m('MAXIMUM', nz, 0.), .5)), n.m('MULTIPLY', g, 1.6)), k))
    n.t.links.new(n.new('ShaderNodeMixShader', n.m('MINIMUM', a, 1.), n.new('ShaderNodeBsdfTransparent'), e), n.t.nodes['Material Output'].inputs[0]); return m

def bubblemat():
    m = bpy.data.materials.new('bubble'); n = N(m); fc = n.new('ShaderNodeLayerWeight', .5, out=1); nn = n.new('ShaderNodeNewGeometry', out=1); d = n.new('ShaderNodeVectorMath', nn, tuple(norm(np.array([-.45, -.65, .62]))), out=1, operation='DOT_PRODUCT'); nz = n.new('ShaderNodeSeparateXYZ', nn, out=2)
    a = n.m('ADD', n.m('MULTIPLY', n.m('POWER', fc, 3.), .75), n.m('ADD', .05, n.remap(d, .955, .985))); e = n.new('ShaderNodeEmission', lin('#c4fff6'), n.m('ADD', n.m('ADD', .55, n.m('MULTIPLY', nz, .4)), n.m('MULTIPLY', n.remap(d, .955, .985), 3.)))
    n.t.links.new(n.new('ShaderNodeMixShader', n.m('MINIMUM', a, 1.), n.new('ShaderNodeBsdfTransparent'), e), n.t.nodes['Material Output'].inputs[0]); return m

# ---------- water ----------
def water(u, v):
    """Colour of endless water in each direction, linear. v goes up."""
    vs = [0, .2, .4, .6, .78, .9, 1]; c = np.stack([np.interp(v, vs, k) for k in ([.001, .001, .002, .004, .011, .035, .08], [.012, .028, .064, .122, .205, .35, .52], [.026, .050, .096, .160, .245, .36, .50])], -1)
    d = np.hypot((u - SHAFT[0]) * 1.15, (v - SHAFT[1]) * .8); g = np.exp(-(d / .25) ** 2)[..., None]; side = 1 - .5 * sstep(.2, .62, np.abs(u - SHAFT[0]))[..., None]
    return c * side * (.72 + .5 * np.exp(-(d / .7) ** 2)[..., None]) + g * np.array([.42, 1.15, .98]) * 1.15

def add_water(d0=10., L=25.):
    """World colour plus distance haze in every material."""
    n = 256; u, v = np.meshgrid((np.arange(n) + .5) / n, (np.arange(n) + .5) / n); im = bpy.data.images.new('water', n, n, float_buffer=True, is_data=True); im.pixels.foreach_set(np.dstack([water(u, v), np.ones((n, n))]).astype('f').ravel()); im.pack()
    def tex(h): return h.new('ShaderNodeTexImage', h.new('ShaderNodeTexCoord', out=5), image=im, extension='EXTEND', interpolation='Cubic')
    for m in bpy.data.materials:
        if m.name.startswith('_') or not m.node_tree: continue
        h = N(m); o = h.t.nodes['Material Output']; s = o.inputs[0].links[0].from_socket; d = h.new('ShaderNodeCameraData', out=1); f = h.m('SUBTRACT', 1., h.m('EXPONENT', h.m('DIVIDE', h.m('MAXIMUM', h.m('SUBTRACT', d, d0), 0.), -L))); f = h.m('MULTIPLY', h.m('MULTIPLY', f, .5 if m.name.startswith(('creamsafe', 'brass', 'gold', 'darkin')) else 1.), h.new('ShaderNodeLightPath'))      # the safe stays clear, it is the landmark
        clear = m.name.startswith(('jelly', 'bubble')); e = h.new('ShaderNodeEmission', tex(h), 1.)
        if clear: mix = s.node; e = h.new('ShaderNodeMixShader', mix.inputs[0].links[0].from_socket, h.new('ShaderNodeBsdfTransparent'), e)
        h.t.links.new(h.new('ShaderNodeMixShader', f, s, e), o.inputs[0])
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; h = N(w); z = h.new('ShaderNodeSeparateXYZ', h.new('ShaderNodeTexCoord'), out=2); rp = h.t.nodes.new('ShaderNodeValToRGB'); h.t.links.new(h.remap(z, -1, 1), rp.inputs[0]); el = rp.color_ramp.elements
    el[0].position, el[0].color = .2, (.05, .03, .17, 1); el[1].position, el[1].color = .95, (.10, .80, .88, 1); k = el.new(.5); k.color = (.02, .13, .25, 1)
    a, b = h.new('ShaderNodeBackground', rp.outputs[0], .36), h.new('ShaderNodeBackground', tex(h), 1.); h.t.links.new(h.new('ShaderNodeMixShader', h.new('ShaderNodeLightPath'), a, b), h.t.nodes['World Output'].inputs[0])

def caustics(o, scale=38):
    """Dancing light net projected by a spot light."""
    d = o.data; d.use_nodes = True; h = N(d); e = next(x for x in h.t.nodes if x.type == 'EMISSION'); tc = h.t.nodes.new('ShaderNodeTexCoord'); s = h.t.nodes.new('ShaderNodeSeparateXYZ'); h.t.links.new(tc.outputs['Normal'], s.inputs[0])
    p = h.new('ShaderNodeCombineXYZ', h.m('DIVIDE', s.outputs[0], s.outputs[2]), h.m('DIVIDE', s.outputs[1], s.outputs[2])); nz = h.t.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale * .8; h.t.links.new(p, nz.inputs['Vector']); tot = None
    for k, sc in enumerate((scale, scale * 1.7)):
        q = h.new('ShaderNodeVectorMath', p, h.new('ShaderNodeVectorMath', nz.outputs[1], None, None, .9 / scale, operation='SCALE'), operation='ADD'); q = h.new('ShaderNodeVectorMath', q, (k * 3.3, k * 1.7, 0), operation='ADD'); vo = h.t.nodes.new('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = sc; h.t.links.new(q, vo.inputs['Vector'])
        l = h.m('POWER', h.remap(vo.outputs[0], 0., .26, 1., 0.), 2.2); tot = l if tot is None else h.m('ADD', tot, h.m('MULTIPLY', l, .6))
    h.t.links.new(h.m('ADD', .12, h.m('MULTIPLY', tot, 2.6)), e.inputs[1])

# ---------- the scene ----------
def height(x, y):
    p = np.stack([x, y, x * 0], -1); ax = np.abs(x + .5 * noise(p * .2, 3)); mound = sstep(3.9, 7.5, ax) * sstep(7, 11, y) * (1.5 + 1.3 * fbm(p * .22, 3, 11)) * (1 - .6 * sstep(17, 30, y)); front = sstep(1.5, 3.4, ax) * (1 - sstep(6.5, 8.5, y)) * .35
    far = sstep(20, 70, y) * (.9 + 2.2 * fbm(p * .07, 4, 5)); rip = np.sin((y * 1.0 + .35 * x + 1.1 * noise(p * .45, 8)) * 9) * .045 * (1 - sstep(12, 30, y)) * (.35 + .65 * sstep(-.3, .3, noise(p * .3, 21))) * (1 - .8 * sstep(4, 7, ax))
    return mound + front + far + rip + .10 * fbm(p * .6, 4, 2) - .02

def sample(o, n, seed, up=.2, toward=None):
    """Random points on a mesh with normals, favouring tops and sides that face the camera."""
    me = o.data; k = len(me.polygons); C, Nn, A = np.empty(k * 3), np.empty(k * 3), np.empty(k); me.polygons.foreach_get('center', C); me.polygons.foreach_get('normal', Nn); me.polygons.foreach_get('area', A); C, Nn = C.reshape(-1, 3), Nn.reshape(-1, 3)
    w = A * np.clip(np.maximum(Nn[:, 2] - up, 0) * 2 + np.maximum(-Nn[:, 1], 0) * .5, 0, 2) * (Nn[:, 1] < .5); r = np.random.default_rng(seed); i = r.choice(k, n, p=w / w.sum()); return C[i], Nn[i]

def plant(src, p, s, rz=0, nrm=None, lean=.5, tilt=(0, 0)):
    o = bpy.data.objects.new(src.name, src.data); bpy.context.collection.objects.link(o)
    o.location = p; o.scale = (s, s, s); q = Vector((0, 0, 1)).rotation_difference(Vector(norm(np.array([0, 0, 1.]) * (1 - lean) + np.asarray(nrm) * lean)) if nrm is not None else Vector((tilt[0], tilt[1], 1)).normalized()); o.rotation_mode = 'QUATERNION'
    from mathutils import Quaternion; o.rotation_quaternion = q @ Quaternion((0, 0, 1), rz); return o

def bake(o, kind, **kw):
    """Run one modifier and keep the result, so copies can share the mesh."""
    q = o.modifiers.new('m', kind)
    for k, v in kw.items(): setattr(q, k, v)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data = me; return o

def rockify(centres, voxel, seed, m, rough=1.0, name='rock'):
    """Union of stretched balls, remeshed and carved by noise."""
    V, F = ball(40, 60); parts = [(V * np.array(s) + np.array(c), F, V[:, 2] * 0) for c, s in centres]; o = bake(mk(parts, m, name), 'REMESH', mode='VOXEL', voxel_size=voxel); me = o.data; me.materials.clear(); me.materials.append(m); k = len(me.vertices); P, Q = np.empty(k * 3), np.empty(k * 3); me.vertices.foreach_get('co', P); me.vertices.foreach_get('normal', Q); P, Q = P.reshape(-1, 3), Q.reshape(-1, 3)
    d = (fbm(P * .28, 3, seed) * 1.5 + (fbm(P * [.55, .55, .8], 5, seed + 9, True) - .45) * 1.0 + np.round(fbm(P * [.3, .3, .9], 2, seed + 4) * 5) / 5 * .35) * rough; P = P + Q * d[:, None]; me.vertices.foreach_set('co', P.astype('f').ravel()); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.update(); return o

def safe(mats):
    """Bank safe, 1.8 wide and 2 tall, door hinged right and ajar. Returns its root."""
    cream, br, dark, gold = mats; root = bpy.data.objects.new('safe', None); bpy.context.collection.objects.link(root); objs = []; W, D, H = 1.8, 1.5, 2.0
    def add(o, par=None): o.parent = par or root; objs.append(o); return o
    body = box((W, D, H), (0, 0, H / 2), 0, cream); cut = box((W - .44, D, H - .44), (0, -.22, H / 2), 0, dark); b = body.modifiers.new('c', 'BOOLEAN'); b.object = cut; b.solver = 'EXACT'; v = body.modifiers.new('v', 'BEVEL'); v.width = .05; v.segments = 4; v.limit_method = 'ANGLE'; cut.hide_render = True; cut.hide_viewport = True; add(body); add(cut)
    add(box((W - .46, .03, H - .46), (0, D / 2 - .25, H / 2), .005, dark))
    for sx in (-1, 1):
        for sz in (0, 1):
            for sy in (-1, 1): add(box((.34, .34, .34), (sx * (W / 2 - .12), sy * (D / 2 - .12), H / 2 + (sz * 2 - 1) * (H / 2 - .12)), .06, br))
        for sy in (-1, 1): add(lathe([(0, -.16), (.12, -.16), (.15, -.1), (.1, -.02), (.13, .03)], (sx * .68, sy * .5, 0), br, 32))
        add(box((.05, .03, H - .7), (sx * (W / 2 - .11), -D / 2 - .01, H / 2), .01, br))
    add(box((W - .7, .03, .05), (0, -D / 2 - .01, H - .11), .01, br)); add(box((W - .7, .03, .05), (0, -D / 2 - .01, .11), .01, br)); add(box((W - .5, D - .5, .04), (0, .05, 1.12), .01, br))
    hinge = bpy.data.objects.new('hinge', None); bpy.context.collection.objects.link(hinge); hinge.parent = root; hinge.location = (W / 2 - .2, -D / 2 - .03, H / 2); hinge.rotation_euler[2] = math.radians(62); w, h = W - .42, H - .42; cx = -w / 2
    def dr(o): return add(o, hinge)
    dr(box((w, .2, h), (cx, 0, 0), .05, cream)); dr(box((w - .14, .1, h - .14), (cx, .13, 0), .03, br)); dr(box((w - .2, .03, h - .2), (cx, -.105, 0), .012, br)); dr(box((w - .26, .04, h - .26), (cx, -.112, 0), .015, cream))
    for z in (-.45, 0, .45): c = lathe([(0, -.05), (.045, -.05), (.05, 0), (.045, .05), (0, .05)], (cx - w / 2 - .04, .1, z), br, 20); c.rotation_euler[1] = math.pi / 2; c.scale = (1, 1, 2); dr(c)
    for z in (-.55, .55): dr(lathe([(0, -.13), (.06, -.13), (.06, .13), (0, .13)], (.03, -.05, z), br, 24))
    hub = bpy.data.objects.new('hub', None); bpy.context.collection.objects.link(hub); hub.parent = hinge; hub.location = (cx, -.13, -.1); hub.rotation_euler[0] = math.pi / 2; hub.rotation_euler[1] = .3
    add(lathe([(0, 0), (.3, 0), (.3, .02), (.26, .035), (.1, .04), (.1, .16), (.07, .2), (0, .21)], (0, 0, 0), br, 48), hub); a = np.linspace(0, math.tau, 49); o = mk(tube(np.c_[.34 * np.cos(a), .34 * np.sin(a), a * 0 + .16], .034, 12, None, False), br); add(o, hub)
    for k in range(5): a = k * math.tau / 5; p = np.array([math.cos(a), math.sin(a), 0]); add(mk(tube([p * .06 + [0, 0, .15], p * .46 + [0, 0, .16]], [.024, .02], 10), br), hub); s = lathe([(0, -.05), (.04, -.035), (.05, 0), (.04, .035), (0, .05)], tuple(p * .48 + [0, 0, .16]), br, 20); add(s, hub)
    dl = lathe([(0, 0), (.13, 0), (.13, .03), (.11, .05), (.05, .055), (.04, .09), (0, .095)], (cx, -.13, .47), br, 40); dl.rotation_euler[0] = math.pi / 2; dr(dl)
    r = np.random.default_rng(4); coin = lathe([(0, 0), (.1, 0), (.105, .006), (.105, .024), (.1, .03), (.085, .03), (.082, .024), (0, .024)], (0, 0, 0), gold, 28); coin.location = (0, 0, -900)
    for lvl, n, hh in ((.24, 190, .62), (1.15, 90, .3)):
        for k in range(n):
            x, y = r.uniform(-.6, .6), r.uniform(-.55, .4); z = lvl + hh * (1 - (x / .75) ** 2) * (.45 + .55 * (y + .55)) * r.uniform(.75, 1); c = plant(coin, (x, y, z), 1, 0, None, 0, tuple(r.normal(0, .35, 2))); c.parent = root
        add(box((1.3, .9, hh * .4), (0, .12, lvl + hh * .15), .1, gold))
    return root, coin

def build():
    global SRC
    s = scene(SIZE, SIZE, 160, look='AgX - Punchy'); r = s.render; r.resolution_percentage = int(os.environ.get('PCT', 100 if FINAL else 25)); bd = os.environ.get('CROP')
    if bd: r.use_border = True; r.border_min_x, r.border_max_y, r.border_max_x, r.border_min_y = [float(q) if k % 2 == 0 else 1 - float(q) for k, q in enumerate(bd.split(','))]
    c = bpy.data.cameras.new('cam'); o = bpy.data.objects.new('cam', c); bpy.context.collection.objects.link(o)
    o.location = (0, 0, CZ); o.rotation_euler = (math.pi / 2, 0, 0); c.lens = LENS; c.shift_y = .1; c.clip_end = 900; s.camera = o; c.dof.use_dof = True; c.dof.focus_distance = 14; c.dof.aperture_fstop = .9; s.cycles.max_bounces = 3; s.cycles.transparent_max_bounces = 24; s.cycles.sample_clamp_indirect = 4; s.cycles.adaptive_threshold = .05; s.cycles.adaptive_min_samples = 12
    s.cycles.samples = int(os.environ.get('SPP', 48 if FINAL else 14)); r.use_persistent_data = False; R = np.random.default_rng(12)
    # materials
    M = dict(pink=coral('pink', '#8e1f5a', '#ff8fb8', .5, '#ff7fc0'), orange=coral('orange', '#b8351c', '#ffb066', .35, '#ff9a4a'), violet=coral('violet', '#3f2a9a', '#b99bff', .8, '#9d8bff'), teal=coral('tealc', '#0c6a70', '#8dffe6', 1.0, '#4dffd8'), yellow=coral('yellow', '#b97a12', '#ffe98a', .25, '#ffd960'), red=coral('red', '#8c1226', '#ff6a5a', .3, '#ff5a4a'), cream=coral('creamc', '#a87a68', '#fff0dc', .3, '#c8fff0'), blue=coral('bluec', '#12408f', '#6fd0ff', 1.1, '#4fc8ff'), lime=coral('lime', '#3a7a2a', '#d8ff8a', .5, '#b8ff6a'), magenta=coral('magenta', '#7a0f6e', '#ff6ae0', .8, '#ff5ae8'))
    kelpm = coral('kelp', '#1e4a2c', '#9fbf4a', .12, '#9fe070', bump=.2); rock = rockmat('rock'); cliffm = rockmat('cliffrock', '#62808c', '#223750', pinks=.65); sea = sandmat(); marble = stone('marble', '#efe6d6', '#8f8a90', .35); oldm = stone('oldmarble', '#cfd4cc', '#7d8a90', .75, .6)
    br = brass(); inlay = mat('inlay', '#e0a63c', .3, 1, emit=.3, bump=.1, bump_scale=14); creamE = stone('creamsafe', '#fff0d2', '#efd9ae', .22, .12); N(creamE).set('Roughness', .32); N(creamE).set('Coat Weight', .6); dark = mat('darkin', '#1a120c', .8); gold = mat('gold', '#ffd638', .25, 1, emit=.22, bump=.1, bump_scale=10)
    # seabed
    n = 440; yy = 2.2 * (150 / 2.2) ** np.linspace(0, 1, n); uu = np.linspace(-1, 1, n); Y, U = np.meshgrid(yy, uu, indexing='ij'); X = U * (Y * .8 + 2); mk((np.stack([X, Y, height(X, Y)], -1).reshape(-1, 3), grid(n, n, False), X.ravel() * 0), sea, 'seabed')
    # library
    far = lambda o: (setattr(o, 'location', (0, 0, -900)), o)[1]; lib = lambda f, m, k, *a, **kw: [far(mk(f(q * 7 + 3, *a, **kw), M[m] if isinstance(m, str) else m, f.__name__)) for q in range(k)]
    SRC = S = dict(stag_p=lib(staghorn, 'pink', 2), stag_c=lib(staghorn, 'cream', 2, 9, 3, .7, .06, 1.1), stag_b=lib(staghorn, 'blue', 2, 8, 3, .6, .05, 1.0), stag_o=lib(staghorn, 'orange', 2, 6, 3, .8, .095, .9), fan_m=lib(fan, 'magenta', 2), fan_o=lib(fan, 'red', 2), fan_v=lib(fan, 'violet', 1), sp_v=lib(sponge, 'violet', 2), sp_y=lib(sponge, 'yellow', 2, 7, 1.2, .17), sp_t=lib(sponge, 'teal', 1, 5, 1.5, .16), barrel=lib(sponge, 'orange', 1, 1, 1.25, .55, .07, 22),
        ruf_g=lib(ruffle, 'lime', 2), ruf_p=lib(ruffle, 'magenta', 1), ruf_t=lib(ruffle, 'teal', 1), brain=lib(brain, 'yellow', 1) + lib(brain, 'lime', 1), bub=lib(bubblecoral, 'teal', 1) + lib(bubblecoral, 'pink', 1), anem=lib(anemone, 'pink', 1) + lib(anemone, 'teal', 1) + lib(anemone, 'violet', 1), table=lib(table, 'orange', 1) + lib(table, 'violet', 1), grass=lib(grass, 'lime', 1) + lib(grass, 'teal', 1), kelp=lib(kelp, kelpm, 3), star=lib(star, 'red', 1) + lib(star, 'orange', 1))
    for k in ('ruf_g', 'ruf_p', 'ruf_t'):
        for o in S[k]: bake(o, 'SOLIDIFY', thickness=.022)
    pick = lambda k: S[k][R.integers(len(S[k]))]
    def put_(k, x, y, sc, tilt=(0, 0), rz=None, i=None, dz=0): return plant(S[k][i] if i is not None else pick(k), (x, y, float(height(np.array([x]), np.array([y]))[0]) - .03 + dz), sc, R.uniform(0, 6.28) if rz is None else rz, None, 0, tilt)
    # the bank's old marble floor: where the vault stands
    cy, R0 = 12.1, 3.45
    d = lathe([(0, .30), (3.34, .30), (3.41, .285), (R0, .24), (R0, .10), (3.49, .08), (3.84, .08), (3.91, .065), (3.95, .02), (3.95, -.5)], (0, cy, .14), marble, 256)
    for r0, r1 in ((1.14, 1.29), (2.71, 2.87)): lathe([(r0, .2), (r0, .318), (r0 + .02, .326), (r1 - .02, .326), (r1, .318), (r1, .2)], (0, cy, .14), inlay, 200)
    for k in range(16):                               # brass rays between the rings
        a = (k + .5) / 16 * math.tau; q = box((1.2, .05, .05), (1.99 * math.cos(a), cy + 1.99 * math.sin(a), .437), .012, inlay, (0, 0, a))
    n = 200; u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n), indexing='ij'); rr = np.hypot(u, v); X, Yy = u * 4.1, cy + v * 4.1; p = np.stack([X, Yy, X * 0], -1); dr = .255 + .24 * fbm(p * .5, 4, 77) + .05 * sstep(.4, .8, rr) - .5 * sstep(.76, .95, rr) + .01 * np.sin((Yy + .3 * X + noise(p * .6, 8)) * 13)
    mk((np.stack([X, Yy, dr + .12], -1).reshape(-1, 3), grid(n, n, False), X.ravel() * 0), sea, 'drift')
    left = ['stag_p', 'stag_p', 'sp_v', 'sp_v', 'ruf_p', 'fan_m', 'anem', 'stag_c', 'stag_b', 'sp_t', 'bub', 'grass']; right = ['stag_o', 'stag_o', 'sp_y', 'sp_y', 'fan_o', 'table', 'brain', 'stag_c', 'ruf_t', 'sp_t', 'bub', 'grass']
    # reef rocks
    rocks = [rockify([((-7.6, 15, .4), (2.6, 2.2, 1.9)), ((-5.9, 13.6, .1), (1.5, 1.3, 1.1)), ((-9.5, 17, 1.2), (2.4, 2, 3)), ((-6.9, 17.5, .6), (1.8, 1.6, 2.3))], .09, 3, rock, .5), rockify([((7.9, 15, .6), (2.5, 2.2, 2.0)), ((6.0, 13.8, .1), (1.4, 1.2, 1.0)), ((10, 17.5, 1.5), (2.8, 2, 3.4))], .09, 8, rock, .5),
        rockify([((-3.9, 6.6, -.1), (1.3, .9, .8)), ((-3.1, 7.3, -.2), (.7, .6, .5))], .04, 5, rock, .3), rockify([((3.8, 6.5, -.1), (1.2, .9, .9)), ((3.0, 7.4, -.2), (.7, .6, .5))], .04, 6, rock, .3)]
    cliff = rockify([((14.5, 30, 2), (6, 5, 7)), ((14.8, 31, 9), (5.2, 4.5, 6)), ((15, 31, 16), (5.6, 4.5, 6)), ((16, 32, 23), (6, 4, 6)), ((9.6, 29.5, 10.6), (4.2, 2.6, 2.6)), ((6.4, 28.4, 11.7), (4.2, 2.5, 1.5)), ((3.9, 27.9, 12.3), (3.1, 2.3, .95)), ((11, 30, 7), (2.8, 2.4, 3)), ((10.5, 27.5, 0), (3, 2, 2.5))], .14, 21, cliffm, .85, 'cliff')
    lw = rockify([((-17.5, 33, 0), (7, 5, 3)), ((-22, 36, 6), (6, 5, 9)), ((-8, 35, -.5), (5, 4, 2.2))], .16, 31, cliffm, .8, 'left')
    for k, (px, d, h, w) in enumerate([(.335, 47, 8.5, 2.2), (.40, 58, 5.5, 3), (.50, 66, 9.5, 3), (.60, 50, 6, 2.6), (.24, 52, 15, 3.4), (.455, 76, 6, 5), (.68, 58, 13, 3.4), (.565, 78, 13, 3.4)]):
        x = at(px, .5, d)[0]; rockify([((x, d, 0), (w * 1.5, w, h * .45)), ((x + w * .2, d, h * .4), (w, w * .8, h * .5)), ((x - w * .15, d, h * .8), (w * .55, w * .5, h * .33))], .4, 50 + k, cliffm, 1.3, 'spire')
    # sunken bank front, far left
    def column(x, y, h, rad=.62, z0=1.6):
        th = np.arange(160) / 160 * math.tau; s = np.linspace(0, 1, 50); rr = rad * (1 - .14 * s ** 1.6)[:, None] * (1 - .085 * np.abs(np.sin(th * 10))[None] ** .7); V = np.stack([x + rr * np.cos(th), y + rr * np.sin(th), np.repeat((z0 + s * h)[:, None], 160, 1)], -1).reshape(-1, 3); V += (fbm(V * .9, 4, 9)[:, None] * .12) * norm((V - [x, y, 0]) * [1, 1, 0]); mk((V, grid(50, 160), V[:, 2] * 0), oldm, 'column')
        lathe([(0, 0), (rad * 1.5, 0), (rad * 1.5, .25), (rad * 1.35, .3), (rad * 1.35, .42), (rad * 1.1, .6), (rad, .62)], (x, y, z0 - .1), oldm, 64); return z0 + h
    xs = [-15.4, -12.8, -10.2, -7.6]; hs = [8.2, 8.2, 8.2, 4.6]
    for x, h in zip(xs, hs): top = column(x, 32, h)
    for x in xs[:3]: lathe([(.5, 0), (.62, .1), (.9, .35), (.95, .45), (0, .45)], (x, 32, 9.75), oldm, 64); box((2.1, 2.1, .3), (x, 32, 10.3), .06, oldm)
    for z, h, w in ((10.8, .7, 1.7), (11.5, .7, 1.5), (12.05, .4, 2.3)): box((7.6 - (z > 11) * .9 - (z > 12) * .8, w, h), (-13.1 - (z > 11) * .45 - (z > 12) * .3, 32, z), .1, oldm, (0, .012, 0))
    pz = np.array([[-17.4, 12.2], [-10.7, 12.2], [-12.0, 13.4], [-13.4, 14.5], [-15.1, 14.1]]); V = np.array([(x, 31.1 + k * 1.8, z) for k in (0, 1) for x, z in pz]); me = bpy.data.meshes.new('ped'); me.from_pydata(V.tolist(), [], [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)] + [(k, k + 5, (k + 1) % 5 + 5, (k + 1) % 5) for k in range(5)]); q = bpy.data.objects.new('ped', me); bpy.context.collection.objects.link(q); put(q, oldm, False); b = q.modifiers.new('b', 'BEVEL'); b.width = .12; b.segments = 3
    for z, w in ((1.2, 11), (.8, 12), (.4, 13)): box((w, 5 + (1.2 - z) * 2, .42), (-11.4, 32, z), .07, oldm)
    dr = column(-5.6, 27.5, 2.6, .6, 0); bpy.context.collection.objects[-1]
    # safe on the ledge, gold inside
    root, coin = safe((creamE, br, dark, gold)); p = at(.628, .208, 27.3); root.location = p; root.scale = (1.95,) * 3; root.rotation_euler = (math.radians(5), math.radians(-6), math.radians(-14)); bpy.context.view_layer.update()
    for q, e, sz in (((0, -.25, .95), 150, .4), ((-.3, -1.4, .7), 90, .6), ((0, -.1, 1.55), 45, .3)): L = light('POINT', tuple(root.matrix_world @ Vector(q)), energy=e, color='#ffc648', size=sz)
    # little strongbox spilling coins, right of the floor
    for k in range(70):
        a = R.uniform(0, 6.28); q = abs(R.normal(0, .62)); x, y = 4.75 + q * math.cos(a), 11.9 + q * .7 * math.sin(a); plant(coin, (x, y, float(height(np.array([x]), np.array([y]))[0]) + .05 + .18 * math.exp(-q * q * 5) * R.uniform(.2, 1)), 1.15, 0, None, 0, tuple(R.normal(0, .5, 2)))
    for k in range(26): a = R.uniform(0, 6.28); q = R.uniform(1.5, 3.1); plant(coin, (q * math.cos(a), cy + q * math.sin(a), .47), 1.0, 0, None, 0, tuple(R.normal(0, .22, 2)))
    # corals on the rocks
    small = ['stag_p', 'stag_c', 'stag_b', 'stag_o', 'sp_v', 'sp_y', 'sp_t', 'ruf_g', 'ruf_p', 'ruf_t', 'brain', 'bub', 'anem', 'table', 'fan_m', 'fan_o', 'grass']
    def cover(o, n, seed, lo, hi, kinds=small, up=.15, keep=None):
        P, Q = sample(o, n * 3, seed, up); done = []
        for p, q in zip(P, Q):
            if len(done) >= n: break
            if keep and not keep(p): continue
            sc = R.uniform(lo, hi) * R.uniform(.7, 1.2)
            if any(np.linalg.norm(p - a) < (sc + b) * .42 for a, b in done): continue
            done.append((p, sc)); k = kinds[R.integers(len(kinds))]; plant(pick(k), p - q * .04 * sc, sc * (.6 if k in ('brain', 'bub') else .8 if k == 'anem' else 1), R.uniform(-.5, .5) if k.startswith('fan') else R.uniform(0, 6.28), q, .65 if k not in ('fan_m', 'fan_o') else .35)
    cover(rocks[0], 46, 1, .45, .95, left); cover(rocks[1], 46, 2, .45, .95, right); cover(rocks[2], 16, 3, .22, .42, ['bub', 'ruf_p', 'anem', 'stag_b', 'sp_y', 'brain', 'ruf_g']); cover(rocks[3], 16, 4, .22, .42, ['bub', 'ruf_t', 'anem', 'stag_p', 'fan_o', 'brain', 'table'])
    cover(cliff, 170, 5, .7, 1.7, right + ['sp_v', 'fan_m', 'ruf_p'], keep=lambda p: p[2] > -1 and not (1.2 < p[0] < 6.2 and p[2] > 12.2)); cover(lw, 70, 6, .8, 1.6, left, keep=lambda p: abs(p[1] - 32) > 3 or p[0] < -20)
    for x, z in ((-15.3, 12.3), (-11.1, 12.3), (-9.5, 10.5), (-7.6, 6.3), (-5.6, 2.6), (-16.7, 11.3), (-8.4, 1.5), (-14.1, 1.5), (-11.6, 1.5)): k = left[R.integers(len(left))]; plant(pick(k), (x, 31.2, z), R.uniform(.7, 1.3) * (.5 if k in ('brain', 'bub') else 1), R.uniform(0, 6) if k[0] != 'f' else 0)
    # hero corals, placed by hand: kind, x, y, size
    for k, x, y, sc, i in [('fan_m', -6.6, 14.2, 2.0, 0), ('stag_p', -5.3, 12.7, 1.15, 0), ('sp_v', -7.3, 12.6, 1.5, 0), ('ruf_g', -4.6, 11.6, .8, 0), ('table', -8.6, 13.4, 1.5, 0), ('anem', -4.35, 13.4, .9, 0), ('brain', -5.6, 11.4, .62, 0), ('stag_b', -6.5, 11.3, .9, 0), ('barrel', -9.0, 12.2, 1.2, 0), ('bub', -4.1, 10.8, .36, 0),
        ('fan_o', 6.9, 14.6, 2.1, 0), ('sp_y', 5.7, 13.3, 1.0, 1), ('stag_o', 7.5, 12.7, 1.3, 0), ('ruf_p', 6.0, 11.4, .85, 0), ('anem', 4.5, 13.7, .95, 1), ('table', 8.7, 13.6, 1.5, 1), ('stag_c', 4.9, 10.7, .62, 0), ('bub', 7.1, 11.3, .55, 1), ('sp_t', 8.2, 11.9, 1.3, 0), ('brain', 6.6, 10.4, .5, 1), ('fan_v', 9.3, 12.9, 1.7, 0),
        ('stag_p', -2.75, 6.2, .55, 1), ('anem', -2.3, 6.9, .42, 2), ('fan_o', -3.3, 7.3, .95, 1), ('ruf_t', -2.0, 5.7, .33, 0), ('stag_c', 2.7, 6.2, .5, 1), ('ruf_g', 2.15, 6.8, .38, 1), ('fan_m', 3.3, 7.4, .95, 1), ('bub', 2.0, 5.8, .2, 0), ('bub', -1.72, 6.6, .17, 1), ('stag_b', -1.62, 6.05, .24, 0), ('ruf_p', -1.95, 7.5, .22, 0), ('anem', 1.72, 6.5, .22, 0), ('stag_o', 1.95, 7.3, .3, 0), ('ruf_t', 1.5, 5.75, .15, 0), ('anem', -4.1, 19.5, .8, 1), ('stag_p', -4.9, 21, .9, 0), ('fan_m', -5.2, 23, 1.3, 1), ('ruf_t', 4.7, 20.5, .8, 0), ('stag_o', 5.2, 22.5, 1.1, 1), ('sp_y', 4.3, 23.5, .8, 0), ('star', -1.2, 7.9, .5, 0), ('star', 1.7, 8.0, .45, 1), ('star', -2.6, 9.3, .5, 1)]:
        put_(k, x, y, sc, i=i % len(S[k]), rz=R.uniform(-.45, .45) if k.startswith('fan') else None)
    for k in range(90):
        sd = R.choice([-1, 1]); y = R.uniform(8.5, 24); x = sd * R.uniform(4.2 + max(0, y - 14) * .25, 5 + y * .45); q = left if sd < 0 else right; put_(q[R.integers(len(q))], x, y, R.uniform(.3, .75))
    for k in range(40): sd = R.choice([-1, 1]); y = R.uniform(7.5, 20); put_('grass', sd * R.uniform(4, 8), y, R.uniform(.4, 1.0))
    for x, y, sc, i in [(-9.6, 19, .8, 0), (-10.6, 20, .95, 1), (-8.7, 21, .7, 2), (-12, 22, 1.05, 0), (-3.95, 6.9, .42, 1), (11.6, 20, .9, 2), (10.4, 21.5, .8, 1), (4.05, 7.0, .4, 0)]: put_('kelp', x, y, sc, i=i)
    V, F = ball(24, 36)                               # pebbles
    for k in range(3): S[f'peb{k}'] = [far(mk((V * (1 + .35 * fbm(V * 1.2, 3, k)[:, None]) * [1, .8, .55], F, V[:, 2] * 0), rock, 'pebble'))]
    for k in range(170):
        sd = R.choice([-1, 1]); y = R.uniform(5, 19); x = sd * (R.uniform(1.9, 6) if y < 8.3 else 3.8 + abs(R.normal(0, 1.2))); put_(f'peb{k % 3}', x, y, abs(R.normal(0, .1)) + .03)
    # creatures
    J = [(ghost('jelly_a', '#ff7fd0', '#ffd0f4', .14, .8, 1.25), ghost('jelly_ai', '#ff5ac0', '#ffe0a0', .2, .6, 1.5), ghost('jelly_as', '#ff9ae0', '#ffe0ff', .22, .5, 1.1, True)), (ghost('jelly_b', '#5ab4ff', '#c8fbff', .14, .8, 1.25), ghost('jelly_bi', '#7a8cff', '#d8f0ff', .2, .6, 1.5), ghost('jelly_bs', '#8fd8ff', '#e8ffff', .22, .5, 1.1, True))]
    for k, (px, py, d, sc, c, tx, ty) in enumerate([(.062, .33, 14, .95, 0, .25, -.1), (.262, .265, 22, .8, 1, -.2, -.1), (.165, .245, 24, .5, 0, .3, 0), (.845, .40, 16, .95, 1, -.3, -.1), (.945, .27, 20, .9, 0, .2, 0), (.90, .565, 19, .5, 0, .3, .1), (.315, .105, 30, .7, 0, .2, 0), (.335, .44, 32, .5, 0, -.3, 0), (.745, .50, 30, .5, 1, .2, 0)]):
        p = at(px, py, d)
        for pr, m in zip(jelly(k + 2), J[c]): o = mk(pr, m, 'jelly'); o.location = p; o.scale = (sc,) * 3; o.rotation_euler = (ty, tx, k * 1.3); o.visible_shadow = False
        light('POINT', tuple(p - [0, .2, .4 * sc]), energy=130 * sc, color='#ff8fd8' if c == 0 else '#7fd0ff', size=.7)
    fm = coral('fishy', '#ffc832', '#ff4424', .0, bump=0, hue=.0); fl = coral('lantern', '#16324f', '#3f7fae', 3.2, '#6ffff0', bump=0); f1, f2 = far(mk(fish(), fm, 'fish')), far(mk(fish(.19), fl, 'fish2'))
    V, F = ball(12, 16); E = {q: far(mk([(V * r * [1, .45, 1] + [.135 - (1 - t) * .004, k * w, .035], F, V[:, 2] * 0 + t, V[:, 2] * 0) for k in (-1, 1) for r, w, t in ((.058, wd, 1), (.038, wd + .014, 0))], coral('eyes' + q.name, '#04060a', '#f2fbff', 0, bump=0, rough=.15, hue=0), 'eyes')) for q, wd in ((f1, .092), (f2, .066))}
    def swim(src, p, sc, yaw, pitch=0):
        for q in (src, E[src]): o = bpy.data.objects.new('f', q.data); bpy.context.collection.objects.link(o); o.location = p; o.scale = (sc,) * 3; o.rotation_euler = (0, pitch, yaw)
    for k in range(34): t = k / 34; a = t * 5 + R.normal(0, .12); swim(f2, at(.355 + .10 * math.cos(a) + R.normal(0, .012), .30 + .035 * math.sin(a) + R.normal(0, .010), 36 + 5 * math.sin(a)), R.uniform(.55, .8), R.normal(.25, .2) + (math.pi if math.sin(a) > 0 else 0), R.normal(0, .1))
    for px, py, d, sc, yaw in [(.185, .585, 11.5, .5, 3.35), (.235, .555, 12.3, .42, 3.5), (.145, .545, 12.8, .44, 3.2), (.80, .60, 11.8, .46, -.2), (.765, .575, 12.6, .38, -.35), (.865, .515, 15, .5, .15), (.275, .645, 11.2, .34, 3.3), (.07, .60, 12, .45, .2)]: swim(f1, at(px, py, d), sc, yaw, R.normal(0, .1))
    for px, py, d, sc, yaw in [(.91, .635, 10.5, .42, .1), (.955, .655, 10.2, .36, .3), (.03, .43, 14, .5, 3.1), (.075, .415, 14.6, .42, 3.3)]: swim(f2, at(px, py, d), sc, yaw)
    mm = coral('manta', '#3d6f86', '#0b1c33', 2.2, '#7ffff0', bump=.15, hue=0); o = mk(manta(), mm, 'manta'); o.location = at(.372, .118, 25); o.scale = (2.25,) * 3; o.rotation_euler = (math.radians(42), math.radians(-16), math.radians(200))
    # bubbles
    V, F = ball(14, 20); parts = []
    def stream(px, py, d, n, hgt, r0, sp=.25):
        b = at(px, py, d)
        for k in range(n): t = R.uniform(0, 1) ** 1.3; parts.append((V * r0 * R.uniform(.25, 1) * (.6 + .8 * t) * [1, 1, .88] + b + [sp * math.sin(t * 9 + px * 50) * (.4 + t) + R.normal(0, sp * .4), R.normal(0, sp), t * hgt], F, V[:, 2] * 0))
    for a in [(.225, .66, 11.5, 46, 7, .085), (.79, .68, 11.5, 46, 7.5, .085), (.10, .62, 13, 34, 8, .1), (.665, .165, 26, 40, 5, .16), (.91, .60, 13, 30, 9, .1), (.26, .86, 7, 16, 3.2, .035, .12), (.755, .87, 7, 16, 3.2, .035, .12), (.33, .52, 24, 26, 12, .11)]: stream(*a)
    mk(parts, bubblemat(), 'bubbles').visible_shadow = False
    # gold dust running out of the safe
    gp = []; V, F = ball(5, 6); e = np.array(root.matrix_world @ Vector((-.45, -.85, .22)))
    for k in range(2600): t = R.uniform(0, 1) ** 1.25; w = .03 + .34 * t ** 1.3; gp.append((V * R.uniform(.008, .026) * (1 - .4 * t) + e + [R.normal(0, w) - .5 * t, -.25 - .5 * t + R.normal(0, w * .5), -t * 10 * (.15 + .85 * t)], F, V[:, 2] * 0 + 1))
    mk(gp, mat('golddust', '#ffcf45', .4, emit=7), 'dust').visible_shadow = False
    # water surface seen from below
    sm = bpy.data.materials.new('surface'); h = N(sm); w = h.noise(.22, 3, 1, 'Generated'); tc = h.new('ShaderNodeNewGeometry'); q = h.new('ShaderNodeVectorMath', h.new('ShaderNodeVectorMath', tc, (.10, .16, .1), operation='MULTIPLY'), None, operation='ADD'); nn = h.new('ShaderNodeTexNoise', q, None, 1.1, 4., .55); l = h.m('POWER', h.m('SUBTRACT', 1., h.m('ABSOLUTE', h.m('MULTIPLY', h.m('SUBTRACT', nn, .5), 4.5))), 5.); l = h.m('MAXIMUM', l, 0.); wd = h.new('ShaderNodeVectorMath', h.new('ShaderNodeVectorMath', h.new('ShaderNodeTexCoord', out=5), (SHAFT[0], 1.03, 0), operation='SUBTRACT'), (1.9, 3.4, 0), operation='MULTIPLY'); wl = h.new('ShaderNodeVectorMath', wd, out=1, operation='LENGTH'); mask = h.m('ADD', .03, h.m('EXPONENT', h.m('MULTIPLY', h.m('POWER', wl, 2.), -2.8)))
    h.t.links.new(h.new('ShaderNodeEmission', (.45, 1., .92, 1), h.m('MULTIPLY', h.m('ADD', .15, h.m('MULTIPLY', l, 6.5)), mask)), h.t.nodes['Material Output'].inputs[0]); q = mk((np.array([[-160., 20, 33], [160, 20, 33], [160, 260, 33], [-160, 260, 33]]), np.array([[0, 1, 2, 3]]), np.zeros(4)), sm, 'surface'); q.visible_shadow = q.visible_diffuse = q.visible_glossy = False
    # light
    k = light('SPOT', (-16, 2, 62), (1, 17, 3), 165000, '#8defee', .12); k.data.spot_size = math.radians(70); k.data.spot_blend = .6; caustics(k)
    warm = [light(*q) for q in (('AREA', (-4, 2, 13), (0, 15, 1), 1400, '#ffc4a8', 7), ('AREA', (15, 3, 8), (6, 15, 3), 1700, '#ffb48a', 6), ('AREA', (-15, 5, 7), (-6, 15, 3), 1700, '#ff86d8', 6))]
    light('AREA', (-8, 52, 44), (0, 16, 3), 40000, '#5feaff', 26); q = light('SPOT', (-5, 10, 27), (4.5, 27.5, 15), 66000, '#d8fff4', .8); q.data.spot_size = math.radians(42); q.data.spot_blend = .8
    lc = bpy.data.collections.new('floor')              # the coloured lamps are for the reef, the floor stays teal
    for o in s.objects:
        if o.name.startswith(('seabed', 'drift')) or o.type == 'MESH' and o.data.materials and o.data.materials[0] == marble: lc.objects.link(o)
    for q in lc.collection_objects: q.light_linking.link_state = 'EXCLUDE'
    for o in warm: o.light_linking.receiver_collection = lc
    add_water(); bpy.data.orphans_purge()
    return s

def shoot(s):
    """Linear render plus a depth render, kept as EXR so the light can be reworked without rendering again."""
    os.makedirs('/tmp/sandbank-test', exist_ok=True); im = s.render.image_settings; im.file_format = 'OPEN_EXR'; im.color_mode = 'RGB'; im.color_depth = '32'; t = time.time()
    s.render.filepath = RAW + '_rgb.exr'; bpy.ops.render.render(write_still=True); print(f'colour {time.time() - t:.0f}s', flush=True)
    m = bpy.data.materials.new('_depth'); h = N(m); h.t.links.new(h.new('ShaderNodeEmission', h.new('ShaderNodeCameraData', out=1), 1.), h.t.nodes['Material Output'].inputs[0]); bpy.context.view_layer.material_override = m
    for o in s.objects:
        if o.name.startswith(('jelly', 'bubbles', 'dust', 'surface')): o.hide_render = True
    w = bpy.data.worlds.new('_d'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (200, 200, 200, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1; s.world = w; s.cycles.samples = 8; s.cycles.use_denoising = False; s.cycles.use_adaptive_sampling = False; s.cycles.sample_clamp_indirect = 0
    s.render.filepath = RAW + '_z.exr'; bpy.ops.render.render(write_still=True); print(f'all {time.time() - t:.0f}s', flush=True)

def load(p): i = bpy.data.images.load(p); i.colorspace_settings.name = 'Non-Color'; w, h = i.size; a = np.empty(w * h * 4, 'f'); i.pixels.foreach_get(a); return a.reshape(h, w, 4)[..., :3].astype(float)

def blur(a, sig):
    """Gaussian blur by FFT with mirrored edges; sig in pixels."""
    p = int(min(sig * 3 + 2, min(a.shape[:2]) - 1)); b = np.pad(a, [(p, p), (p, p)] + [(0, 0)] * (a.ndim - 2), 'reflect'); fy = np.fft.fftfreq(b.shape[0]); fx = np.fft.rfftfreq(b.shape[1]); k = np.exp(-2 * (math.pi * sig) ** 2 * (fy[:, None] ** 2 + fx[None] ** 2)); k = k[..., None] if a.ndim == 3 else k
    return np.fft.irfft2(np.fft.rfft2(b, axes=(0, 1)) * k, s=b.shape[:2], axes=(0, 1))[p:-p, p:-p]

def comp():
    a = load(RAW + '_rgb.exr'); z = load(RAW + '_z.exr')[..., 0]; n = a.shape[0]; u, v = np.meshgrid((np.arange(n) + .5) / n, (np.arange(n) + .5) / n); px = n / 2048; r = np.random.default_rng(5); W = water(u, v)
    # shafts: noise over the angle around the light, long and soft, swallowed by what stands in front
    dx, dy = u - SHAFT[0], SHAFT[1] + .22 - v; ang = np.arctan2(dx, dy); dist = np.hypot(dx, dy); sh = 0
    for f, w, sd in ((7, 1., 1), (17, .8, 2), (41, .45, 3)): sh = sh + w * sstep(.02, .62, noise(np.stack([ang * f + 7.3, dist * .9 + sd, ang * 0], -1), sd))
    core = np.exp(-(ang / .55) ** 2); fall = np.exp(-np.maximum(dist - .25, 0) / .50); depth = 1 - np.exp(-np.maximum(z - 7, 0) / 20); S = sh * core * fall * depth; S = blur(S, 5 * px)
    calm = np.exp(-(((u - .5) / .21) ** 4 + ((v - .5) / .27) ** 4)); a = a + (S * (1 - .35 * calm))[..., None] * np.array([.30, .80, .70]) * .8
    # the middle behind the glass: a little blur and water in front
    soft = blur(a, 5 * px); far = sstep(16, 24, z); k = (calm * far * .85)[..., None]; a = a * (1 - k) + soft * k; k = (calm * far * .28)[..., None]; a = a * (1 - k) + W * k
    # marine snow, small and crisp plus a few big soft ones
    sn = np.zeros((n, n))
    for cnt, lo, hi, br in ((1500, .5, 1.3, .5), (320, 1.2, 2.6, .5), (46, 5, 11, .09)):
        for _ in range(cnt):
            x, y = r.uniform(0, 1, 2); q = r.uniform(lo, hi) * max(px, .35); R_ = int(q * 3) + 2; i, j = int(y * n), int(x * n); b = br * r.uniform(.25, 1) * (.35 + .9 * math.exp(-((x - SHAFT[0]) / .3) ** 2) * y + .35 * y) * (1 - .6 * math.exp(-((x - .5) / .2) ** 4 - ((y - .5) / .27) ** 4)); yy, xx = np.ogrid[max(i - R_, 0):min(i + R_, n), max(j - R_, 0):min(j + R_, n)]
            dd = np.hypot(yy - y * n, xx - x * n); sn[yy[0, 0]:yy[-1, 0] + 1, xx[0, 0]:xx[0, -1] + 1] += b * (np.exp(-(dd / q) ** 2) if hi < 4 else 1 - sstep(q * .75, q * 1.2, dd))
    a = a + sn[..., None] * np.array([.6, 1., .95])
    # glow
    hot = np.maximum(a - .55, 0); hot = hot / (1 + hot * .25); a = a + .16 * blur(hot, 9 * px) + .16 * blur(hot, 34 * px) + .12 * blur(hot, 120 * px)
    # darker to the edges and to the bottom, where the pieces lie
    vg = 1 - .34 * sstep(.38, .80, np.hypot((u - .5) * 1.0, (v - .56) * .95)); a = .86 * a * vg[..., None] * (1 - .42 * (1 - sstep(.0, .26, v)))[..., None]
    i = bpy.data.images.new('out', n, n, float_buffer=True); i.pixels.foreach_set(np.dstack([a, np.ones((n, n))]).astype('f').ravel()); s = bpy.context.scene; s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGB'; s.render.image_settings.color_depth = '8'; s.render.resolution_percentage = 100; tmp = RAW + '_graded.png'; i.save_render(tmp, scene=s)
    g = np.asarray(Image.open(tmp).convert('RGB')).astype(float) / 255; l = g.mean(-1, keepdims=True); g = np.clip(l + (g - l) * 1.30, 0, 1); g = g * (1 - .55) + .55 * g * g * (3 - 2 * g); g = g ** (1.10, 1.04, 1.03); g = g + r.normal(0, .004, g.shape); im = Image.fromarray((np.clip(g, 0, 1) * 255 + .5).astype('uint8'))
    out = os.path.join(ROOT, 'assets/worlds/deepsea.webp') if FINAL else '/tmp/sandbank-test/deepsea.png'; os.makedirs(os.path.dirname(out), exist_ok=True); im.save(out, **({'quality': 90, 'method': 6} if FINAL else {})); print('WROTE', out, im.size, os.path.getsize(out) // 1024, 'kB', flush=True)

if __name__ == '__main__':
    if 'comp' in sys.argv: scene(SIZE, SIZE, look='AgX - Punchy')
    else: shoot(build())
    comp()
