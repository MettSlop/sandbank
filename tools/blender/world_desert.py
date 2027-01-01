"""Desert world backdrop -> assets/worlds/desert.webp   
run.sh world_desert.py         test render; VIEW=pct,samples,x0,x1,y0,y1 looks at a part (see test_view)
run.sh world_desert.py grade   redo only the tone and colour of the last render (also with FINAL=1)
Camera looks along +Y. Terrain is a height field on a camera-shaped grid, so every pixel gets its own geometry."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from kit import *
import numpy as np, resource
mem = lambda: f'{resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6:.1f} GB peak'

CAM, F, HORIZON = 5.2, 40, .25                  # eye height, lens, horizon as a fraction from the top
SUN = np.array([-.86, -.18, .30]); SUN /= np.linalg.norm(SUN)
DET = float(os.environ.get('DET', .85 if FINAL else .42))                       # geometry detail
rng = np.random.default_rng(7)
SLAB = dict(c=(0, 9.0), h=(3.9, 1.75), top=.75)

# ---------------------------------------------------------------- noise
T2 = rng.uniform(-1, 1, (256, 256)); T3 = rng.uniform(-1, 1, (64, 64, 64))
fade = lambda t: t * t * t * (t * (t * 6 - 15) + 10)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def n2(x, y):
    i, j = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64); u, v = fade(x - i), fade(y - j); i &= 255; j &= 255; a, b = (i + 1) & 255, (j + 1) & 255
    return (T2[i, j] * (1 - u) + T2[a, j] * u) * (1 - v) + (T2[i, b] * (1 - u) + T2[a, b] * u) * v
def n3(p):
    i = np.floor(p).astype(np.int64); u, v, w = fade(p - i).T; x, y, z = (i & 63).T; a, b, c = (x + 1) & 63, (y + 1) & 63, (z + 1) & 63
    f = lambda z: (T3[x, y, z] * (1 - u) + T3[a, y, z] * u) * (1 - v) + (T3[x, b, z] * (1 - u) + T3[a, b, z] * u) * v
    return f(z) * (1 - w) + f(c) * w
def fbm(x, y, o=4): return sum(n2(x * 2 ** k + 17.3 * k, y * 2 ** k - 9.1 * k) * .5 ** k for k in range(o)) * .6
def fbm3(p, o=4): return sum(n3(p * 2 ** k + 7.7 * k) * .5 ** k for k in range(o)) * .6

# ---------------------------------------------------------------- meshes
def mesh(name, v, q, m=None, attrs=None, smooth=True):
    """Mesh from vertex array and quad (or triangle) array."""
    v, q = np.asarray(v, np.float32), np.asarray(q, np.int32); k = q.shape[1]; me = bpy.data.meshes.new(name)
    me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); me.loops.add(q.size); me.loops.foreach_set('vertex_index', q.ravel())
    me.polygons.add(len(q)); me.polygons.foreach_set('loop_start', np.arange(0, q.size, k, dtype=np.int32)); me.polygons.foreach_set('use_smooth', np.full(len(q), smooth))
    me.update(calc_edges=True); me.validate()
    for n, a in (attrs or {}).items(): at = me.attributes.new(n, 'FLOAT', 'POINT'); at.data.foreach_set('value', np.asarray(a, np.float32).ravel())
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    if m: me.materials.append(m)
    return o
def quads(r, c, wrap=False):
    """Faces of an r x c vertex grid."""
    i, j = np.meshgrid(np.arange(r - 1), np.arange(c if wrap else c - 1), indexing='ij'); k = (j + 1) % c
    return np.stack([i * c + j, i * c + k, (i + 1) * c + k, (i + 1) * c + j], -1).reshape(-1, 4)
def curve(pts, n):
    """Smooth path through points (Catmull-Rom)."""
    p = np.asarray(pts, float); p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); t = np.linspace(0, len(pts) - 1 - 1e-6, n); i = t.astype(int); t = (t - i)[:, None]
    a, b, c, d = p[i], p[i + 1], p[i + 2], p[i + 3]; return .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)
def tube(path, rad, seg=16, shape=None):
    """Sweep a circle (or shape(angle)->radius factor) along a path. Returns verts, quads, normals-from-axis."""
    p = np.asarray(path, float); tg = np.gradient(p, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]; n = np.cross(tg[0], [0, 1, .01]); n /= np.linalg.norm(n); a = np.arange(seg) / seg * math.tau
    k = shape(a) if shape else np.ones(seg); V, N = [], []
    for c, t, r in zip(p, tg, np.broadcast_to(rad, len(p))):
        n = n - t * n.dot(t); n /= np.linalg.norm(n); b = np.cross(t, n); d = np.cos(a)[:, None] * n + np.sin(a)[:, None] * b; V.append(c + d * (r * k)[:, None]); N.append(d)
    return np.vstack(V), quads(len(p), seg, True), np.vstack(N)
def join(parts):
    v, q, o = [], [], 0
    for a in parts: v.append(a[0]); q.append(a[1] + o); o += len(a[0])
    return np.vstack(v), np.vstack(q)
def ball(c, r, rot=0, n=24):
    t, a = np.meshgrid(np.linspace(0, math.pi, n), np.arange(2 * n) / n * math.pi, indexing='ij'); x, y, z = np.sin(t) * np.cos(a), np.sin(t) * np.sin(a), np.cos(t)
    s = lambda u, e=.72: np.sign(u) * np.abs(u) ** e; x, y, z = s(x) * r[0], s(y) * r[1], s(z) * r[2]; co, si = math.cos(rot), math.sin(rot)
    return np.stack([c[0] + x * co - y * si, c[1] + x * si + y * co, c[2] + z], -1).reshape(-1, 3), quads(n, 2 * n, True)[:, ::-1]

# ---------------------------------------------------------------- shading helpers
class G:
    """Tiny node-graph helper."""
    def __init__(s, tree): s.t = tree; s.n = tree.nodes; s.l = tree.links
    def __call__(s, kind, *inp, out=0, **kw):
        n = s.n.new('ShaderNode' + kind)
        for k, v in kw.items(): setattr(n, k, v)
        for i, v in enumerate(inp):
            if v is None: continue
            if hasattr(v, 'links'): s.l.new(v, n.inputs[i])
            else: n.inputs[i].default_value = v
        return n.outputs[out]
    def m(s, op, *a): return s('Math', *a, operation=op)
    def ramp(s, f, *stops, mode='LINEAR'):
        n = s.n.new('ShaderNodeValToRGB'); s.l.new(f, n.inputs[0]); e = n.color_ramp.elements; n.color_ramp.interpolation = mode
        while len(e) < len(stops): e.new(.5)
        for x, (p, c) in zip(e, stops): x.position = p
        for x, (p, c) in zip(e, stops): x.position = p; x.color = lin(c) if isinstance(c, str) else (c, c, c, 1)
        return n.outputs[0]
    def mix(s, f, a, b, mode='MIX'):
        n = s.n.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = mode
        for i, v in zip((0, 6, 7), (f, a, b)):
            v = lin(v) if isinstance(v, str) else v
            if hasattr(v, 'links'): s.l.new(v, n.inputs[i])
            else: n.inputs[i].default_value = v
        return n.outputs[2]
    def noise(s, vec, scale, detail=4, rough=.5): return s('TexNoise', vec, None, scale, detail, rough)
    def rng(s, v, a, b, c=0, d=1): return s('MapRange', v, a, b, c, d)
def shader(name, rough=.9):
    m = bpy.data.materials.new(name); m.use_nodes = True; g = G(m.node_tree); return m, g, m.node_tree.nodes['Principled BSDF']

def sand_mat():
    m, g, b = shader('dune'); P = g('NewGeometry'); d = g('CameraData', out=2)
    rip, lee = g('Attribute', attribute_name='rip', out=2), g('Attribute', attribute_name='lee', out=2)
    big = g.noise(P, .09, 5); base = g.mix(g.rng(big, .35, .65), '#EBB674', '#FBDCA4')
    base = g.mix(g.m('MULTIPLY', rip, .42), base, '#FFEBC4'); base = g.mix(g.m('MULTIPLY', lee, .3), base, '#F3BC82')
    grain = g.noise(P, 90, 3, .7); near = g.rng(d, 6, 22, 1, 0); base = g.mix(g.m('MULTIPLY', near, .5), base, g.ramp(grain, (.32, '#A8643A'), (.5, '#EDB57A'), (.7, '#FFE9C4')), 'SOFT_LIGHT')
    g.l.new(base, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .95; b.inputs['Specular IOR Level'].default_value = .2
    bm = g('Bump', g.m('MULTIPLY', near, .5), .012, None, g.m('ADD', g.noise(P, 70, 5, .7), g.m('MULTIPLY', g.noise(P, 9, 4), 2.))); g.l.new(bm, b.inputs['Normal']); return m

def rock_mat(name, scale=1., dust=.5, bands=('#A2543A', '#D08A5C', '#EDBE90', '#B8694A', '#E0A679')):
    """Banded sandstone: colour follows the layers, edges are worn pale, sand lies on top."""
    m, g, b = shader(name); geo = g.n.new('ShaderNodeNewGeometry'); P, N, pt = geo.outputs['Position'], geo.outputs['Normal'], geo.outputs['Pointiness']
    z = g('SeparateXYZ', P, out=2); w = g.noise(P, .35 * scale, 3); zz = g.m('ADD', g.m('MULTIPLY', z, .55 * scale), g.m('MULTIPLY', w, 1.1))
    lay = g('TexNoise', None, zz, 2.2, 5, .62, noise_dimensions='1D'); c = g.ramp(lay, (.3, bands[0]), (.43, bands[1]), (.52, bands[2]), (.6, bands[3]), (.72, bands[4]))
    c = g.mix(.5, c, g.ramp(g.noise(P, 1.4 * scale, 6, .6), (.3, '#8C5040'), (.5, '#BF8A6A'), (.72, '#EBCBA4')), 'OVERLAY')
    c = g.mix(g.rng(pt, .5, .56, 0, .55), c, '#FFD2A0'); c = g.mix(g.rng(pt, .5, .43, 0, .7), c, '#6E2F22')
    up = g.rng(g('SeparateXYZ', N, out=2), .62, .92); du = g.m('MULTIPLY', up, g.rng(g.noise(P, 1.1 * scale, 5, .6), .62 - dust * .5, .72 - dust * .3)); c = g.mix(du, c, '#EFB57C')
    g.l.new(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .88; b.inputs['Specular IOR Level'].default_value = .25
    h = g.m('ADD', g.noise(P, 5 * scale, 8, .65), g.m('MULTIPLY', g.noise(P, 26 * scale, 5, .7), .35)); g.l.new(g('Bump', .55, .09 / scale, None, h), b.inputs['Normal']); return m

def attr_mat(name, lo, hi, at, rough=.6, sss=0, spec=.4, vary=.15):
    m, g, b = shader(name); c = g.mix(g('Attribute', attribute_name=at, out=2), lo, hi); P = g('NewGeometry')
    c = g('HueSaturation', .5, 1., g.rng(g.noise(P, 2.5, 5), .3, .7, 1 - vary, 1 + vary), 1., c); g.l.new(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (.05, .06, .02); b.inputs['Specular IOR Level'].default_value = spec; return m

def haze(D=640, start=14):
    """Warm air: every material fades towards the sky colour with distance, for camera rays only."""
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        m.cycles.emission_sampling = 'NONE'      # otherwise every triangle becomes a light: gigabytes of memory and slow
        g = G(m.node_tree); o = next((n for n in g.n if n.type == 'OUTPUT_MATERIAL'), None)
        if not o or not o.inputs[0].links: continue
        s = o.inputs[0].links[0].from_socket; cd = g.n.new('ShaderNodeCameraData'); dist = g.m('MAXIMUM', g.m('SUBTRACT', cd.outputs[2], start), 0.)
        geo = g.n.new('ShaderNodeNewGeometry'); z = g('SeparateXYZ', geo.outputs['Position'], out=2); low = g.rng(z, -2, 26, 1.25, .62)
        f = g.m('SUBTRACT', 1., g.m('EXPONENT', g.m('MULTIPLY', g.m('DIVIDE', dist, -D), low))); f = g.m('MULTIPLY', f, g('LightPath'))
        side = g.rng(g('SeparateXYZ', cd.outputs[0], out=0), -.45, .45); col = g.mix(side, '#FFD592', '#F6C292')
        g.l.new(g('MixShader', f, s, g('Emission', col, .95)), o.inputs[0])

# ---------------------------------------------------------------- terrain
def ripple_tile(N=1024, lam=16, seed=3, bend=.17):
    """Wind ripples with natural forks: phase of band-passed noise."""
    r = np.random.default_rng(seed); kx, ky = np.meshgrid(np.fft.fftfreq(N), np.fft.fftfreq(N), indexing='ij'); k = 1 / lam
    a = np.fft.ifft2(np.exp(-((kx - k) / (.10 * k)) ** 2 / 2 - (ky / (bend * k)) ** 2 / 2) * np.exp(1j * r.uniform(0, math.tau, (N, N)))); return a / np.abs(a).mean()
TILE = ripple_tile()
def ripples(x, y, lam, ang):
    """Ripple height 0..1 with wavelength lam, wind blowing along ang."""
    c, s = math.cos(ang), math.sin(ang); k = 16 / lam; u, v = (x * c + y * s) * k, (-x * s + y * c) * k; N = len(TILE); i, j = np.floor(u).astype(np.int64), np.floor(v).astype(np.int64); u, v = u - i, v - j; i %= N; j %= N; a, b = (i + 1) % N, (j + 1) % N
    w = (TILE[i, j] * (1 - u) + TILE[a, j] * u) * (1 - v) + (TILE[i, b] * (1 - u) + TILE[a, b] * u) * v; f = np.angle(w)
    return (1 - np.abs(np.sin((f + .5 * np.sin(f)) / 2)) ** 1.25) * ss(.1, .7, np.abs(w))

# crest middle x,y | crest direction | half length | height | windward length | meander (size, wavelength, phase)
DUNES = [
    (2.0, 37, 100, 27, 3.4, 15, (3.6, 38, 2.2)),
    (-15, 36, 72, 24, 3.6, 17, (2.6, 40, .6)),
    (17, 42, 118, 26, 4.2, 20, (3.2, 36, 1.0)),
    (4, 76, 186, 44, 8.6, 34, (3.2, 62, .4)),
    (40, 104, 112, 50, 9.5, 44, (7, 80, 1.9)),
    (-46, 105, 70, 54, 8.5, 46, (7, 84, 2.6)),
    (-60, 230, 40, 130, 20, 110, (15, 190, .2)),
    (70, 250, 130, 130, 23, 120, (17, 170, 1.4)),
    (-190, 420, 50, 220, 36, 190, (24, 300, 2.0)),
    (210, 460, 120, 230, 40, 200, (26, 280, .5)),
    (10, 560, 78, 240, 33, 220, (26, 330, 1.1)),
]
def dunes(x, y):
    h = .35 * fbm(x * .07, y * .07, 3) + .0016 * np.maximum(y - 30, 0)
    for cx, cy, a, L, H, W, (A, lam, ph) in DUNES:
        a = math.radians(a); c, s = math.cos(a), math.sin(a); dx, dy = x - cx, y - cy; v = dx * c + dy * s; u = dx * s - dy * c
        near = (np.abs(v) < L * 1.02) & (u > -W * 1.4 - 2 * A) & (u < H * 3 + 2 * A)
        if not near.any(): continue
        v, u = v[near], u[near]; e = u - A * np.sin(v / lam * math.tau + ph) - .35 * A * np.sin(v / lam * 2.3 * math.tau + ph * 2) - .05 * A * n2(v * 6 / lam, v * 0 + cx)
        t = ss(1, .15, np.abs(v) / L); hh = H * t * (1 + .16 * np.sin(v / lam * 1.7 * math.tau + ph * 3)); w = np.clip(1 + e / (W * (.35 + .65 * t)), 0, 1)
        up = hh * (.62 * w * w * (3 - 2 * w) + .38 * w ** 1.5); k = .09 * hh + .02; dn = k * np.log1p(np.exp(np.clip((hh - .6 * e) / k, -40, 40)))
        d = np.where(e < 0, up, np.minimum(dn, hh)); o = h[near]; kk = .05 * H; m = np.clip(.5 + .5 * (o - d) / kk, 0, 1); h[near] = d * (1 - m) + o * m + kk * m * (1 - m)
    return h
def slab_dist(x, y, r=.5):
    qx, qy = np.abs(x - SLAB['c'][0]) - SLAB['h'][0] + r, np.abs(y - SLAB['c'][1]) - SLAB['h'][1] + r
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
BUMPS = []                                      # (x, y, radius, height): sand blown against things
def ground(x, y):
    """Terrain without ripples."""
    x, y = np.atleast_1d(np.asarray(x, float)), np.atleast_1d(np.asarray(y, float)); d = slab_dist(x, y); h = dunes(x, y) * ss(0, 9, d + 1.5)
    bl = np.maximum(ss(9.6, 10.9, y), ss(-2.6, -4.0, x - SLAB['c'][0])); side = (.30 + .1 * fbm(x * .8, y * .8, 3)) * (1 - bl) + (SLAB['top'] + .045 + .11 * fbm(x * .7 + 5, y * .7, 3)) * bl - .24 * np.maximum(-d, 0)
    h = np.where(d < 0, side, h * (1 - np.exp(-np.maximum(d, 0) ** 2 / 2.2)) + side * np.exp(-np.maximum(d, 0) ** 2 / 2.2))
    for bx, by, r, t in BUMPS: h = h + t * np.exp(-((x - bx) ** 2 + (y - by) ** 2) / r ** 2)
    return h
def gz(x, y): return float(ground(x, y)[0])

def terrain(m):
    a = np.linspace(-.52, .52, int(1500 * DET)); e = np.linspace(0, 1, int(260 * DET))[1:] ** 1.5 * 1.5; t = np.concatenate([-.52 - e[::-1], a, .52 + e]); y = np.exp(np.linspace(math.log(4.2), math.log(1100), int(2300 * DET)))
    Y, Tn = np.meshgrid(y, t, indexing='ij'); X = Y * Tn; h = ground(X, Y); wa = math.radians(-24); E = .15
    dn = (ground(X + E * math.cos(wa), Y + E * math.sin(wa)) - h) / E; lee = ss(-.22, -.42, dn); rough = .65 + .35 * ss(-.3, .3, fbm(X * .12, Y * .12, 3))
    wx, wy = X + .9 * fbm(X * .11, Y * .11, 2) + .5 * h, Y + .9 * fbm(X * .13 + 50, Y * .13, 2); calm = 1 - .45 * ss(.26, .12, np.abs(Tn)) * ss(11, 15, Y) * ss(60, 34, Y)
    near, mid, far = ss(34, 15, Y), ss(9, 20, Y) * ss(150, 60, Y), ss(60, 130, Y) * ss(600, 250, Y)
    r1, r2, r3 = ripples(wx, wy, .34, wa), ripples(wx, wy, .95, wa + .12), ripples(wx * 1., wy, 4.2, wa - .1)
    k = (1 - lee) * rough * calm; z = h + k * (.034 * r1 * near + .075 * r2 * mid + .3 * r3 * far); rip = (r1 * near + r2 * mid * (1 - near) + r3 * far * .6) * k
    # Pinch's own footprints, from the queue to the slab
    tr = curve([(-5.2, 14.2), (-4.4, 13.5), (-3.5, 13.3), (-2.6, 12.9), (-1.9, 12.0), (-1.7, 10.9)], 26); d = np.gradient(tr, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]
    for i, ((px, py), (dx, dy)) in enumerate(zip(tr, d)):
        for sd in (-1, 1):
            o, f = .15 + .02 * rng.uniform(-1, 1), .05 * sd; cx, cy = px - dy * sd * o + dx * f, py + dx * sd * o + dy * f; a, b = np.searchsorted(y, [cy - .35, cy + .35]), np.searchsorted(t, [(cx - .2) / cy, (cx + .2) / cy]); w = np.s_[a[0]:a[1], b[0]:b[1]]
            e = ((X[w] - cx) / .042) ** 2 + ((Y[w] - cy) / .075) ** 2; z[w] += -.05 * np.exp(-e) + .016 * np.exp(-(np.sqrt(e) - 1.8) ** 2 * 2)
    return mesh('terrain', np.stack([X, Y, z], -1).reshape(-1, 3), quads(*X.shape), m, dict(rip=rip, lee=lee))

# ---------------------------------------------------------------- rocks
def rock(name, parts, m, voxel=.1, layer=.25, lump=.5, scale=1., loc=(0, 0, 0), rot=0):
    """Fuse parts, then weather them: ledges along the layers, lumps, vertical cracks."""
    o = mesh(name, *join(parts)); r = o.modifiers.new('r', 'REMESH'); r.mode = 'VOXEL'; r.voxel_size = voxel / DET ** .6
    s = o.modifiers.new('s', 'SMOOTH'); s.iterations = 6; s.factor = .5; dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(ev); n = len(me.vertices)
    v, N = np.empty(n * 3, np.float32), np.empty(n * 3, np.float32); me.vertices.foreach_get('co', v); me.vertices.foreach_get('normal', N); v, N = v.reshape(-1, 3).astype(float), N.reshape(-1, 3).astype(float)
    p = v * scale; side = 1 - ss(.55, .95, np.abs(N[:, 2])) * .6; zz = p[:, 2] + .35 * fbm3(p * .3, 2) + .05 * p[:, 0]
    q = np.zeros_like(p); q[:, 2] = zz * 1.1; q2 = q * 2.7 + 5.5; L = np.tanh(n3(q) * 6) * .5 + np.tanh(n3(q2) * 5) * .35 + np.tanh(n3(q * 6.3 + 1.5) * 4) * .15
    cr = p * [1.1, 1.1, .16]; crack = -np.exp(-(n3(cr) / .07) ** 2) * ss(-.1, .4, n3(p * .4 + 30))
    d = (layer * L * side * (.6 + .6 * ss(-.4, .4, n3(p * .5 + 3))) + layer * 1.1 * crack * side + lump * fbm3(p * .28 + 11, 2) + .25 * lump * np.abs(fbm3(p * [1.3, 1.3, .5] + 3, 3)) + .12 * layer * fbm3(p * 3, 3)) / scale
    N[:, 2] *= .8
    v = v + N * d[:, None]; me.vertices.foreach_set('co', v.astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update()
    old = o.data; o.modifiers.clear(); o.data = me; bpy.data.meshes.remove(old); me.materials.clear(); me.materials.append(m); o.location = loc; o.rotation_euler[2] = rot; return o

CRACKS = [[(-4.2, 9.9), (-2.9, 9.7), (-1.9, 10.0), (-.9, 10.85)], [(-1.9, 10.0), (-1.2, 9.2), (-1.5, 8.2), (-1.3, 7.1)], [(4.2, 8.9), (3.1, 8.7), (2.2, 9.1), (1.5, 10.9)], [(3.1, 8.7), (2.7, 7.9), (2.9, 7.0)]]
def crack_dist(x, y):
    """Distance to the hairline cracks in the slab."""
    x, y = x + .10 * fbm(x * 2.2, y * 2.2, 4), y + .10 * fbm(x * 2.2 + 9, y * 2.2, 4); d = np.full(x.shape, 9.)
    for c in CRACKS:
        for (ax, ay), (bx, by) in zip(c, c[1:]): ex, ey = bx - ax, by - ay; t = np.clip(((x - ax) * ex + (y - ay) * ey) / (ex * ex + ey * ey), 0, 1); d = np.minimum(d, np.hypot(x - ax - t * ex, y - ay - t * ey))
    return d
def arch(loc, rot, k, m):
    p = curve([(-8.4, 0, -4), (-7.6, .2, 2), (-6.6, 0, 7.5), (-3.2, 0, 12.2), (1.5, 0, 13.2), (5.4, .2, 10.6), (7.4, 0, 5.5), (8.2, .2, 0), (8.6, 0, -4)], 90)
    r = curve([(3.4, 0), (2.7, 0), (2.1, 0), (1.75, 0), (1.45, 0), (1.6, 0), (1.75, 0), (2.3, 0), (3.1, 0)], 90)[:, 0]; v, q, _ = tube(p, r, 28); v[:, 1] *= 1.05
    cap = lambda c, r: ball(c, (r, r, r)); parts = [(v, q), cap(p[0], 3.6), cap(p[-1], 3.3)]
    parts += [ball((-11.5, .8, 1), (4.2, 3.4, 5.4), .2), ball((-10.4, .6, 5.5), (2.5, 2.3, 3.6), .1), ball((-15, 1.2, -1), (4.5, 3.6, 3.4)), ball((11.2, .8, -1), (3.6, 3, 3.6), -.2), ball((-2.6, 0, 13.6), (2.2, 1.5, 1.1), .1)]
    parts = [(a * k, b) for a, b, *_ in parts]; return rock('arch', parts, m, .085 * k, .40, 1.0, 1 / k, loc=loc, rot=rot)

def mesa(loc, R, H, m, seed=0, n=420, flat=.8):
    """Far table mountain: cliff on a skirt of rubble."""
    n = int(n * DET ** .5); a = np.arange(n) / n * math.tau; pr = np.array([(1.9, -.1), (1.45, .16), (1.12, .36), (1.04, .42), (1.0, .6), (.99, .66), (.93, .68), (.92, .9), (.9, .97), (.86, 1), (.4, 1.01), (0.01, 1.01)]); t = np.linspace(0, len(pr) - 1, 120); pr = np.stack([np.interp(t, np.arange(len(pr)), pr[:, i]) for i in (0, 1)], -1)
    c, s = np.cos(a), np.sin(a); o = 1 + .32 * fbm(c * 1.3 + seed, s * 1.3, 4); fl = .07 * fbm(c * 9 + seed, s * 9, 3); r = pr[:, :1] * o + fl * ss(.1, .5, pr[:, 1:]) * np.where(pr[:, :1] > .5, 1, 0)
    z = pr[:, 1:] * H * (1 + .06 * fbm(c * 2 + seed, s * 2, 3)); V = np.stack([r * R * c, r * R * s * flat, np.broadcast_to(z, r.shape)], -1).reshape(-1, 3) + np.array(loc); return mesh('mesa', V, quads(len(pr), n, True), m)

def slab(m):
    """Flagstone the vault stands on: polar grid, flaked upper layer, hairline cracks, layered edge."""
    (cx, cy), (hx, hy), t = SLAB['c'], SLAB['h'], SLAB['top']; na, nt, ns = int(2600 * DET), int(620 * DET), int(150 * DET); a = np.arange(na) / na * math.tau; c, s = np.cos(a), np.sin(a)
    k = (np.abs(c) ** 7 + np.abs(s) ** 7) ** (-1 / 7) * (1 + .03 * fbm(c * 2 + 3, s * 2, 3)); ox, oy = hx * k * c, hy * k * s; ox, oy = ox + .05 * fbm(ox * 2.3, oy * 2.3, 4), oy + .05 * fbm(ox * 2.3 + 40, oy * 2.3, 4)
    q = (np.linspace(1e-6, 1, nt) ** .8)[:, None]; X, Y = cx + ox * q, cy + oy * q; edge = (1 - q) * np.hypot(ox, oy)
    n = n2(X * .5 + 3, Y * .9 + 40) + .10 * fbm(X * 2.5, Y * 3.5, 4); f1, f2 = ss(.10, .125, n), ss(.36, .38, n); cr = crack_dist(X, Y); w = .010 + .006 * n2(X * 3, Y * 3)
    Z = t - .020 * f1 - .016 * f2 - .07 * np.exp(-(cr / w) ** 2) - .012 * np.exp(-(cr / .05) ** 2) + .012 * fbm(X * 1.3, Y * 1.3, 3) - .045 * np.exp(-edge / .03) * (1 + .8 * fbm(X * 4, Y * 4, 3))
    d = np.linspace(0, 1, ns)[1:, None]; zs = Z[-1] - d * 1.1; zz = zs + .06 * fbm(ox * .7 + 5, oy * .7, 3); L = np.tanh(n2(zz * 9, zz * 0 + 3.3) * 5) * .5 + np.tanh(n2(zz * 24, zz * 0 + 9.3) * 4) * .3; out = ss(0, .05, d) * (.045 * L + .09 * ss(.30, .33, d + .03 * fbm(ox, oy, 3)) + .05 * fbm(np.broadcast_to(ox * 1.6, zs.shape) + zs, oy * 1.6 + zs, 4)) - .10 * np.exp(-(crack_dist(cx + ox, cy + oy) / .03) ** 2)
    R = np.hypot(ox, oy); XX, YY = np.vstack([X, cx + ox + out * ox / R]), np.vstack([Y, cy + oy + out * oy / R]); ZZ = np.vstack([Z, zs]); pad = lambda A, v=0.: np.vstack([A, np.full(zs.shape, v)])
    return mesh('slab', np.stack([XX, YY, ZZ], -1).reshape(-1, 3), quads(*XX.shape, True), m, dict(low=pad(.6 * f1 + .4 * f2), crack=pad(np.exp(-(cr / .016) ** 2)), sand=pad(np.exp(-(cr / .09) ** 2) * .7 + np.exp(-edge / .35) * .6 + .25 * f1), side=pad(np.zeros_like(Z), 1.)))
def slab_mat():
    m, g, b = shader('slab'); P = g('NewGeometry'); at = lambda n: g('Attribute', attribute_name=n, out=2); z = g('SeparateXYZ', P, out=2)
    lay = g('TexNoise', None, g.m('ADD', g.m('MULTIPLY', z, 2.6), g.m('MULTIPLY', g.noise(P, .7, 3), .8)), 3.5, 5, .6, noise_dimensions='1D'); sd = g.ramp(lay, (.3, '#A9643F'), (.45, '#D79A68'), (.55, '#EFCB9C'), (.7, '#C98355'))
    c = g.ramp(g.noise(P, .8, 6, .55), (.3, '#D8A880'), (.5, '#E6C09A'), (.7, '#F0D6B4')); c = g.mix(g.m('MULTIPLY', at('low'), .45), c, '#D39C78'); c = g.mix(.35, c, g.ramp(g.noise(P, 14, 6, .7), (.3, '#7A7A7A'), (.7, '#A0A0A0')), 'SOFT_LIGHT')
    du = g.rng(g.m('ADD', g.m('MULTIPLY', g.noise(P, 2.6, 7, .65), 1.), g.m('MULTIPLY', at('sand'), .28)), .54, .66, 0, .85); c = g.mix(du, c, '#F6DCAE'); c = g.mix(at('side'), c, sd); c = g.mix(g.m('MULTIPLY', at('crack'), .75), c, '#6B3A2A')
    g.l.new(c, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .86; b.inputs['Specular IOR Level'].default_value = .25
    h = g.m('ADD', g.noise(P, 9, 8, .65), g.m('MULTIPLY', g.noise(P, 60, 5, .7), .35)); g.l.new(g('Bump', .35, .022, None, h), b.inputs['Normal']); return m

# ---------------------------------------------------------------- plants
def spines(P, N, n, length, m, spread=.9, thick=.004):
    """Needle clusters at points P pointing along N."""
    P, N = np.repeat(P, n, 0), np.repeat(N, n, 0); d = N + rng.normal(0, spread * .6, N.shape); d /= np.linalg.norm(d, axis=1)[:, None]; L = length * rng.uniform(.6, 1.25, len(P))[:, None]
    s = np.cross(d, rng.normal(size=d.shape)); s /= np.linalg.norm(s, axis=1)[:, None]; V = np.stack([P - s * thick, P + s * thick, P + d * L], 1).reshape(-1, 3); return mesh('spines', V, np.arange(len(V)).reshape(-1, 3), m, smooth=False)
def ribbed(path, rad, ribs, m, sp, every, length, n=5, depth=.16, flower=None):
    """Ribbed cactus stem with a rounded tip, needles on the rib edges."""
    sub = 8; L = np.linalg.norm(np.diff(path, axis=0), axis=1).sum(); sh = lambda a: 1 - depth * (1 - np.abs(np.cos(a * ribs / 2)) ** .9); v, q, N = tube(path, rad, ribs * sub, sh); rb = np.tile(np.abs(np.cos(np.arange(ribs * sub) / sub * math.pi)), len(path))
    o = mesh('cactus', v, q, m, dict(rib=rb)); R = len(path); step = max(1, int(round(every / L * R))); i = np.arange(step // 2, R - 2, step); k = np.arange(ribs) * sub; idx = (i[:, None] * ribs * sub + k).ravel(); spines(v[idx], N[idx], n, length, sp); return o
def stem(pts, r, n=70, taper=.12):
    """Path + radii; the last bit closes into a dome."""
    p = curve(pts, n); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); L = s[-1]; e = np.clip((L - s) / (r * 1.15), 0, 1); rad = r * np.sqrt(np.clip(1 - (1 - e) ** 2, 1e-4, 1)) * (1 - taper * (1 - s / L))
    t = np.concatenate([np.linspace(0, L - r * 1.15, n - 16, endpoint=False), L - r * 1.15 * (1 - np.sin(np.linspace(0, math.pi / 2, 16)))]); f = lambda a: np.interp(t, s, a); p = np.stack([f(p[:, i]) for i in range(3)], -1); e = np.clip((L - t) / (r * 1.15), 0, 1); return p, r * np.sqrt(np.clip(1 - (1 - e) ** 2, 1e-4, 1)) * (1 - taper * (1 - t / L))
def blossoms(top, r, M, n=7):
    for k in range(n):
        a = k / n * math.tau + rng.uniform(-.3, .3); c = np.array(top) + [math.cos(a) * r * .62, math.sin(a) * r * .62, -r * .16 + rng.uniform(-.02, .02)]; V = []
        for j in range(9):
            b = j / 9 * math.tau; d = np.array([math.cos(b), math.sin(b), 0]); t = np.array([-d[1], d[0], 0]); l = r * .42; V += [c - t * l * .12, c + d * l * .5 - t * l * .24 + [0, 0, l * .5], c + d * l + [0, 0, l * .62], c + d * l * .5 + t * l * .24 + [0, 0, l * .5]]
        mesh('petals', V, np.arange(36).reshape(-1, 4), M['coral' if k % 3 else 'cream']); mesh('heart', *ball(c + [0, 0, r * .12], (r * .1,) * 3, n=8), M['brass'])
def saguaro(x, y, H, M, arms, r=None, flowers=False):
    z = gz(x, y) - .15; r = r or H * .075; p, rad = stem([(x, y, z), (x + .02 * H, y, z + H * .5), (x, y, z + H)], r, int(150 * max(.5, DET))); ribbed(p, rad, 18, M['cactus'], M['spine'], .09, .07 * (H / 4) ** .5)
    if flowers: blossoms((x, y, z + H), r, M)
    for a, h0, out, up, k in arms:
        c, s = math.cos(a), math.sin(a); q = lambda d, h: (x + c * d, y + s * d, z + h); d = out * H; h = h0 * H; e = up * H
        p, rad = stem([q(r * .3, h - .01 * H), q(d * .6, h + .005 * H), q(d * .96, h + .06 * H), q(d, h + .06 * H + e * .5), q(d * .98, h + e)], r * k, int(110 * max(.5, DET))); ribbed(p, rad, 14, M['cactus'], M['spine'], .09, .06 * (H / 4) ** .5)
        if flowers: blossoms(p[-1], r * k, M, 4)
def barrel(x, y, r, M):
    z = gz(x, y) - .1 * r; n = 60; t = np.linspace(0, math.pi * .97, n); P = np.stack([np.full(n, x), np.full(n, y), z + r * .95 * (1 - np.cos(t))], -1); ribbed(P, np.maximum(r * np.sin(t) ** .8, .004), 22, M['cactus2'], M['gold'], .07, .32 * r, 8, .2); blossoms((x, y, z + r * 1.9), r * .55, M, 6)
def pear(x, y, s, M, seed=1, depth=4):
    """Prickly pear: pads growing out of pads, pink fruit on the rims."""
    R = np.random.default_rng(seed); PV, FV, SP, SN = [], [], [], []
    def pad(c, d, yaw, r, lvl):
        d = d / np.linalg.norm(d); w = np.array([math.cos(yaw), math.sin(yaw), 0]); w -= d * w.dot(d); w /= np.linalg.norm(w); n = np.cross(w, d); t, a = np.meshgrid(np.linspace(0, math.pi, 22), np.arange(36) / 36 * math.tau, indexing='ij')
        X, Yy, Z = np.sin(t) * np.cos(a), np.sin(t) * np.sin(a), -np.cos(t); wd = .78 * (1 + .18 * Z); f = lambda X, Yy, Z: c + d * (r * (Z + 1))[..., None] + w * (r * wd_ * X)[..., None] + n * (r * .17 * Yy)[..., None]; wd_ = wd; PV.append((f(X, Yy, Z).reshape(-1, 3), quads(22, 36, True)))
        for sg in (-1, 1):
            g1, g2 = np.meshgrid(np.linspace(-.75, .75, 7), np.linspace(-.8, .85, 8)); g1 = g1 + (np.arange(8) % 2)[:, None] * .12; ok = g1 ** 2 + g2 ** 2 < .82; g1, g2 = g1[ok], g2[ok]; wd_ = .78 * (1 + .18 * g2); SP.append(f(g1, sg * np.sqrt(1 - g1 ** 2 - g2 ** 2), g2)); SN.append(np.tile(n * sg, (len(g1), 1)))
        tips = R.integers(2, 4) if lvl < depth - 1 else R.integers(2, 5)
        for k in range(tips):
            b = (k - (tips - 1) / 2) * .8 + R.uniform(-.2, .2); e = d * math.cos(b) + w * math.sin(b); pt = c + d * r + d * r * math.cos(b) * .97 + w * r * .9 * math.sin(b)
            if lvl < depth - 1 and R.random() < .8: pad(pt, e * .8 + np.array([0, 0, .5]) + n * R.uniform(-.35, .35), yaw + R.uniform(-.7, .7), r * R.uniform(.72, .9), lvl + 1)
            else: fr = r * .15; q = ball((0, 0, 0), (fr, fr, fr * 1.7), n=10); ax = np.stack([w, n, d]); FV.append(((q[0]) @ np.stack([np.cross(e, n), n, e]) + pt + e * fr * 1.2, q[1]))
    for k in range(3): pad(np.array([x + (k - 1) * s * .9, y + R.uniform(-.3, .3) * s, gz(x, y) - .15 * s]), np.array([(k - 1) * .4, R.uniform(-.2, .2), 1]), R.uniform(-.5, .5), s * R.uniform(.85, 1.1), 0)
    v, q = join(PV); mesh('pads', v, q, M['pad'], dict(rib=np.full(len(v), .7))); spines(np.vstack(SP), np.vstack(SN), 4, .22 * s, M['spine'], .8, .003)
    if FV: mesh('fruit', *join(FV), M['fruit'])
def tuft(x, y, h, n, M):
    """Dry grass."""
    a, l, t = rng.uniform(0, math.tau, n), h * rng.uniform(.5, 1.15, n), rng.uniform(.15, 1.0, n); k = np.linspace(0, 1, 7); z = gz(x, y) - .03; bx, by = x + rng.normal(0, h * .1, n), y + rng.normal(0, h * .1, n); V = []
    for s in (-1, 1): r = l[:, None] * t[:, None] * k ** 1.8 * .7; w = .0065 * (1 - k ** 2) + .0006; V.append(np.stack([bx[:, None] + np.cos(a)[:, None] * r + s * w * -np.sin(a)[:, None], by[:, None] + np.sin(a)[:, None] * r + s * w * np.cos(a)[:, None], z + l[:, None] * (k - .32 * t[:, None] * k ** 2)], -1))
    V = np.stack(V, 2).reshape(-1, 3); i = (np.arange(n)[:, None] * 14 + np.arange(6) * 2).ravel(); mesh('grass', V, np.stack([i, i + 1, i + 3, i + 2], -1), M['straw'])
def pebbles(pts, m):
    parts = []
    for x, y, r in pts:
        v, q = ball((0, 0, 0), (r, r * rng.uniform(.6, .95), r * rng.uniform(.4, .7)), rng.uniform(0, 6), 12); v = v * (1 + .5 * fbm3(v / r * .9 + rng.uniform(0, 40), 2))[:, None]; parts.append((v + [x, y, gz(x, y) + r * .12], q))
    return mesh('pebbles', *join(parts), m)

# ---------------------------------------------------------------- the bank
def cloth_mat(name, c):
    m, g, b = shader(name); P = g('TexCoord', out=3); w = g.noise(P, 160, 2); col = g.mix(g.rng(g.noise(P, 1.6, 5), .3, .75, 0, .22), c, '#C98A5C'); g.l.new(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .85; b.inputs['Sheen Weight'].default_value = .2
    g.l.new(g('Bump', .15, .01, None, w), b.inputs['Normal']); tr = g('BsdfTranslucent', col); o = g.n['Material Output']; g.l.new(g('MixShader', .3, b.outputs[0], tr), o.inputs[0]); return m
def tent(x, y, yaw, k, M, round_=False, sign=True):
    """Striped bank tent, front to -Y. Square with a shop front, or a round kiosk."""
    E = bpy.data.objects.new('tent', None); bpy.context.collection.objects.link(E); E.location = (x, y, gz(x, y) - .05); E.rotation_euler[2] = yaw; E.scale = (k, k, k); own = []; add = lambda o: (own.append(o), o)[1]
    S, hw, top = 1.5, 1.95, 3.75; per = 32 if not round_ else 20; sub = 8; n = per * sub; p = np.arange(n + 1) / n
    if round_: S = 1.05; top = 3.9; a = p * math.tau - math.pi / 2; PX, PY = np.sin(a + math.pi / 2), -np.cos(a + math.pi / 2)
    else: e = p * 4; i = np.minimum(e.astype(int), 3); f = (e - i) * 2 - 1; PX = np.select([i == 0, i == 1, i == 2], [f, np.ones_like(f), -f], -np.ones_like(f)); PY = np.select([i == 0, i == 1, i == 2], [-np.ones_like(f), f, np.ones_like(f)], -f)
    st = (np.arange(n) // sub) % 2
    def sheet(V, r, pick=None, thick=.012):
        q = quads(r, n + 1); mi = np.tile(st, r - 1)
        if pick is not None: ok = np.tile(pick, r - 1); q, mi = q[ok], mi[ok]
        o = add(mesh('cloth', V.reshape(-1, 3), q)); o.data.materials.append(M['cloth0']); o.data.materials.append(M['cloth1']); o.data.polygons.foreach_set('material_index', mi.astype(np.int32)); so = o.modifiers.new('s', 'SOLIDIFY'); so.thickness = thick; return o
    ph = p * per * math.pi; fold = .035 * np.cos(ph * 2)
    t = np.linspace(0, 1, 26)[:, None]; ov = 1.1; rr = ov * (1 - t) ** 1.0 * (1 - .42 * np.sin(t * math.pi) * (1 - .25 * t)) + .02; cor = 1 if round_ else np.hypot(PX, PY) / math.sqrt(2); sag = -.10 * (1 - cor) * (1 - t) * (0 if round_ else 2.2)
    sheet(np.stack([S * PX * rr, S * PY * rr, hw + .1 + (top - hw - .1) * t ** 1.02 + sag + .018 * np.cos(ph * 2) * np.sin(t * math.pi)], -1), 26)
    u = np.linspace(0, 1, 9)[:, None]; sc = .17 + .13 * np.sqrt(np.clip(1 - (2 * ((p * per) % 1) - 1) ** 2, 0, 1)); ez = hw + .1 - .10 * (1 - cor) * (0 if round_ else 2.2); sheet(np.stack([S * PX * (ov + .03 * u + .02), S * PY * (ov + .03 * u + .02), ez + .015 - sc * u], -1), 9)
    # walls; the front is two curtains tied to the sides
    u = np.linspace(0, 1, 30)[:, None]; fr = (PY < -.999) if not round_ else (np.abs(PX) < .62) & (PY < 0); g = 1 + fold * (1 + .5 * (1 - u)); wx, wy = S * PX * g, S * PY * g
    if not round_:
        tie = np.exp(-((u - .42) / .2) ** 2); c = np.abs(PX); inner = .5 + .16 * ss(.42, 1, u) + .20 * tie - .12 * ss(.42, 0, u); wx = np.where(fr, S * np.sign(PX + 1e-9) * (1 - (1 - inner.clip(0, 1)) * (1 - np.abs(PX)) * .78), wx); wy = np.where(fr, -S + .07 * np.cos(ph * 2) * (1 - .5 * tie), wy)
    mid = fr[:-1] & fr[1:] & (np.sign(PX[:-1] + 1e-9) != np.sign(PX[1:] + 1e-9)) if not round_ else fr[:-1] & fr[1:]; sheet(np.stack([wx, wy, np.broadcast_to(u * (hw + .1), wx.shape)], -1), 30, ~mid)
    for sx in (-1, 1):
        if round_: add(put(box((.07, .07, hw), (sx * .66, -.86, hw / 2), .01), M['wood']))
        else:
            for sy in (-1, 1): add(lathe([(0, 0), (.06, 0), (.05, .1), (.04, .2), (.04, hw - .1), (.055, hw)], (sx * (S + .03), sy * (S + .03), 0), M['wood'], 20))
            add(mesh('tie', *tube([(sx * 1.02, -S - .1, .86), (sx * 1.25, -S - .13, .82), (sx * 1.5, -S - .06, .86)], .035, 10)[:2], M['brass']))
    add(lathe([(0, top - .12), (.05, top - .1), (.045, top + .02), (.085, top + .05), (.03, top + .1), (.10, top + .18), (.115, top + .25), (.08, top + .33), (.02, top + .36), (.012, top + .8), (0, top + .81)], (0, 0, 0), M['brass'], 32))
    fl = np.linspace(0, 1, 16); V = np.stack([np.stack([.01 + .62 * fl, .05 * np.sin(fl * 7) * fl, top + .76 - .13 * fl - s * .26 * (1 - fl * .9)], -1) for s in (0, 1)], 0).reshape(-1, 3); add(mesh('flag', V, quads(2, 16), M['cloth1'])).modifiers.new('s', 'SOLIDIFY').thickness = .01
    if round_: add(put(box((1.32, .5, .07), (0, -.78, .95), .02), M['wood'])); add(put(box((1.2, .06, .9), (0, -.92, .46), .02), M['cream'])); coin(add, (0, -.97, .5), .26, M)
    else:
        add(put(box((1.35, .55, .08), (0, -.55, .98), .02), M['wood'])); add(put(box((1.2, .42, .94), (0, -.55, .47), .03), M['green'])); add(put(box((1.22, .44, .05), (0, -.55, .12), .015), M['brass'])); coin(add, (0, -.79, .55), .22, M)
        for i, (cx, h) in enumerate(((-.42, 7), (-.26, 4), (-.34, 2))): add(lathe([(0, 0), (.075, 0), (.08, .01), (.08, .022 * h), (.07, .022 * h + .006), (0, .022 * h + .006)], (cx, -.66 + .08 * (i == 2) - .1, 1.02), M['brass'], 24))
        add(lathe([(0, 0), (.1, 0), (.1, .02), (.018, .04), (.018, .3), (0, .3)], (.4, -.55, 1.02), M['brass'], 24)); add(lathe([(.16, .24), (.07, .42), (.05, .42)], (.4, -.55, 1.02), M['lampshade'], 32))
        L = light('POINT', (0, 0, 0), energy=55 * k * k, color='#FFB765', size=.12); L.location = (.1, -.3, 1.62); add(L)
    if sign and not round_:
        w = 1.05; yb = -S * 1.17; zb = hw + .22; tri = [(-w, 0), (w, 0), (w, .36), (w * .98, .42), (0, .86), (-w * .98, .42), (-w, .36)]; V = [(a, yb + s, zb + b) for s in (-.05, .05) for a, b in tri]
        me = bpy.data.meshes.new('sign'); me.from_pydata(V, [], [tuple(range(7)), tuple(range(13, 6, -1))] + [(i, i + 7, (i + 1) % 7 + 7, (i + 1) % 7) for i in range(7)]); o = bpy.data.objects.new('sign', me); bpy.context.collection.objects.link(o); b = o.modifiers.new('b', 'BEVEL'); b.width = .018; b.segments = 3; add(put(o, M['cream'], False))
        for a, b in ((( -w - .06, .40), (0, .93)), ((0, .93), (w + .06, .40))): d = math.hypot(b[0] - a[0], b[1] - a[1]); add(box((d + .05, .17, .075), ((a[0] + b[0]) / 2, yb - .02, zb + (a[1] + b[1]) / 2), .02, M['brass'], (0, -math.atan2(b[1] - a[1], b[0] - a[0]), 0)))
        add(box((2 * w + .16, .17, .07), (0, yb - .02, zb - .01), .02, M['brass'])); coin(add, (0, yb - .07, zb + .60), .15, M)
        cu = bpy.data.curves.new('t', 'FONT'); cu.body = 'BANK'; cu.align_x = 'CENTER'; cu.size = .44; cu.extrude = .025; cu.bevel_depth = .006; cu.space_character = 1.18; cu.offset = .012; o = bpy.data.objects.new('t', cu); bpy.context.collection.objects.link(o); o.location = (0, yb - .075, zb + .085); o.rotation_euler[0] = math.pi / 2; cu.materials.append(M['ink']); add(o)
    for o in own: o.parent = E
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):    # guy ropes
        if round_ and sy > 0: continue
        c, s = math.cos(yaw), math.sin(yaw); w = lambda a, b: (x + k * (a * c - b * s), y + k * (a * s + b * c)); a, b = w(sx * S * 1.1 * (.72 if round_ else 1), sy * S * 1.1 * (.72 if round_ else 1)), w(sx * (S + 1.35), sy * (S + .75)); z0, z1 = E.location.z + k * (hw + .1), gz(*b) + .06
        q = np.linspace(0, 1, 14)[:, None]; P = np.array([*a, z0]) * (1 - q) + np.array([*b, z1]) * q; P[:, 2] -= .12 * k * np.sin(q[:, 0] * math.pi); mesh('rope', *tube(P, .014 * k, 6)[:2], M['rope']); mesh('peg', *tube([(b[0], b[1], z1 - .2), (b[0] + .03 * sx, b[1], z1 + .1 * k)], .03 * k, 8)[:2], M['wood'])
    return E
def coin(add, c, r, M):
    o = lathe([(0, 0), (r * .8, 0), (r * .82, .012), (r * .97, .016), (r, .004), (r, -.03), (0, -.03)], c, M['brass'], 48); o.rotation_euler[0] = math.pi / 2; add(o)
    o = put(box((r * .62, .02, r * .4), (c[0], c[1] - .008, c[2]), .01), M['brass']); add(o)
def queue(pts, M, h=.95):
    """Brass posts with a coral rope: even here you wait your turn."""
    T = []
    for x, y in pts:
        z = gz(x, y) - .02; lathe([(0, 0), (.2, 0), (.2, .025), (.17, .05), (.05, .07), (.027, .1), (.027, h - .1), (.045, h - .08), (.045, h - .02), (.03, h), (.055, h + .04), (.06, h + .08), (.04, h + .125), (0, h + .135)], (x, y, z), M['brass'], 32); T.append((x, y, z + h - .05))
    for a, b in zip(T, T[1:]):
        if None in (a, b): continue
        q = np.linspace(0, 1, 20)[:, None]; P = np.array(a) * (1 - q) + np.array(b) * q; P[:, 2] -= .26 * (1 - (2 * q[:, 0] - 1) ** 2); mesh('rope', *tube(P, .032, 12)[:2], M['velvet'])

# ---------------------------------------------------------------- light and air
def sky_world():
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; g = G(w.node_tree); D = g('TexCoord'); x, y, z = (g('SeparateXYZ', D, out=i) for i in range(3))
    el = g.m('MULTIPLY', z, 1.); c = g.ramp(g.rng(el, 0, .6), (0, '#FFE9B8'), (.06, '#FFDFA4'), (.15, '#FFD09A'), (.24, '#D9D2BA'), (.33, '#7FBEC8'), (.5, '#4FA3BC'), (1, '#3A7FB0'))
    sd = g('VectorMath', D, tuple(SUN), operation='DOT_PRODUCT', out=1); glow = g.m('POWER', g.m('MAXIMUM', sd, 0.), 5.); c = g.mix(g.m('MULTIPLY', glow, .8), c, '#FFDDA0')
    up = g.m('ADD', z, .1); V = g('CombineXYZ', g.m('DIVIDE', x, up), g.m('MULTIPLY', g.m('DIVIDE', y, up), .8), 0.); V = g('Mapping', V, (3.1, 1.7, 0), (0, 0, .22), (.34, .9, 1)); cl = g.noise(V, 1.2, 8, .6)
    cl = g.m('MULTIPLY', g.rng(cl, .49, .62), g.rng(z, .03, .10)); c = g.mix(g.m('MULTIPLY', cl, .85), c, '#FFF3DF'); low = g.ramp(g.rng(z, -.3, 0), (0, '#B8683A'), (1, '#F2B582')); c = g.mix(g.m('GREATER_THAN', 0., z), c, low)
    lp = g('LightPath'); g.l.new(g.mix(lp, g.mix(.5, c, '#9DB0F2'), c), g.n['Background'].inputs[0]); g.l.new(g.rng(lp, 0, 1, .7, 1.15), g.n['Background'].inputs[1])

LOOK = ('Khronos PBR Neutral', 'None', .12)
def grade(src, out):
    """Bloom, warm highlights, cool shadows, soft vignette. Works on the saved render, so it is cheap to change."""
    sc = bpy.context.scene; im = bpy.data.images.load(src); v = sc.view_settings; v.view_transform, v.look, v.exposure = LOOK; r = sc.render; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'; r.image_settings.color_depth = '16'
    tmp = src.rsplit('.', 1)[0] + '.view.png'; im.save_render(tmp, scene=sc); im = bpy.data.images.load(tmp); im.colorspace_settings.name = 'Non-Color'; w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)[::-1, :, :3].astype(np.float32)
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(h) * h, np.fft.rfftfreq(w) * w, indexing='ij')); blur = lambda c, s: np.fft.irfft2(np.fft.rfft2(c) * np.exp(-2 * (math.pi * s * f) ** 2), (h, w))
    L = a @ [.3, .59, .11]; hot = a * ss(.74, 1, L)[..., None]; b = np.stack([.6 * blur(hot[..., i], .006) + .7 * blur(hot[..., i], .03) for i in range(3)], -1) * [1, .86, .62]; a = 1 - (1 - a.clip(0, 1)) * (1 - .30 * b.clip(0, 1))
    L = (a @ [.3, .59, .11])[..., None]; a = a + (1 - ss(.05, .5, L)) * np.array([.016, -.006, .042]) + ss(.5, 1, L) * np.array([.012, .002, -.022]); a = L + (a - L) * 1.10; a = a + .30 * (ss(0, 1, a) - a)
    y, x = np.mgrid[0:h, 0:w]; calm = (ss(.27, .36, x / w) * ss(.73, .64, x / w) * ss(.27, .34, y / h) * ss(.70, .62, y / h))[..., None]; a = a * (1 - calm) + calm * np.stack([blur(a[..., i], .0011) for i in range(3)], -1)      # a little soft behind the glass
    glow = np.exp(-np.hypot(x / w + .12, (y / h - .02) * 1.2) / .42)[..., None] * np.array([1, .80, .50]); a = 1 - (1 - a.clip(0, 1)) * (1 - .24 * glow); v = np.hypot((x / w - .5) * .9, (y / h - .52) * .9); a = a * (1 - .22 * ss(.34, .78, v))[..., None]; a = a + np.random.default_rng(1).normal(0, .004, (h, w, 1)); im = Image.fromarray((a.clip(0, 1) * 255 + .5).astype(np.uint8)); os.makedirs(os.path.dirname(out), exist_ok=True)
    im.save(out, **({'quality': 90, 'method': 6} if out.endswith('.webp') else {})); print('GRADED', out, im.size)

def test_view(s):
    """VIEW=pct,samples[,x0,x1,y0,y1] looks at a part of the picture (fractions, y from the top)."""
    v = [float(a) for a in os.environ.get('VIEW', '').split(',') if a]
    if FINAL or not v: return
    s.render.resolution_percentage = int(v[0]); s.cycles.samples = int(v[1])
    if len(v) > 2: r = s.render; r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = v[2], v[3], 1 - v[5], 1 - v[4]

def build():
    s = scene(2048, 2048, 64); r = s.render; c = s.cycles; c.max_bounces = 4; c.diffuse_bounces = 3; c.glossy_bounces = 2; c.transmission_bounces = 2; c.adaptive_threshold = .02; test_view(s); r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_mode = 'RGB'; r.image_settings.color_depth = '16'
    c = camera((0, 0, CAM), (0, 10, CAM), F); c.data.shift_y = -(.5 - HORIZON); c.data.clip_end = 6000
    light('SUN', SUN * 50, energy=7.0, color='#FFC880', size=math.radians(1.2)); sky_world()
    M = dict(brass=brass(), cream=enamel('#FFF0D6'), ink=mat('ink', '#2B2138', .5), wood=wood('#9A6238'), green=mat('green', '#1E6F66', .45, coat=.4, vary=.1), coral=mat('petal', '#F2644B', .6, sss=.2), velvet=mat('velvet', '#D8402F', .7, sheen=.6), rope=mat('rope', '#E8D3A8', .9), gold=mat('needle2', '#F3CF7A', .5), spine=mat('needle', '#FFF0CF', .5), straw=mat('straw', '#E3B76A', .7, vary=.2), fruit=mat('fruit', '#C7324F', .45, coat=.3), lampshade=mat('shade', '#FFD58A', .6, emit=6),
             cactus=attr_mat('cactus', '#2F5138', '#8AA562', 'rib', .55, .12), cactus2=attr_mat('cactus2', '#2C5A3A', '#86A84E', 'rib', .5, .12), pad=attr_mat('pad', '#3F6B48', '#8FAE74', 'rib', .55, .15), cloth0=cloth_mat('cloth0', '#FFF1D8'), cloth1=cloth_mat('cloth1', '#EE5A42'))
    rk, rk2, far = rock_mat('rock', .45, .35), rock_mat('rock2', 1.1, .45), rock_mat('mesa', .09, .4)
    sm = sand_mat()
    BUMPS.extend([(-5.0, 10.6, 1.3, .22), (4.2, 7.3, .7, .2), (-6.6, 22, 3.2, .35), (6.5, 19.1, .7, .14), (-10.4, 25, .8, .15), (4.55, 13.2, .45, .06), (-5.6, 70, 7, .8)])
    # sky line
    arch((6.2, 79, gz(6.2, 79) - .5), math.pi - .2, .84, rk)
    for a in (((-330, 1150, 0), 120, 120, 1), ((-560, 1300, 0), 190, 150, 2), ((430, 1250, 0), 170, 135, 3), ((90, 1500, 0), 110, 105, 4), ((640, 1000, 0), 90, 118, 5), ((-130, 1750, 0), 260, 105, 6)): mesa(*a[:3], far, a[3])
    # left: the bank
    tent(-6.75, 21.5, .30, 1.1, M); tent(-9.2, 70, .25, 1.35, M, True)
    queue([(-6.3, 17.9), (-5.3, 16.9), (-6.2, 15.9), (-5.1, 15.0), (-5.8, 14.1)], M)
    saguaro(-9.6, 7.2, 4.3, M, [(1.78, .46, .19, .34, .72), (4.92, .56, .17, .28, .7)])      # out of frame: only its shadow falls across the slab
    saguaro(-10.4, 25, 4.6, M, [(2.9, .42, .17, .34, .72), (.1, .55, .15, .27, .66)], flowers=True)
    # right: outcrop with plants
    rock('crag', [ball((0, 0, 0), (1.7, 1.4, 2.2)), ball((1.9, .5, .4), (1.8, 1.5, 3.4), .2), ball((3.9, .6, .2), (1.6, 1.5, 2.3)), ball((1.7, .3, 3.5), (1.25, 1.1, .75), .3), ball((-1.5, -.5, -.6), (1.1, .9, 1.1)), ball((3, -1.1, -.7), (1.5, 1.0, 1.2), .4)], rk2, .042, .36, .5, 1.25, loc=(8.3, 21.5, gz(8.3, 21.5) + .3), rot=-.1)
    saguaro(6.5, 19.2, 4.3, M, [(3.0, .40, .18, .36, .74), (-.1, .50, .16, .30, .7)], flowers=True); saguaro(13.2, 70, 6.6, M, [(3.1, .45, .17, .3, .7), (.1, .36, .16, .34, .7)])
    pear(5.5, 14.2, .24, M, 4); barrel(4.55, 13.3, .27, M); barrel(6.6, 15.6, .36, M); pear(-9.2, 19.3, .25, M, 9, 3)
    for x, y, h, n in ((7.3, 18.0, .55, 70), (5.0, 15.3, .4, 50), (-8.9, 18.2, .5, 60), (-4.5, 12.6, .38, 50), (4.3, 11.5, .34, 45), (-10.9, 23.0, .6, 60), (11, 46, .8, 50), (-4.35, 9.1, .3, 40)): tuft(x, y, h, n, M)
    pts = [(rng.normal(7.2, 1.6), rng.normal(18.2, 1.3), abs(rng.normal(.07, .07)) + .025) for _ in range(70)] + [(rng.uniform(-4.6, 4.8), rng.choice([rng.uniform(11.2, 12.6), rng.uniform(6.5, 7.1)]), abs(rng.normal(.02, .03)) + .012) for _ in range(60)]; pebbles(pts, rk2)
    slab(slab_mat()); terrain(sm); haze()

if __name__ == '__main__':
    raw = os.environ.get('RAW', '/tmp/sandbank-test/desert-raw.exr') if not FINAL else '/tmp/sandbank-test/desert-final-raw.exr'; out = os.path.join(ROOT, 'assets/worlds/desert.webp') if FINAL else '/tmp/sandbank-test/desert.png'
    if 'grade' not in sys.argv:
        t = time.time(); build(); print(f'built in {time.time() - t:.0f}s, {mem()}', flush=True); s = bpy.context.scene; s.render.filepath = raw; os.makedirs(os.path.dirname(raw), exist_ok=True); t = time.time(); bpy.ops.render.render(write_still=True); print(f'rendered in {time.time() - t:.0f}s, {mem()}', flush=True)
    grade(raw, out)
