"""The harbour world: a small northern harbour in pink dusk, lamps just on.   run.sh world_harbour.py
Units are metres, quay top is z = 0, the camera looks along +Y.   fx(x, d) turns a picture fraction into a world x.
POST=1 only redoes glow and grading on the last render, PCT=50 sets the size, CROP=x0,y0,x1,y1 renders a part."""
from kit import *
import random, numpy as np
from mathutils import Matrix, Euler, noise
R = random.Random(11); W = -1.3; F = 40 / 36; HOR = .47; EYE = 1.9
CACHE = '/tmp/sandbank-test/harbour' + ('-final' if FINAL else '') + '.exr'
fx = lambda x, d: (x - .5) * d / F
V = Vector
def T(loc=(0, 0, 0), rz=0, rx=0, ry=0, s=1): return Matrix.Translation(loc) @ Euler((rx, ry, rz)).to_matrix().to_4x4() @ Matrix.Scale(s, 4)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

# ---------------------------------------------------------------- mesh builder
_c = [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
def _topo():
    idx = {(c, a): i * 3 + a for i, c in enumerate(_c) for a in range(3)}; f = []
    for a in range(3):
        b, d = (a + 1) % 3, (a + 2) % 3
        for s in (-1, 1):
            q = []
            for sb, sd in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                c = [0, 0, 0]; c[a], c[b], c[d] = s, sb, sd; q.append(idx[tuple(c), a])
            f.append(q if s > 0 else q[::-1])
        for sb in (-1, 1):
            for sd in (-1, 1):
                def k(sa, ax): c = [0, 0, 0]; c[a], c[b], c[d] = sa, sb, sd; return idx[tuple(c), ax]
                q = [k(-1, b), k(1, b), k(1, d), k(-1, d)]; f.append(q if sb * sd < 0 else q[::-1])
    for i, c in enumerate(_c): q = [i * 3, i * 3 + 1, i * 3 + 2]; f.append(q if c[0] * c[1] * c[2] > 0 else q[::-1])
    return f
_F = _topo()

class MB:
    """Collects boxes, tubes and lofts into one mesh. Materials by name from M."""
    def __init__(s): s.v, s.f, s.m, s.uv, s.names, s.M = [], [], [], [], [], Matrix()
    def mi(s, n):
        if n not in s.names: s.names.append(n)
        return s.names.index(n)
    def add(s, vs, fs, mat, uvs=None):
        o = len(s.v); s.v += [tuple(s.M @ V(p)) for p in vs]; k = s.mi(mat) if isinstance(mat, str) else None
        for i, f in enumerate(fs):
            s.f.append([j + o for j in f]); s.m.append(k if k is not None else s.mi(mat[i])); s.uv.append(uvs[i] if uvs else [(0, 0)] * len(f))
    def box(s, c, size, mat, ch=.012, rot=None):
        h = [x / 2 for x in size]; ch = min(ch, min(h) * .9); m = Matrix.Translation(c)
        if rot is not None: m = m @ (rot if isinstance(rot, Matrix) else Euler(rot).to_matrix()).to_4x4()
        s.add([m @ V([q[i] * (h[i] if i == a else h[i] - ch) for i in range(3)]) for q in _c for a in range(3)], _F, mat)
    def beam(s, a, b, w, h, mat, ch=.012, up=(0, 0, 1)):
        a, b = V(a), V(b); x = (b - a).normalized(); y = V(up).cross(x).normalized(); z = x.cross(y)
        s.box((a + b) / 2, ((b - a).length, w, h), mat, ch, Matrix((x, y, z)).transposed())
    def loft(s, rings, mat, closed=True, cap0=False, cap1=False, band=None):
        n = len(rings[0]); vs = [p for r in rings for p in r]; fs, ms = [], []
        for i in range(len(rings) - 1):
            for k in range(n if closed else n - 1):
                b = (k + 1) % n; fs.append([i * n + k, i * n + b, (i + 1) * n + b, (i + 1) * n + k]); ms.append(band(i, k) if band else mat)
        if cap0: fs.append(list(range(n))[::-1]); ms.append(mat)
        if cap1: fs.append([(len(rings) - 1) * n + k for k in range(n)]); ms.append(mat)
        s.add(vs, fs, ms)
    def lathe(s, prof, c, mat, seg=32, band=None, axis=None):
        m = Matrix.Translation(c) @ ((V(axis).to_track_quat('Z', 'Y').to_matrix().to_4x4()) if axis else Matrix())
        s.loft([[m @ V((r * math.cos(k / seg * math.tau), r * math.sin(k / seg * math.tau), z)) for k in range(seg)] for r, z in prof], mat, band=band and (lambda i, k: band(i, k)))
    def cyl(s, a, b, r, mat, r1=None, seg=12):
        L = (V(b) - V(a)).length; r1 = r if r1 is None else r1; s.lathe([(0, 0), (r * .8, 0), (r, r * .2), (r1, L - r1 * .2), (r1 * .8, L), (0, L)], a, mat, seg, axis=V(b) - V(a))
    def ball(s, c, r, mat, sq=(1, 1, 1), seg=20, band=None):
        n = seg // 2; s.loft([[V(c) + V((r * sq[0] * math.sin(i / n * math.pi) * math.cos(k / seg * math.tau), r * sq[1] * math.sin(i / n * math.pi) * math.sin(k / seg * math.tau), -r * sq[2] * math.cos(i / n * math.pi))) for k in range(seg)] for i in range(n + 1)], mat, band=band)
    def tube(s, pts, r, mat, seg=8, closed=False):
        pts = [V(p) for p in pts]; n = len(pts); rings = []; up = V((.03, .05, 1))
        for i, p in enumerate(pts):
            t = (pts[(i + 1) % n] - pts[i - 1]) if closed else pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
            t.normalize(); a = up.cross(t)
            if a.length < .05: a = V((1, 0, 0)).cross(t)
            a.normalize(); b = t.cross(a); rr = r(i / (n - 1)) if callable(r) else r
            rings.append([p + (a * math.cos(k / seg * math.tau) + b * math.sin(k / seg * math.tau)) * rr for k in range(seg)])
        if closed: rings.append(rings[0])
        s.loft(rings, mat, cap0=not closed, cap1=not closed)
    def torus(s, c, R_, r, mat, axis=(0, 0, 1), seg=40, band=None):
        m = Matrix.Translation(c) @ V(axis).to_track_quat('Z', 'Y').to_matrix().to_4x4(); n = 12
        s.loft([[m @ V(((R_ + r * math.cos(k / n * math.tau)) * math.cos(i / seg * math.tau), (R_ + r * math.cos(k / n * math.tau)) * math.sin(i / seg * math.tau), r * math.sin(k / n * math.tau))) for k in range(n)][::-1] for i in range(seg + 1)], mat, band=band)
    def rope(s, pts, r, mat='rope', pitch=None, step=None):
        """Three strands twisted round a smooth path through pts."""
        p = spline(pts, step or r * .9); pitch = pitch or r * 7; d = 0; st = [[], [], []]; up = V((.03, .05, 1))
        for i, q in enumerate(p):
            t = (p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized(); a = up.cross(t); a = a if a.length > .05 else V((1, 0, 0)).cross(t); a.normalize(); b = t.cross(a)
            if i: d += (q - p[i - 1]).length
            for k in range(3): g = d / pitch * math.tau + k * math.tau / 3; st[k].append(q + (a * math.cos(g) + b * math.sin(g)) * r * .52)
        for k in st: s.tube(k, r * .56, mat, 6)
    def quad(s, pts, mat, uv=((0, 0), (1, 0), (1, 1), (0, 1))): s.add(pts, [[0, 1, 2, 3]], mat, [list(uv)])
    def build(s, name, angle=50, wn=True):
        li = [i for i, k in enumerate(s.m) if s.names[k] in ('clear', 'flame', 'bulb', 'beacon')]
        if li and not name.endswith('*'):   # lamp glass and flames: own object that casts no shadow
            t = MB()
            use = sorted({j for i in li for j in s.f[i]}); at = {j: q for q, j in enumerate(use)}; t.add([s.v[j] for j in use], [[at[j] for j in s.f[i]] for i in li], [s.names[s.m[i]] for i in li], [s.uv[i] for i in li])
            t.build(name + '*', angle, False).visible_shadow = False; k = set(li); keep = [i for i in range(len(s.f)) if i not in k]; s.f, s.m, s.uv = [s.f[i] for i in keep], [s.m[i] for i in keep], [s.uv[i] for i in keep]
        me = bpy.data.meshes.new(name); me.from_pydata(s.v, [], s.f); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
        for n in s.names: me.materials.append(M[n])
        me.polygons.foreach_set('material_index', s.m); me.polygons.foreach_set('use_smooth', [True] * len(s.f))
        u = me.uv_layers.new(name='uv'); u.data.foreach_set('uv', [c for f in s.uv for p in f for c in p]); me.update(); me.set_sharp_from_angle(angle=math.radians(angle))
        if wn: w = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); w.keep_sharp = True
        return o

def spline(pts, step):
    """Even steps along a Catmull-Rom curve."""
    p = [V(q) for q in pts]; p = [p[0] * 2 - p[1]] + p + [p[-1] * 2 - p[-2]]; fine = []
    for i in range(1, len(p) - 2):
        a, b, c, d = p[i - 1:i + 3]
        for k in range(24): t = k / 24; fine.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    fine.append(p[-2]); out = [fine[0]]; acc = 0
    for a, b in zip(fine, fine[1:]):
        L = (b - a).length
        if L < 1e-9: continue
        while acc + step <= L: acc += step; out.append(a.lerp(b, acc / L))
        acc -= L
    return out
def sag(a, b, drop, n=24): a, b = V(a), V(b); return [a.lerp(b, k / n) - V((0, 0, drop * 4 * k / n * (1 - k / n))) for k in range(n + 1)]
def rrect(w, h, r, n=5):
    return [(sx * (w / 2 - r) + r * math.cos(a0 + k / n * math.pi / 2), sy * (h / 2 - r) + r * math.sin(a0 + k / n * math.pi / 2)) for sx, sy, a0 in ((1, 1, 0), (-1, 1, math.pi / 2), (-1, -1, math.pi), (1, -1, -math.pi / 2)) for k in range(n + 1)]

# ---------------------------------------------------------------- materials
M = {}
def nt(m): return m.node_tree.nodes, m.node_tree.links
def isl(m, amt, hue=0):
    """Every board / stone / tile a little different."""
    n, l = nt(m); i = n['Principled BSDF'].inputs['Base Color']; g = n.new('ShaderNodeNewGeometry'); h = n.new('ShaderNodeHueSaturation'); r = n.new('ShaderNodeMapRange')
    r.inputs[3].default_value, r.inputs[4].default_value = 1 - amt, 1 + amt; l.new(g.outputs['Random Per Island'], r.inputs[0]); l.new(r.outputs[0], h.inputs['Value'])
    if hue: q = n.new('ShaderNodeMapRange'); q.inputs[3].default_value, q.inputs[4].default_value = .5 - hue, .5 + hue; w = n.new('ShaderNodeMath'); w.operation = 'FRACT'; w2 = n.new('ShaderNodeMath'); w2.operation = 'MULTIPLY'; w2.inputs[1].default_value = 17.3; l.new(g.outputs['Random Per Island'], w2.inputs[0]); l.new(w2.outputs[0], w.inputs[0]); l.new(w.outputs[0], q.inputs[0]); l.new(q.outputs[0], h.inputs['Hue'])
    if i.links: l.new(i.links[0].from_socket, h.inputs['Color'])
    else: h.inputs['Color'].default_value = i.default_value
    l.new(h.outputs[0], i); return m
def worn(m, to, lo=.56, hi=.66, scale=5, stretch=(1, 1, 1)):
    """Paint rubbed through to another colour in patches."""
    n, l = nt(m); i = n['Principled BSDF'].inputs['Base Color']; x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'; t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = 10; t.inputs['Roughness'].default_value = .7
    c = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; l.new(c.outputs['Object'], mp.inputs[0]); l.new(mp.outputs[0], t.inputs['Vector'])
    r = n.new('ShaderNodeMapRange'); r.inputs[1].default_value, r.inputs[2].default_value = lo, hi; l.new(t.outputs[0], r.inputs[0]); l.new(r.outputs[0], x.inputs[0]); x.inputs[7].default_value = lin(to)
    if i.links: l.new(i.links[0].from_socket, x.inputs[6])
    else: x.inputs[6].default_value = i.default_value
    l.new(x.outputs[2], i); return m
def glow(name, color, e):
    m = bpy.data.materials.new(name); m.use_nodes = True; n, l = nt(m); n.clear(); o = n.new('ShaderNodeOutputMaterial'); q = n.new('ShaderNodeEmission'); q.inputs[0].default_value = lin(color); q.inputs[1].default_value = e; l.new(q.outputs[0], o.inputs[0]); return m
def room(name, e):
    """A lit window: a lamp somewhere inside, curtains left and right, each one different."""
    m = bpy.data.materials.new(name); m.use_nodes = True; n, l = nt(m); b = n['Principled BSDF']; b.inputs['Base Color'].default_value = lin('#3a2418'); b.inputs['Roughness'].default_value = .06
    def mth(op, a, c=0, d=None):
        x = n.new('ShaderNodeMath'); x.operation = op
        for k, q in enumerate((a, c) if d is None else (a, c, d)):
            if isinstance(q, (int, float)): x.inputs[k].default_value = q
            else: l.new(q, x.inputs[k])
        return x.outputs[0]
    uv = n.new('ShaderNodeUVMap'); uv.uv_map = 'uv'; sp = n.new('ShaderNodeSeparateXYZ'); l.new(uv.outputs[0], sp.inputs[0]); rnd = n.new('ShaderNodeNewGeometry').outputs['Random Per Island']
    cx = mth('ADD', .32, mth('MULTIPLY', rnd, .36)); dx = mth('SUBTRACT', sp.outputs[0], cx); dy = mth('SUBTRACT', sp.outputs[1], .62)
    d = mth('SQRT', mth('ADD', mth('MULTIPLY', dx, dx), mth('MULTIPLY', mth('MULTIPLY', dy, dy), .7))); lamp = mth('SUBTRACT', 1, mth('MULTIPLY', d, 1.25))
    side = mth('ABSOLUTE', mth('SUBTRACT', sp.outputs[0], .5)); cur = n.new('ShaderNodeMapRange'); cur.inputs[1].default_value, cur.inputs[2].default_value, cur.inputs[3].default_value, cur.inputs[4].default_value = .27, .34, 1, .5
    l.new(mth('ADD', side, mth('MULTIPLY', sp.outputs[1], .06)), cur.inputs[0]); k = mth('MULTIPLY', lamp, cur.outputs[0]); k = mth('MULTIPLY', k, mth('ADD', .7, mth('MULTIPLY', mth('FRACT', mth('MULTIPLY', rnd, 13.7)), .6)))
    r = n.new('ShaderNodeValToRGB'); el = r.color_ramp.elements; el[0].position, el[0].color = .1, lin('#A8431A'); el[1].position, el[1].color = .95, lin('#FFD68C'); x = el.new(.5); x.color = lin('#FF9A3A'); l.new(k, r.inputs[0])
    l.new(r.outputs[0], b.inputs['Emission Color']); l.new(mth('MULTIPLY', mth('ADD', k, .15), e), b.inputs['Emission Strength']); return m

def paint(name, c, bump=.25, vary=.1, i=.1, to=None, **k): m = isl(mat(name, c, k.pop('rough', .55), bump=bump, bump_scale=k.pop('bs', 30), vary=vary, **k), i); return worn(m, to, .6, .7, 3, (1, 1, 3)) if to else m
def materials():
    M.update(
        red=paint('red', '#A8342A', to='#7d2a24'), ochre=paint('ochre', '#DE9A3C', to='#b57a34'), white=paint('white', '#F3E6D2', to='#cbbba9'), blue=paint('blue', '#3F7F97', to='#33667c'), green=paint('green', '#5E8C6A', to='#4b7058'), rose=paint('rose', '#D9776B', to='#b9645b'),
        trim=paint('trim', '#FFF3DC', .15, .05, .05), cream=mat('creamp', '#FFF0D6', .35, coat=.5, bump=.12, bump_scale=6, vary=.06), coral=mat('coralp', '#E8573E', .35, coat=.5, bump=.12, bump_scale=6, vary=.08), teal=mat('tealp', '#177281', .32, coat=.6, bump=.12, bump_scale=6, vary=.1),
        lcream=worn(mat('lcream', '#FFF0D9', .6, bump=.25, bump_scale=5, vary=.07), '#C9A184', .58, .8, 1.6, (1, 1, .12)), lcoral=worn(mat('lcoral', '#E2533D', .6, bump=.25, bump_scale=5, vary=.1), '#A84A42', .55, .75, 1.6, (1, 1, .12)),
        anti=mat('anti', '#6E2B2B', .6, bump=.3, vary=.2), tile=isl(mat('tile', '#5A5670', .6, bump=.3, bump_scale=14, vary=.15), .28, .03), tile2=isl(mat('tile2', '#8C4A3C', .65, bump=.3, bump_scale=14, vary=.15), .28, .02), tile3=isl(mat('tile3', '#4C6468', .6, bump=.3, bump_scale=14, vary=.15), .28, .03),
        brick=isl(mat('brick', '#9C5A48', .85, bump=.6, vary=.2), .25, .02), plank=isl(mat('plank', '#8D7466', .7, bump=.6, bump_scale=16, vary=.25), .22, .02), dark=isl(mat('darkwood', '#4A382F', .75, bump=.7, bump_scale=14, vary=.3), .2), crate=worn(isl(mat('crate', '#B98752', .62, bump=.5, bump_scale=22, vary=.25), .2, .015), '#7c5634', .55, .75, 9, (1, 1, 5)), crate2=worn(isl(mat('crate2', '#2F8490', .5, bump=.4, bump_scale=22, vary=.15), .15, .01), '#9b774f', .6, .66, 7, (1, 1, 3)), crate3=worn(isl(mat('crate3', '#E3674C', .5, bump=.4, bump_scale=22, vary=.15), .15, .01), '#9b774f', .6, .66, 7, (1, 1, 3)),
        rope=mat('rope', '#D9B98A', .9, bump=.5, bump_scale=90, vary=.15, sheen=.3), net=mat('net', '#23A096', .6, vary=.2, sheen=.4), net2=mat('net2', '#E07A4A', .6, vary=.2, sheen=.4), cork=isl(mat('cork', '#E9B45C', .6, bump=.5, bump_scale=60, vary=.2), .15), iron=mat('iron', '#2E2A3A', .42, .7, bump=.5, bump_scale=30, vary=.3), steel=mat('steel', '#B9B4BC', .3, 1, bump=.1), brass=brass(), black=mat('black', '#221a2c', .45),
        rock=isl(mat('rock', '#6A5E6E', .85, bump=1, bump_scale=3, vary=.35), .2, .02), grass=mat('grass', '#56663F', .95, bump=1, bump_scale=6, vary=.4, sheen=.3), pine=isl(mat('pine', '#2E4A3F', .95, bump=1, bump_scale=8, vary=.3), .3, .02), hill=mat('hill', '#5B4D6E', 1, vary=.25), smooth=mat('smooth', '#DCD3CC', .8),
        room=room('room', 2.7), cabin=room('cabin', 3.5), pane=mat('pane', '#1b2133', .06, coat=1), bulb=glow('bulb', '#FFB860', 22), flame=glow('flame', '#FFB45A', 70), beacon=glow('beacon', '#FFD890', 70), navr=glow('navr', '#FF3A2A', 20), navg=glow('navg', '#35FFA0', 12), clear=glass('#fff4e2'), float=None,
        gull=mat('gull', '#F6EFEA', .7, sheen=.4), wing=mat('wing', '#8E93AB', .7, sheen=.3), beak=mat('beak', '#F0A32E', .4), sand=sand('#E9BE78'), cloth=mat('cloth', '#C9823F', .85, bump=.5, bump_scale=60, vary=.15, sheen=.5))
    g = mat('float', '#2fb7a4', .04, trans=.5, ior=1.2, coat=1); M['float'] = isl(g, .35, .06)
    for k in ('clear',): M[k].node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = .25

# ---------------------------------------------------------------- sky painted with numpy
def gnoise(x, y, seed=0):
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64); xf, yf = (x - xi).astype(np.float32), (y - yi).astype(np.float32)
    def g(ix, iy, dx, dy):
        h = ((ix * 374761393 + iy * 668265263 + seed * 974634777) & 0xffffffff).astype(np.uint32); h = (h ^ (h >> 13)) * np.uint32(1274126177); h = h ^ (h >> 16); a = (h & 4095).astype(np.float32) * (math.tau / 4096); return np.cos(a) * dx + np.sin(a) * dy
    u, v = xf ** 3 * (xf * (xf * 6 - 15) + 10), yf ** 3 * (yf * (yf * 6 - 15) + 10)
    a = g(xi, yi, xf, yf); b = g(xi + 1, yi, xf - 1, yf); c = g(xi, yi + 1, xf, yf - 1); d = g(xi + 1, yi + 1, xf - 1, yf - 1); a += u * (b - a); c += u * (d - c); return (a + v * (c - a)) * 1.5
def fbm(x, y, o=5, seed=0, gain=.5):
    s, a = 0, .5
    for k in range(o): s = s + a * gnoise(x, y, seed + k); x, y, a = x * 2.03 + 7.1, y * 2.03 - 3.7, a * gain
    return s
def ramp(t, stops): c = np.array([lin(h)[:3] for _, h in stops], np.float32); p = [s for s, _ in stops]; return np.stack([np.interp(t, p, c[:, i]) for i in range(3)], -1).astype(np.float32)
SUN = (-.14, .012)
def sky_rgb(tx, tz):
    """Colour of the sky in direction (tx, 1, tz)."""
    col = ramp(tz, [(0, '#FFB48C'), (.05, '#FF9E8C'), (.13, '#F58A9C'), (.24, '#D883B4'), (.36, '#A07CC4'), (.52, '#6B70BC'), (.9, '#414F98')])
    r = np.hypot(tx - SUN[0], (tz - SUN[1]) * 1.9); g = np.exp(-(r / .17) ** 1.3)[..., None]; g2 = np.exp(-(r / .5) ** 1.5)[..., None]
    col = col * (1 + .25 * g2) + g * np.array(lin('#FFA64E')[:3], np.float32) * 1.5
    q = 1 / (tz + .075); px, py = tx * q, q
    wx, wy = fbm(px * .5, py * .5, 3, 40), fbm(px * .5 + 9, py * .5, 3, 50)
    def dens(px, py):
        x, y = px * .8 + py * .35 + wx * 1.1, py * .95 - px * .22 + wy * 1.1
        return fbm(x, y, 6, 3, .53) * 1.15 + .30 * fbm(x * 3.1, y * 4.2, 4, 21)
    d = dens(px, py); dl = dens(px + (SUN[0] - tx) * .5, py + .16); bias = .10 - .18 * ss(.0, .5, tz) + .08 * ss(.1, .6, np.abs(tx - .02))
    a = ss(-.02, .40, d + bias)[..., None] * ss(.01, .09, tz)[..., None]; lit = ss(-.16, .20, d - dl)[..., None]; near = np.exp(-(r / .55) ** 1.4)[..., None]
    shade = ramp(tz, [(0, '#E0808C'), (.12, '#C4709A'), (.3, '#8A66AE'), (.6, '#5B5DA4')]); hot = ramp(tz, [(0, '#FFC48A'), (.12, '#FFA890'), (.3, '#FF9DA4'), (.6, '#DE8FBA')]) * (1.05 + .9 * near)
    return col * (1 - .88 * a) + (shade * (1 - lit) + hot * lit) * .88 * a
def sky_plane(D=1500, lim=.95):
    h = 2048 if FINAL else 768; w = h * 2; x, y = np.meshgrid(np.linspace(-lim, lim, w, dtype=np.float32), np.linspace(-.02, lim, h, dtype=np.float32)); c = sky_rgb(x, np.maximum(y, 0))
    im = bpy.data.images.new('sky', w, h, float_buffer=True); im.colorspace_settings.name = 'Linear Rec.709'; im.pixels.foreach_set(np.concatenate([c, np.ones((h, w, 1), np.float32)], -1).astype(np.float32).ravel()); im.pack()
    b = MB(); z = lambda t: EYE + t * D; M['sky'] = m = glow('sky', '#ffffff', 1.0); n, l = nt(m); t = n.new('ShaderNodeTexImage'); t.image = im; t.extension = 'EXTEND'; u = n.new('ShaderNodeUVMap'); u.uv_map = 'uv'; l.new(u.outputs[0], t.inputs[0]); l.new(t.outputs[0], n['Emission'].inputs[0])
    b.quad([(-lim * D, D, z(-.02)), (lim * D, D, z(-.02)), (lim * D, D, z(lim)), (-lim * D, D, z(lim))], 'sky'); return b.build('sky', wn=False)

# ---------------------------------------------------------------- water
def water():
    m = bpy.data.materials.new('water'); m.use_nodes = True; n, l = nt(m); b = n['Principled BSDF']; b.inputs['Base Color'].default_value = lin('#123a4a'); b.inputs['Roughness'].default_value = .045; b.inputs['IOR'].default_value = 1.33; b.inputs['Specular Tint'].default_value = lin('#fff2f4')
    c = n.new('ShaderNodeTexCoord'); prev = None
    for sc, st, dist, det in (((.16, .42, 1), 1, .16, 3), ((.9, 2.2, 1), 1, .022, 3), ((3.2, 7.5, 1), 1, .0045, 2)):
        mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = sc; l.new(c.outputs['Object'], mp.inputs[0]); t = n.new('ShaderNodeTexNoise'); t.inputs['Detail'].default_value = det; t.inputs['Scale'].default_value = 1; t.inputs['Distortion'].default_value = .5; l.new(mp.outputs[0], t.inputs['Vector'])
        u = n.new('ShaderNodeBump'); u.inputs['Distance'].default_value = dist; u.inputs['Strength'].default_value = st; l.new(t.outputs[0], u.inputs['Height'])
        if prev: l.new(prev.outputs[0], u.inputs['Normal'])
        else: first = u
        prev = u
    # calm mirrors between breezier patches
    mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (.05, .16, 1); l.new(c.outputs['Object'], mp.inputs[0]); t = n.new('ShaderNodeTexNoise'); t.inputs['Detail'].default_value = 2; t.inputs['Scale'].default_value = 1; l.new(mp.outputs[0], t.inputs['Vector']); r = n.new('ShaderNodeMapRange'); r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[3].default_value, r.inputs[4].default_value = .4, .62, .25, 1; l.new(t.outputs[0], r.inputs[0]); l.new(r.outputs[0], prev.inputs['Strength'])
    l.new(prev.outputs[0], b.inputs['Normal']); M['water'] = m; q = MB(); q.quad([(-900, 2, W), (900, 2, W), (900, 1499, W), (-900, 1499, W)], 'water'); q.build('water', wn=False)

# ---------------------------------------------------------------- houses
def window(b, x, z, w, h, cols=2, rows=3, lit=True, box_=False):
    """In the wall frame: x along, z up, -y out."""
    y = -.045; b.quad([(x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y, z + h), (x - w / 2, y, z + h)], 'room' if lit else 'pane'); t = .11
    for s in (-1, 1): b.box((x + s * (w / 2 + t / 2), -.06, z + h / 2), (t, .09, h + .02), 'trim')
    b.box((x, -.07, z + h + t / 2), (w + 2 * t + .08, .12, t * 1.1), 'trim'); b.box((x, -.10, z - .045), (w + 2 * t + .1, .2, .08), 'trim')
    for k in range(1, cols): b.box((x - w / 2 + w * k / cols, -.055, z + h / 2), (.045, .04, h), 'trim', .005)
    for k in range(1, rows): b.box((x, -.055, z + h * k / rows), (w, .04, .04), 'trim', .005)
    if box_:
        b.box((x, -.2, z - .17), (w + .1, .22, .2), 'crate')
        for k in range(16): b.ball((x + R.uniform(-.5, .5) * w, -.2 + R.uniform(-.1, .07), z - .03 + R.uniform(-.02, .09)), R.uniform(.05, .09), R.choice(('pine', 'pine', 'coral', 'rose')), seg=8)
def house(b, loc, n, w, d, hw, hr, wall, roof='tile', horiz=True, front=(), side=(), side2=(), door=None, chimney=(.15, .5), z0=.3):
    """Gable end looks along n (towards the water). front/side: windows (x, z, w, h, cols, rows, lit[, flowers])."""
    keep = b.M; b.M = keep @ T(loc, math.atan2(n[0], -n[1])); hx = w / 2; top = hw + hr
    hwid = lambda z: hx if z < hw else max(.02, hx * (1 - (z - hw) / hr))
    b.add([(-hx, 0, 0), (hx, 0, 0), (hx, 0, hw), (0, 0, top), (-hx, 0, hw), (-hx, d, 0), (hx, d, 0), (hx, d, hw), (0, d, top), (-hx, d, hw)], [[0, 1, 2, 3, 4], [9, 8, 7, 6, 5], [1, 6, 7, 2], [0, 4, 9, 5]], wall)
    for s in (-1, 1): b.box((s * hx * .98, d / 2, -.3), (.3, d, .8), 'rock', .05)
    b.box((0, .1, -.3), (w, .3, .8), 'rock', .05); e = .2
    if horiz:
        for k in range(int(top / e)):
            z = k * e; q = hwid(z + e * .6); tilt = (-.13, 0, 0)
            b.box((R.uniform(-.004, .004), -.014, z + e / 2), (2 * q, .028, e + .02), wall, .008, tilt)
            if z + e < hw + .1:
                for s in (-1, 1): b.box((s * (hx + .014), d / 2, z + e / 2), (.028, d, e + .02), wall, .008, (0, s * -.13, 0))
    else:
        k = int(w / .19); e = w / k
        for i in range(k): x = -hx + (i + .5) * e; zt = hw + hr * (1 - abs(x) / hx) - .08; b.box((x, -.012, zt / 2), (e - .012, .03 + R.uniform(0, .014), zt), wall, .008)
        k = int(d / .19); e = d / k
        for i in range(k):
            for s in (-1, 1): b.box((s * (hx + .012), (i + .5) * e, hw / 2), (.03 + R.uniform(0, .014), e - .012, hw), wall, .008)
    for s in (-1, 1): b.box((s * (hx + .01), -.01, hw / 2), (.2, .11, hw), 'trim'); b.box((s * (hx + .02), .09, hw / 2), (.09, .2, hw), 'trim'); b.box((s * (hx + .02), d - .09, hw / 2), (.09, .2, hw), 'trim')
    for a in front: window(b, *a)
    m = b.M
    b.M = m @ T((hx, 0, 0), math.pi / 2)
    for a in side: window(b, *a)
    b.M = m @ T((-hx, d, 0), -math.pi / 2)
    for a in side2: window(b, *a)
    b.M = m
    if door is not None:
        x = door; b.box((x, -.04, 1.05), (.95, .07, 2.1), 'crate2' if wall != 'blue' else 'crate3'); b.quad([(x - .25, -.085, 1.3), (x + .25, -.085, 1.3), (x + .25, -.085, 1.85), (x - .25, -.085, 1.85)], 'room')
        for s in (-1, 1): b.box((x + s * .54, -.06, 1.08), (.13, .12, 2.2), 'trim')
        b.box((x, -.07, 2.22), (1.3, .15, .14), 'trim'); b.box((x, -.3, -.06), (1.3, .6, .14), 'rock', .03); b.ball((x + .36, -.1, 1.0), .035, 'brass', seg=10)
        b.beam((x, -.02, 2.75), (x, -.38, 2.75), .03, .03, 'iron', .005); b.lathe([(0, .1), (.04, .09), (.16, 0), (.15, -.01)], (x, -.36, 2.62), 'iron', 16); b.ball((x, -.36, 2.58), .065, 'flame', seg=10)
    # roof
    ov, oy = .38, .32; L = math.hypot(hx + ov, (hx + ov) * hr / hx); ang = math.atan2(hr, hx)
    for s in (-1, 1):
        sl = V((s * math.cos(ang), 0, -math.sin(ang))); nn = V((s * math.sin(ang), 0, math.cos(ang))); rid = V((0, 0, top + .03)); rot = Matrix((sl * s, V((0, 1, 0)), nn)).transposed()
        b.box(rid + sl * L / 2 + V((0, d / 2, 0)), (L, d + 2 * oy, .07), 'dark', .01, rot); rows = int(L / .27); cols = int((d + 2 * oy) / .3)
        for i in range(rows):
            for j in range(-1, cols + 1):
                y0 = -oy + (j + (i % 2) * .5) * .3; y1 = min(y0 + .29, d + oy); y0 = max(y0, -oy)
                if y1 - y0 < .05: continue
                p = rid + sl * ((i + .55) * L / rows) + V((0, (y0 + y1) / 2, 0)) + nn * (.062 + R.uniform(-.006, .008)); b.box(p, (L / rows * 1.18, y1 - y0, .035), roof, .012, rot @ Euler((R.uniform(-.02, .02), s * .09 + R.uniform(-.015, .015), R.uniform(-.02, .02))).to_matrix())
        for y in (-oy, d + oy): b.beam(rid + V((0, y, -.06)) - sl * .02, rid + sl * (L + .03) + V((0, y, -.06)), .07, .26, 'trim', .015, nn)
        b.box(rid + sl * L + V((0, d / 2, -.05)), (.07, d + 2 * oy, .15), 'trim', .015)
    k = int((d + 2 * oy) / .4)
    for i in range(k): b.box((0, -oy + (i + .5) * (d + 2 * oy) / k, top + .11), (.3, (d + 2 * oy) / k + .02, .1), roof, .03, (R.uniform(-.03, .03), 0, 0))
    if chimney:
        x, y = chimney[0] * w, chimney[1] * d; zc = top - abs(x) * hr / hx - .3
        for i in range(12):
            for q in range(4): a = (q + .5 * (i % 2)) * math.pi / 2; b.box((x + .14 * (1 if q in (0, 3) else -1), y + .14 * (1 if q < 2 else -1), zc + i * .115), (.29 - (.08 if (i + q) % 2 else 0), .29 - (0 if (i + q) % 2 else .08), .105), 'brick', .015)
        b.box((x, y, zc + 12 * .115), (.72, .72, .09), 'rock', .02); b.lathe([(.11, 0), (.13, .05), (.1, .1), (.12, .32), (.15, .34), (.15, .38), (.1, .38), (.1, .3)], (x, y, zc + 12 * .115 + .04), 'brick', 16)
    b.M = keep

def street_lamp(b, p, h=3.0, e='flame', s=1.0):
    """Cast iron post with a four-sided lantern."""
    keep = b.M; b.M = keep @ T(p, .35); r = s
    b.lathe([(0, 0), (.2 * r, 0), (.2 * r, .06), (.16 * r, .1), (.15 * r, .32), (.17 * r, .34), (.17 * r, .38), (.09 * r, .5), (.075 * r, .56), (.085 * r, .6), (.06 * r, .66), (.045 * r, h - .5), (.07 * r, h - .46), (.07 * r, h - .42), (.045 * r, h - .38), (.045 * r, h - .12), (.1 * r, h - .06), (.12 * r, h - .02), (0, h)], (0, 0, 0), 'iron', 24)
    for k in range(8): a = k / 8 * math.tau; b.tube([(math.cos(a) * .052 * r, math.sin(a) * .052 * r, z) for z in np.linspace(.66, h - .52, 6)], .012 * r, 'iron', 6)
    b.beam((-.34 * r, 0, h - .44), (.34 * r, 0, h - .44), .035, .035, 'iron'); [b.ball((q * .36 * r, 0, h - .44), .04 * r, 'brass', seg=12) for q in (-1, 1)]
    lo, hi, H = .13 * r, .21 * r, .46 * r; c = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for k in range(4):
        (x0, y0), (x1, y1) = c[k], c[(k + 1) % 4]; b.beam((x0 * lo, y0 * lo, h), (x0 * hi, y0 * hi, h + H), .026 * r, .026 * r, 'iron', .005); b.beam((x0 * hi, y0 * hi, h + H), (x1 * hi, y1 * hi, h + H), .035 * r, .035 * r, 'iron', .005); b.beam((x0 * lo, y0 * lo, h), (x1 * lo, y1 * lo, h), .035 * r, .035 * r, 'iron', .005)
        b.quad([(x0 * lo, y0 * lo, h), (x1 * lo, y1 * lo, h), (x1 * hi, y1 * hi, h + H), (x0 * hi, y0 * hi, h + H)], 'clear')
    q = [(.24, 0), (.245, .03), (.15, .15), (.09, .19), (.085, .25), (.11, .27), (.05, .31), (.03, .35), (.045, .385), (0, .42)]
    b.loft([[(R_ * r * 1.414 * math.cos(math.pi / 4 + k * math.pi / 2), R_ * r * 1.414 * math.sin(math.pi / 4 + k * math.pi / 2), h + H + z * r) for k in range(4)] for R_, z in q], 'iron', cap0=True)
    b.lathe([(0, 0), (.035, .01), (.06, .08), (.045, .16), (.015, .24), (0, .26)], (0, 0, h + .09 * r), e, 14); b.M = keep; return V(p) + V((0, 0, h + .36 * r))
def festoon(b, a, c, drop, n, mat_='bulb', r=.055):
    p = sag(a, c, drop, max(n * 3, 12)); b.tube(p, .012, 'black', 5)
    for k in range(1, n): q = p[round(k * (len(p) - 1) / n)]; b.cyl(q, q - V((0, 0, .09)), .022, 'black', seg=8); b.ball(q - V((0, 0, .09 + r * .9)), r, mat_, (1, 1, 1.2), 12)

# ---------------------------------------------------------------- boats
class Boat:
    """Clinker-built and a bit too round. Local frame: x forward, y port, z up, waterline z = 0."""
    def __init__(s, M_, L=8.8, B=1.65, hull='teal', top='cream', free=1.25, N=10): s.M_, s.L, s.B, s.hull, s.top, s.free, s.N = M_, L, B, hull, top, free, N
    def st(s, u):
        t = max(0, (u - .45) / .55); a = max(0, (.45 - u) / .45); b = s.B * (1 - t ** 2.7) ** .85 if t else s.B * (1 - .24 * a * a)
        return b, s.free + 1.0 * max(0, (u - .38) / .62) ** 2.1 + .22 * max(0, (.38 - u) / .38) ** 2, -.55 + .35 * t ** 4, .40 + .55 * t ** 1.5
    def p(s, u, v, side, off=0):
        b, zs, zk, pw = s.st(u); y = b * v ** pw + off * min(1, b / .25); x = -s.L / 2 + s.L * u + 1.15 * (v - .2) * max(0, (u - .55) / .45) ** 2.2 - .25 * v * max(0, (.2 - u) / .2); return V((x, side * y, zk + (zs - zk) * v))
    def build(s, b):
        b.M = s.M_; us = np.linspace(0, 1, 49); vk = [(k / s.N) ** 1.05 for k in range(s.N + 1)]; th = .032; band = []
        prof = []
        for k in range(s.N): prof += [(vk[k], th), ((vk[k] + vk[k + 1]) / 2, th * .5), (vk[k + 1], 0)]; c = 'anti' if k < 3 else s.top if k >= s.N - 2 or k == 3 else s.hull; band += [c, c, c]
        for side in (-1, 1): b.loft([[s.p(u, max(v, 1e-4), side, o) for v, o in prof] for u in us], '', closed=False, band=lambda i, k: band[k])
        b.add([s.p(0, max(v, 1e-4), -1, o) for v, o in prof] + [s.p(0, max(v, 1e-4), 1, o) for v, o in prof][::-1], [list(range(2 * len(prof)))], s.hull)
        ins = lambda u, v, side: s.p(u, v, side, -.09)
        for side in (-1, 1): b.loft([[ins(u, 1, side), ins(u, .62, side)] for u in us], s.top, closed=False)
        b.loft([[ins(u, .70, 1).lerp(ins(u, .70, -1), q) for q in np.linspace(0, 1, 12)] for u in us], 'plank', closed=False)
        g = lambda side: [s.p(u, 1, side) + V((0, 0, .03)) for u in us]; path = g(-1) + g(1)[::-1][1:]
        rings = []
        for i, q in enumerate(path): t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]); t.z = 0; t.normalize(); o = V((t.y, -t.x, 0)); rings.append([q + o * a + V((0, 0, c)) for a, c in ((.07, -.05), (.085, 0), (.07, .05), (-.12, .05), (-.13, 0), (-.12, -.05))])
        b.loft(rings, 'crate', cap0=True, cap1=True); b.beam(s.p(0, 1, -1) + V((0, 0, .03)), s.p(0, 1, 1) + V((0, 0, .03)), .2, .1, 'crate', .03)
        for side in (-1, 1): b.tube([s.p(u, .80, side, .045) for u in us[:-1]], .035, 'crate', 8)
        b.tube([s.p(1, v, 1) + V((.03, 0, 0)) for v in np.linspace(.02, 1.06, 20)], .075, 'crate', 10); q = s.p(1, 1.08, 1); b.cyl(q + V((-.1, 0, -.1)), q + V((-.1, 0, .22)), .07, 'crate')
    def deck(s, u): return s.p(u, .70, 1).z
    def name(s, b, text, u0, size=.3, v=.89, side=-1, mat_='black'):
        c = bpy.data.curves.new('n', 'FONT'); c.body = text; c.size = size; c.resolution_u = 4; c.font = font(); o = bpy.data.objects.new('n', c); bpy.context.collection.objects.link(o); me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        z0 = s.p(u0, v, side).z - size * .35; out = []
        for q in me.vertices:
            u = u0 + q.co.x / s.L * (1 if side < 0 else -1); lo = s.p(u, .5, side).z; hi = s.p(u, 1, side).z; zz = s.p(u, v, side).z - size * .35 + q.co.y; out.append(s.p(u, .5 + .5 * (zz - lo) / (hi - lo), side, .05))
        b.add(out, [list(f.vertices) for f in me.polygons], mat_); bpy.data.objects.remove(o)
def font():
    if 'f' not in M:
        try: M['f'] = bpy.data.fonts.load(os.path.join(ROOT, 'assets/font/display.woff2'))
        except Exception as e: print('font', e); M['f'] = None
    return M['f']
def rwin(b, m, w, h, r=.08, mat_='cabin', fr='brass', t=.035):
    keep = b.M; b.M = keep @ m; o, i = rrect(w + 2 * t, h + 2 * t, r + t), rrect(w, h, r)
    b.loft([[(x, 0, z) for x, z in o], [(x, -.03, z) for x, z in o], [(x * .985, -.045, z * .985) for x, z in o], [(x, -.045, z) for x, z in i], [(x, .0, z) for x, z in i]], fr)
    b.add([(x, -.012, z) for x, z in i], [list(range(len(i)))[::-1]], mat_, [[(x / w + .5, z / h + .5) for x, z in i][::-1]]); b.M = keep
def cabin(b, x, z, lx, ly, h, body='cream', roof='coral', fw=3, sw=2, rake=.14, vis=.12):
    """Wheelhouse with rounded corners, x = its middle, z = its foot."""
    ring = lambda sx, sy, zz, dx=0, r=.16: [(x + dx + a, c, zz) for a, c in rrect(sx, sy, r)]
    b.loft([ring(lx, ly, z), ring(lx, ly, z + h * .44), ring(lx + .05, ly + .05, z + h * .445), ring(lx + .05, ly + .05, z + h * .475), ring(lx, ly, z + h * .48), ring(lx * .965, ly * .95, z + h, -.0)], body, band=lambda i, k: 'crate' if i in (1, 2, 3) else body)
    b.loft([ring(lx * .9, ly * .9, z + h - .01, .04), ring(lx + .34, ly + .3, z + h, .05), ring(lx + .38, ly + .34, z + h + .05, .05, .2), ring(lx + .32, ly + .28, z + h + .1, .05), ring(lx * .6, ly * .55, z + h + .19, .03), ring(lx * .1, ly * .1, z + h + .21, .03, .02)], roof, cap0=True, cap1=True)
    wz = z + h * .735; wh = h * .36
    for k in range(fw): w = (ly - .34) / fw; y = -(ly - .34) / 2 + (k + .5) * w; rwin(b, T((x + lx / 2 * .983 + .005, y, wz), math.pi / 2, rx=-.0), w - .1, wh)
    for k in range(sw):
        w = (lx - .36) / sw; q = x - (lx - .36) / 2 + (k + .5) * w
        for sd in (-1, 1): rwin(b, T((q, sd * (ly / 2 * .974 + .006), wz), 0 if sd < 0 else math.pi), w - .1, wh)
def lifering(b, c, axis, r=.27): b.torus(c, r, .07, 'cream', axis, 40, lambda i, k: 'coral' if (i % 10) < 4 else 'cream')
def fender(b, top, mat_='coral', r=.19):
    b.tube([top, V(top) - V((0, 0, .35))], .014, 'rope', 6); c = V(top) - V((0, 0, .35 + r * 1.2)); b.lathe([(0, r * 1.45), (.05, r * 1.42), (.055, r * 1.15), (r * .5, r * .9), (r * .92, r * .35), (r, 0), (r * .85, -r * .55), (r * .5, -r * .9), (0, -r * 1.02)], c, mat_, 24, band=lambda i, k: 'black' if i < 3 else mat_)
def big_boat():
    s = Boat(T((-6.0, 17.3, W), math.radians(-37), rx=.02, ry=-.01)); b = MB(); s.build(b); d = s.deck(.4)
    cabin(b, -1.1, d - .05, 2.1, 1.9, 2.15); rz = d + 2.3
    # roof furniture, mast, derrick, rigging
    b.cyl((-1.6, .45, rz), (-1.6, .45, rz + .75), .09, 'iron'); b.cyl((-1.6, .45, rz + .6), (-1.6, .45, rz + .8), .12, 'coral'); b.lathe([(.1, 0), (.1, .03), (.3, .05), (.3, .1), (.1, .14), (0, .15)], (-.8, 0, rz + .1), 'cream', 24); b.cyl((-.8, 0, rz - .05), (-.8, 0, rz + .12), .05, 'iron')
    mx = 1.35; md = s.deck(.65); b.cyl((mx, 0, md), (mx, 0, 6.2), .1, 'crate', .055, 16); [b.torus((mx, 0, z), .095, .018, 'brass') for z in (md + .5, 3.4, 5.1)]; b.ball((mx, 0, 6.25), .09, 'brass', seg=14)
    b.cyl((mx - .1, 0, 1.95), (-2.9, .0, 3.65), .055, 'crate', .04); b.tube([(mx, 0, 5.1), (-2.85, 0, 3.66)], .011, 'black', 5); b.tube([(mx, 0, 5.9), s.p(.99, 1.04, 1)], .012, 'black', 5); b.tube([(mx, 0, 5.9), (-4.35, 0, s.p(.02, 1, 1).z)], .012, 'black', 5)
    for sd in (-1, 1): a = s.p(.60, 1, sd); b.tube([(mx, 0, 5.0), a], .012, 'black', 5); a2 = s.p(.69, 1, sd); b.tube([(mx, 0, 5.0), a2], .012, 'black', 5); [b.tube([V((mx, 0, 5.0)).lerp(a, k), V((mx, 0, 5.0)).lerp(a2, k)], .014, 'crate', 5) for k in np.linspace(.35, .92, 8)]
    b.cyl((mx, 0, 4.35), (mx + .32, 0, 4.35), .02, 'iron'); b.lathe([(0, .14), (.05, .13), (.13, .02), (.13, 0)], (mx + .32, 0, 4.3), 'iron', 16); b.ball((mx + .32, 0, 4.27), .085, 'flame', seg=12)
    # furled sail on the derrick
    n = 26; A, B_ = V((mx - .25, 0, 2.16)), V((-2.5, 0, 3.57)); b.tube([A.lerp(B_, k / n) + V((0, .01 * math.sin(k * 2.1), .05 + .03 * math.sin(k * 1.3))) for k in range(n + 1)], lambda t: .135 * (1 - .45 * t) * (1 - .28 * abs(math.sin(t * math.pi * 5.5)) ** 6) * min(1, 6 * t + .4, 8 * (1 - t) + .3), 'cloth', 16)
    for k in range(1, 6): q = A.lerp(B_, k / 5.5); b.torus(q + V((0, 0, .05)), .10 - .008 * k, .016, 'rope', B_ - A, 20)
    festoon(b, (mx, 0, 5.75), s.p(.97, 1, 1) + V((0, 0, .4)), .25, 9, r=.05); festoon(b, (mx, 0, 5.75), (-4.3, 0, 2.0), .35, 12, r=.05)
    lifering(b, (-1.1 - .0, -1.02, d + .62), (0, 1, 0)); s.name(b, 'OVERDRAFT', .685, .37)
    for u, c in ((.18, 'coral'), (.36, 'cream'), (.55, 'coral'), (.72, 'cream')): fender(b, s.p(u, 1, -1, .24), c, .2)
    # winch, hatch, deck crates, heap of net
    b.box((2.35, 0, s.deck(.76) + .18), (.7, .8, .3), 'plank', .04); b.cyl((.45, -.55, d + .5), (.45, .55, d + .5), .3, 'net2', seg=20); [b.cyl((.45, q * .62 - .04, d + .5), (.45, q * .62 + .04, d + .5), .42, 'iron', seg=24) for q in (-1, 1)]
    for k in range(3): crate(b, T((-3.1, .55 - .62 * k, s.deck(.15) + .2), .1 * k - .1), ('crate3', 'crate', 'crate2')[k], .8)
    b.ball(s.p(.86, 1.0, -1) + V((-.0, .25, .16)), .06, 'navg', seg=10); b.M = Matrix(); b.build('boat'); return s
def small_boat():
    s = Boat(T((6.95, 20.8, W), math.radians(214), rx=-.02), 6.0, 1.3, 'coral', 'cream', .95, 8); b = MB(); s.build(b); d = s.deck(.5)
    cabin(b, .55, d - .05, 1.35, 1.4, 1.75, 'cream', 'teal', 2, 1); rz = d + 1.85
    b.cyl((.2, 0, rz), (.2, 0, rz + 1.9), .05, 'crate', .03); b.cyl((.2, -.4, rz + 1.2), (.2, .4, rz + 1.2), .022, 'crate'); b.ball((.2, 0, rz + 1.95), .075, 'flame', seg=10); b.tube([(.2, 0, rz + 1.8), s.p(.99, 1.04, 1)], .01, 'black', 5); b.tube([(.2, 0, rz + 1.8), (-2.9, 0, s.p(.02, 1, 1).z)], .01, 'black', 5)
    for k in range(6): q = V((.2, 0, rz + 1.7)).lerp(V((-2.9, 0, s.p(.02, 1, 1).z + .1)), (k + 1) / 7); c = ('coral', 'cream', 'net', 'beak')[k % 4]; b.add([q, q + V((-.2, 0, -.13)), q + V((-.1, .03, -.34))], [[0, 1, 2]], c)
    lifering(b, (.55, .735, d + .5), (0, 1, 0), .22); s.name(b, 'PETTY CASH', .84, .27, side=1, v=.87)
    for u, c in ((.16, 'net'), (.34, 'beak'), (.50, 'net')): fender(b, s.p(u, 1, 1, .2), c, .16)
    for k in range(2): crate(b, T((-1.5, .3 - .6 * k, s.deck(.2) + .18), .2 * k), ('crate', 'crate2')[k], .7)
    b.M = Matrix(); b.build('boat2'); return s

# ---------------------------------------------------------------- props
def crate(b, m, mat_='crate', s=1.0, w=.66, d=.46, h=.32, fill=None):
    """Slatted fish box, origin at its foot."""
    keep = b.M; b.M = keep @ m @ Matrix.Scale(s, 4); t = .018; n = 3; sh = h / n
    for k in range(n):
        z = (k + .5) * sh; j = lambda: R.uniform(-.004, .004)
        for q in (-1, 1): b.box((j(), q * (d / 2 - t / 2), z), (w, t, sh - .014), mat_, .005, (0, R.uniform(-.008, .008), 0)); b.box((q * (w / 2 - t / 2 - .001), j(), z), (t, d - 2 * t, sh - .014), mat_, .005)
    for a in (-1, 1):
        for q in (-1, 1): b.box((a * (w / 2 - .055), q * (d / 2 + .009), h / 2), (.07, .018, h + .005), mat_, .005); b.box((a * (w / 2 - t - .02), q * (d / 2 - t - .02), h / 2), (.04, .04, h - .01), mat_, .005); [b.ball((a * (w / 2 - .055), q * (d / 2 + .019), (k + .5) * sh), .008, 'iron', seg=6) for k in range(n)]
    for k in range(5): b.box((0, -d / 2 + (k + .5) * d / 5, .012), (w - .03, d / 5 - .01, .018), mat_, .004)
    if fill:
        b.box((0, 0, h * .35), (w - .05, d - .05, h * .6), 'dark')
        for k in range(150 if fill == 'sand' else 0): pass
    b.M = keep
def buoy(b, m, c1='coral', c2='cream', r=.16, L=.46):
    """Lobster-pot marker: painted float on a stick."""
    keep = b.M; b.M = keep @ m; p = [(.0, 0), (.05, 0), (r * .55, .025), (r * .86, .09), (r, .17), (r, .185), (r, L - .2), (r, L - .185), (r * .93, L - .1), (r * .6, L - .02), (.045, L), (0, L)]
    b.lathe(p, (0, 0, 0), c1, 28, band=lambda i, k: c2 if i in (5, 4, 8, 9) else c1); b.cyl((0, 0, -.3), (0, 0, L + .34), .02, 'crate', seg=10); b.torus((0, 0, L + .28), .03, .008, 'rope', (1, 0, 0), 14); b.M = keep
def floatball(b, c, r, mat_='float', net_='rope'):
    b.ball(c, r, mat_, seg=28)
    if net_:
        q = Euler((R.uniform(-.5, .5), R.uniform(-.5, .5), R.uniform(0, 3))).to_matrix(); rr = r * 1.025
        for k in range(6):
            a = k / 6 * math.pi; n = q @ V((math.cos(a), math.sin(a), 0)); b.torus(c, rr, .006, net_, n, 30)
        for z in (-.5, 0, .5): b.torus(V(c) + q @ V((0, 0, z * rr)), rr * math.sqrt(1 - z * z), .006, net_, q @ V((0, 0, 1)), 30)
def coil(b, c, r0=.26, r=.026, turns=3, layers=3):
    p = []
    for l in range(layers):
        for k in range(turns * 20): t = k / (turns * 20); q = t if l % 2 == 0 else 1 - t; rr = r0 - q * turns * r * 2.05 + .008 * math.sin(k * .7 + l); a = (k + l * turns * 20) / 20 * math.tau; p.append((c[0] + rr * math.cos(a), c[1] + rr * math.sin(a), c[2] + r + l * r * 1.75 + .004 * math.sin(k * .31)))
    e = V(p[-1]); p = [(c[0] + r0 * 1.0 + .5, c[1] - .32, c[2] + r), (c[0] + r0 + .3, c[1] - .42, c[2] + r), (c[0] + r0 + .1, c[1] - .2, c[2] + r)] + p; b.rope(p, r)
def bollard(b, p, s=1):
    b.lathe([(max(q.x, 0), q.z) for q in spline([(x, 0, z) for x, z in [(0, 0), (.25 * s, 0), (.26 * s, .03), (.24 * s, .07), (.16 * s, .11), (.13 * s, .18), (.125 * s, .34), (.14 * s, .4), (.2 * s, .44), (.215 * s, .48), (.2 * s, .53), (.12 * s, .565), (0, .575)]], .012)], p, 'iron', 48)
def barrel(b, p, h=.72, r=.24, lid=True):
    n = 18
    for k in range(n):
        a0, a1 = (k + .03) / n * math.tau, (k + .97) / n * math.tau; rg = []
        for i in range(9): z = i / 8; rr = r * (1 + .2 * math.sin(z * math.pi)); rg.append([(p[0] + q * math.cos(a), p[1] + q * math.sin(a), p[2] + z * h) for q, a in ((rr, a0), (rr * 1.008, (a0 + a1) / 2), (rr, a1), (rr - .025, a1), (rr - .025, a0))])
        b.loft(rg, 'crate', cap0=True, cap1=True)
    for z in (.06, .2, .8, .94): rr = r * (1 + .2 * math.sin(z * math.pi)) + .004; b.lathe([(rr, z * h - .022), (rr + .007, z * h - .02), (rr + .007, z * h + .02), (rr, z * h + .022)], p, 'iron', 48)
    if lid: b.lathe([(0, .0), (r * .97, 0), (r * .97, .0)], (p[0], p[1], p[2] + h - .04), 'plank', 32)
def pot(b, m, w=.72, d=.44, h=.36):
    """Lobster pot: three hoops, slats and netting."""
    keep = b.M; b.M = keep @ m; arc = lambda x, k=1.0: [(x, k * d / 2 * math.cos(a), .05 + k * (h - .05) * math.sin(a)) for a in np.linspace(0, math.pi, 20)]
    for k in range(4): b.box((0, -d / 2 + (k + .5) * d / 4, .02), (w, d / 4 - .03, .03), 'crate', .006)
    for x in (-w / 2 + .02, 0, w / 2 - .02): b.tube(arc(x), .016, 'dark', 8)
    for a in np.linspace(.0, math.pi, 7): b.beam((-w / 2, d / 2 * 1.02 * math.cos(a), .05 + (h - .04) * math.sin(a)), (w / 2, d / 2 * 1.02 * math.cos(a), .05 + (h - .04) * math.sin(a)), .03, .014, 'crate', .004, (0, math.cos(a), math.sin(a)))
    for i in range(1, 13): b.tube(arc(-w / 2 + i * w / 13 + .0, .965), .0045, 'net2', 5)
    for x in (-w / 2 + .02, w / 2 - .02):
        for i in range(-4, 5): y = i * d / 9; z = .05 + (h - .05) * math.sqrt(max(0, 1 - (2 * y / d) ** 2)); b.tube([(x, y, .04), (x, y, z)], .0045, 'net2', 5)
        for z in np.linspace(.09, h - .05, 5): y = d / 2 * math.sqrt(max(0, 1 - ((z - .05) / (h - .05)) ** 2)); b.tube([(x, -y, z), (x, y, z)], .0045, 'net2', 5)
    b.M = keep
def gull(b, m, s=1.0):
    keep = b.M; b.M = keep @ m @ Matrix.Scale(s, 4)   # faces +x
    sp = [(.195, .395, .012), (.19, .398, .03), (.165, .405, .05), (.13, .405, .056), (.10, .385, .05), (.085, .345, .052), (.075, .30, .07), (.05, .25, .092), (0, .215, .105), (-.07, .205, .098), (-.14, .205, .07), (-.20, .205, .042), (-.27, .205, .025), (-.31, .205, .012)]; rg = []
    for i, (x, z, r) in enumerate(sp): rg.append([(x + (z - .25) * 0, r * (1 if i < 10 else 1.15) * math.cos(a), z + r * (1 if i < 10 else .55) * math.sin(a)) for a in np.linspace(0, math.tau, 20, endpoint=False)])
    b.loft(rg, 'gull', cap0=True, cap1=True)
    for q in (-1, 1):
        w = [(.05, .245, .02, .01), (.02, .25, .07, .03), (-.06, .24, .078, .034), (-.15, .225, .06, .026), (-.24, .215, .035, .016), (-.33, .212, .018, .01), (-.38, .212, .005, .004)]
        b.loft([[(x, q * (.085 - .35 * max(0, -x - .05) * .5) + q * t * math.cos(a), z + hh * math.sin(a)) for a in np.linspace(0, math.tau, 14, endpoint=False)] for x, z, hh, t in w], 'wing', cap0=True, cap1=True, band=lambda i, k: 'black' if i > 3 else 'wing')
        b.cyl((0, q * .035, .12), (.01, q * .035, .0), .008, 'beak', seg=8); b.ball((.03, q * .035, .004), .022, 'beak', (1.5, .9, .3), 8); b.ball((.165, q * .046, .418), .0095, 'black', seg=10)
    b.loft([[(x, r * math.cos(a) * .7, z + r * math.sin(a)) for a in np.linspace(0, math.tau, 12, endpoint=False)] for x, z, r in ((.19, .397, .022), (.23, .393, .019), (.265, .385, .013), (.28, .374, .004))], 'beak', cap0=True, cap1=True); b.M = keep
def flying(b, c, s, a, f=.5):
    """A far gull: two bent wings."""
    keep = b.M; b.M = keep @ T(c, a, rx=R.uniform(-.3, .3), s=s); b.tube([(-.25, 0, 0), (0, 0, .02), (.25, 0, .01)], lambda t: .06 * math.sin(.3 + t * 2.5), 'gull', 8)
    for q in (-1, 1): b.loft([[(.09 - y * .1, q * y * 1.0, z), (-.0 - y * .1, q * y, z + .015), (-.1 * (1 - y * .7) - y * .16, q * y, z)] for y, z in ((0, 0), (.25, f * .18), (.5, f * .26), (.75, f * .2), (1.0, f * .06))], 'wing', band=lambda i, k: 'black' if i == 3 else 'wing')
    b.M = keep
def drape(boxes, c, size, rz=.78, cell=.058, mat_='net', frames=70, lift=.25):
    """A real cloth drop over boxes, then every thread becomes a cord. boxes: (centre, size, rz)."""
    n = int(size / cell); col = []
    for p, s, a in list(boxes) + [((c[0], c[1], -.25), (6, 6, .5), 0)]: bpy.ops.mesh.primitive_cube_add(size=1, location=p, rotation=(0, 0, a)); o = bpy.context.object; o.scale = s; o.modifiers.new('c', 'COLLISION'); o.collision.thickness_outer = .012; o.collision.cloth_friction = 40; col.append(o)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=n, y_subdivisions=n, size=size, location=c, rotation=(0, 0, rz)); g = bpy.context.object
    for q in g.data.vertices: q.co.z += R.uniform(0, .006) + .1 * noise.noise(q.co * 2.2)
    k = g.modifiers.new('k', 'CLOTH'); k.settings.quality = 7; k.settings.mass = .25; k.settings.bending_stiffness = .05; k.settings.tension_stiffness = 12; k.settings.shear_stiffness = .6; k.collision_settings.distance_min = .012; k.collision_settings.use_self_collision = False; k.point_cache.frame_end = frames
    sc = bpy.context.scene
    for f in range(1, frames + 1): sc.frame_set(f)
    me = g.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); p = [g.matrix_world @ q.co for q in me.vertices]; N = round(math.sqrt(len(p))); b = MB(); grid = [[p[i * N + j] for j in range(N)] for i in range(N)]
    for i in range(N): edge = i in (0, N - 1); b.tube(grid[i], .011 if edge else .0045, 'rope' if edge else mat_, 5); b.tube([grid[j][i] for j in range(N)], .011 if edge else .0045, 'rope' if edge else mat_, 5)
    for i in range(N):
        for j in range(N):
            if 0 < i < N - 1 and 0 < j < N - 1: b.ball(grid[i][j], .0085, mat_, seg=6)
            elif (i + j) % 4 == 0: a = grid[i][min(j + 1, N - 1)] - grid[i][max(j - 1, 0)] if i in (0, N - 1) else grid[min(i + 1, N - 1)][j] - grid[max(i - 1, 0)][j]; b.lathe([(0, -.06), (.02, -.058), (.036, -.03), (.04, 0), (.036, .03), (.02, .058), (0, .06)], grid[i][j] + V((0, 0, .02)), 'cork', 12, axis=a)
    for o in col + [g]: bpy.data.objects.remove(o)
    sc.frame_set(1); return b.build('net', wn=False)

# ---------------------------------------------------------------- the quay in front
def sheet(name, x0, x1, y0, y1, step, fz, mat_, skirt=None):
    """Height field from numpy; skirt = how deep the rim drops."""
    nx, ny = max(3, int((x1 - x0) / step)), max(3, int((y1 - y0) / step)); x, y = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(y0, y1, ny)); z = fz(x, y)
    if skirt: z[0], z[-1], z[:, 0], z[:, -1] = (-skirt,) * 4
    i = np.arange(nx * ny).reshape(ny, nx); return np.stack([x, y, z], -1).reshape(-1, 3), np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
def np_mesh(name, parts, mat_):
    o = 0; v, f = [], []
    for a, b in parts: v.append(a); f.append(b + o); o += len(a)
    v, f = np.concatenate(v).astype(np.float32), np.concatenate(f).astype(np.int32); me = bpy.data.meshes.new(name); me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel()); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(len(f), dtype=np.int32) * 4)
    me.polygons.foreach_set('use_smooth', np.ones(len(f), bool)); me.update(calc_edges=True); me.materials.append(M[mat_]); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); return ob
def stone_mat():
    """Old granite: every block its own tone, lichen and stains, polished by feet, damp in places."""
    m = isl(mat('stone', '#9C9094', .6, bump=.9, bump_scale=34, vary=.2), .26, .022); n, l = nt(m); b = n['Principled BSDF']; c = n.new('ShaderNodeTexCoord')
    def tex(sc, det=6, ro=.6): t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = sc; t.inputs['Detail'].default_value = det; t.inputs['Roughness'].default_value = ro; l.new(c.outputs['Object'], t.inputs['Vector']); return t.outputs[0]
    def rng(s_, a, z, lo=0, hi=1): r = n.new('ShaderNodeMapRange'); r.inputs[1].default_value, r.inputs[2].default_value, r.inputs[3].default_value, r.inputs[4].default_value = a, z, lo, hi; l.new(s_, r.inputs[0]); return r.outputs[0]
    def mix(f, col, mode='MIX'): x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = mode; i = b.inputs['Base Color']; l.new(i.links[0].from_socket, x.inputs[6]); x.inputs[7].default_value = col; l.new(f, x.inputs[0]); l.new(x.outputs[2], i)
    mix(rng(tex(2.3, 9, .68), .55, .72, 0, .55), lin('#B89A78')); mix(rng(tex(7, 8, .7), .58, .70, 0, .5), lin('#5E5568')); mix(rng(tex(95, 3), .58, .68, 0, .5), lin('#4B4450')); mix(rng(tex(80, 3), .30, .38, .45, 0), lin('#D8C8C0'))
    damp = tex(.75, 5); mix(rng(damp, .46, .58), (.52, .50, .58, 1), 'MULTIPLY'); l.new(rng(damp, .46, .58, .50, .11), b.inputs['Roughness'])
    u = n.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .35; u.inputs['Distance'].default_value = .006; l.new(tex(130, 4), u.inputs['Height']); l.new(b.inputs['Normal'].links[0].from_socket, u.inputs['Normal']); l.new(u.outputs[0], b.inputs['Normal']); return m
def puddle_mat():
    m = bpy.data.materials.new('puddle'); m.use_nodes = True; n, l = nt(m); n.clear(); o, t, g, f, x = (n.new('ShaderNode' + k) for k in ('OutputMaterial', 'BsdfTransparent', 'BsdfGlossy', 'Fresnel', 'MixShader')); t.inputs[0].default_value = (.50, .47, .55, 1); g.inputs['Roughness'].default_value = .015; f.inputs[0].default_value = 1.45
    l.new(f.outputs[0], x.inputs[0]); l.new(t.outputs[0], x.inputs[1]); l.new(g.outputs[0], x.inputs[2]); l.new(x.outputs[0], o.inputs[0]); return m
def quay():
    M['stone'], M['puddle'], M['joint'] = stone_mat(), puddle_mat(), worn(mat('joint', '#B99C7A', .95, bump=.9, bump_scale=200, vary=.2), '#6d6a48', .50, .60, 2.2)
    st = .014 if FINAL or os.environ.get('CROP') else .03; slabs = []; low = lambda x, y: .013 * fbm(x * .42 + 3.3, y * .7, 3, 71)
    def slab(x0, x1, y0, y1, r, lift=0):
        k = R.randint(0, 999); tx, ty, dz = R.uniform(-.006, .006), R.uniform(-.008, .008), R.uniform(-.004, .004) + lift; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; c = .045
        def fz(x, y):
            qx, qy = np.abs(x - cx) - (x1 - x0) / 2 + c, np.abs(y - cy) - (y1 - y0) / 2 + c; d = c - np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - np.minimum(np.maximum(qx, qy), 0)
            d = d - .008 * (fbm(x * 7 + k, y * 7, 3, k) + .12) - .035 * np.maximum(0, fbm(x * 3.1 + k, y * 3.1, 2, k + 9) - .22); e = np.clip(d / r, 0, 1); z = -r * 1.4 * (1 - np.sqrt(1 - (1 - e) ** 2)) - np.maximum(0, -d) * 2.5
            return z + low(x, y) + .0045 * fbm(x * 4 + k, y * 4, 3, k + 3) + .0030 * fbm(x * 20, y * 20, 4, 5, .6) + (x - cx) * tx + (y - cy) * ty + dz
        g = .003; slabs.append(sheet('s', x0 + g, x1 - g, y0 + g, y1 - g, st, fz, 'stone', .3))
    y, row = 2.6, 0
    while y < 7.45:
        y1 = min(y + (.56, .48, .62, .52, .58)[row % 5], 7.5); y1 = 7.5 if 7.5 - y1 < .3 else y1; x = -5.4 + R.uniform(-.5, 0)
        while x < 5.2: w = R.uniform(.50, 1.08); slab(x, x + w, y, y1, .03); x += w
        y = y1; row += 1
    x = -6.0
    while x < 6: w = R.uniform(1.0, 1.5); slab(x, x + w, 7.5, 8.35, .055, .045); x += w
    np_mesh('slabs', slabs, 'stone'); np_mesh('joints', [sheet('j', -6, 6, 2.5, 8.3, .03, lambda x, y: -.011 + low(x, y) + .016 * fbm(x * 1.7, y * 1.7, 4, 81) + .004 * fbm(x * 14, y * 14, 3, 83), 'joint')], 'joint')
    np_mesh('puddles', [sheet('p', -6, 6, 2.5, 7.47, 2, lambda x, y: x * 0 - .0095, 'puddle')], 'puddle').visible_shadow = False
    b = MB()
    for k in range(260):   # what the tide and the gulls leave behind
        x, y = R.uniform(-4, 4), R.uniform(3.2, 7.4); q = R.choice((.006, .008, .011, .015)) * (.6 if abs(x) < 1.6 else 1); b.ball((x, y, float(low(np.array([x]), np.array([y]))[0]) + q * .3), q, R.choice(('rock', 'smooth', 'smooth', 'joint')), (1, R.uniform(.6, 1), .6), 8)
    b.build('pebbles')
def props(s1, s2):
    b = MB(); g = T
    # left: crates, net, floats, lantern
    L = lambda x, y: V((fx(x, y), y, 0)); A = L(.062, 7.25); A2 = L(.165, 7.0)
    crate(b, T(A, .12), 'crate2'); crate(b, T(A + V((.02, .01, .33)), -.05), 'crate'); crate(b, T(A2 + V((0, .1, 0)), -.16), 'crate', fill=1)
    boxes = [(A + V((0, 0, .33)), (.66, .46, .65), .08), (A2 + V((0, .1, .16)), (.66, .46, .33), -.16)]
    for k in range(7): a = k * 1.05; c = A2 + V((.0, .1, .36)) + V(((-.2, 0, .21, -.1, .12, .0, .22)[k], (-.1, -.12, -.08, .09, .1, 0, .1)[k], (0, .01, 0, .0, .01, .15, .0)[k])); floatball(b, c, (.1, .105, .1, .1, .105, .1, .07)[k])
    b.rope([A + V((-.28, -.2, .67)), A + V((-.2, -.3, .5)), A + V((.1, -.3, .52)), A + V((.28, -.2, .67))], .014)
    lantern = storm(b, A + V((-.06, -.0, .665)))
    buoy(b, T(L(.232, 7.0) + V((0, .0, .2)), .4, rx=1.45, ry=.1), 'coral', 'cream', .125, .36); buoy(b, T(L(.215, 6.72) + V((0, 0, .13)), 2.1, rx=1.52), 'net', 'cream', .125, .36)
    coil(b, L(.155, 6.15), .27, .024); bollard(b, L(.262, 7.9) + V((0, 0, .05)), .9)
    def moor(p, s, e):   # two turns round the bollard, over the edge, up to the boat
        q = s.M_ @ e; t = (q - p).normalized(); n = V((-t.y, t.x, 0)).normalized(); f = V((t.x, t.y, 0)).normalized(); w = [p + (n * math.cos(a) - f * math.sin(a)) * .145 + V((0, 0, .012 * a)) for a in np.linspace(0, math.tau * 2, 30)]
        b.rope(w + [p + n * .1 + f * .22 + V((0, 0, .06))] + [(p + f * .3).lerp(q, k) - V((0, 0, 1.0 * 4 * k * (1 - k) * (1 - .35 * k))) for k in np.linspace(.08, 1, 14)], .024)
    moor(L(.262, 7.9) + V((0, 0, .22)), s1, s1.p(.945, 1.03, -1)); moor(L(.742, 7.95) + V((0, 0, .2)), s2, s2.p(.84, 1.03, 1))
    # right: barrel, pots, buoys on a rail, lamp
    P = L(.872, 7.15); barrel(b, P); Q = L(.955, 7.1); pot(b, T(Q, -.15)); pot(b, T(Q + V((.02, .02, .375)), .1)); pot(b, T(L(.90, 6.25), .32), .62, .4, .33)
    bollard(b, L(.742, 7.95) + V((0, 0, .05)), .8); floatball(b, L(.835, 6.75) + V((0, 0, .13)), .13, 'coral', None); floatball(b, L(.80, 6.9) + V((0, 0, .1)), .1, 'beak', None)
    gull(b, T(Q + V((-.03, .02, .735)), math.radians(208)), .95)
    lamp = street_lamp(b, L(.788, 7.78) + V((0, 0, .05)), 2.72, s=1.05)
    for k, (c1, c2) in enumerate((('coral', 'cream'), ('beak', 'teal'), ('teal', 'cream'))): a = L(.788, 7.78) + V((.0, 0, 1.55 - .16 * k)); q = a + V(((-.17, .02, .18)[k], (-.16, -.24, -.14)[k], -.62)); b.tube([a, q + V((0, 0, .5))], .008, 'rope', 5); buoy(b, T(q, k, rx=.05 * (k - 1)), c1, c2, .105, .34)
    b.M = Matrix(); b.build('props'); drape(boxes, A + V((.28, -.06, 1.0)), 1.4); return lantern, lamp
def storm(b, p):
    """Brass storm lantern."""
    b.lathe([(0, 0), (.085, 0), (.09, .015), (.08, .05), (.045, .065), (.05, .085), (.03, .09)], p, 'brass', 28); b.lathe([(.045, .085), (.066, .12), (.07, .16), (.055, .21), (.04, .24)], p, 'clear', 28); b.lathe([(.045, .235), (.075, .245), (.06, .28), (.035, .295), (.035, .32), (.05, .33), (0, .35)], p, 'brass', 28)
    b.lathe([(0, .09), (.014, .1), (.022, .13), (.012, .17), (0, .2)], p, 'flame', 12)
    for q in (-1, 1): b.tube([V(p) + V((q * .085, 0, .03)), V(p) + V((q * .1, 0, .12)), V(p) + V((q * .095, 0, .22)), V(p) + V((q * .05, 0, .27))], .007, 'brass', 8)
    b.tube([V(p) + V((.1 * math.cos(a), .03 * math.sin(a), .22 + .2 * math.sin(a))) for a in np.linspace(0, math.pi, 16)], .004, 'steel', 6); return V(p) + V((0, 0, .2))

# ---------------------------------------------------------------- far side
def town():
    b = MB(); w = lambda x, z, c=2, r=3, lit=True, fl=False, ww=.85, h=1.25: (x, z, ww, h, c, r, lit, fl)
    n1 = V((.80, -.60)); house(b, (-10.3, 24.2, .3), n1, 5.4, 6.5, 4.3, 2.9, 'red', 'tile', True, [w(-1.5, .95, fl=True), w(1.5, .95, fl=True), w(-1.35, 3.1), w(.0, 3.1), w(1.35, 3.1), w(0, 5.2, 2, 2, ww=.7, h=.8)], [w(1.6, .95), w(4.4, .95), w(1.6, 3.0), w(4.4, 3.0, lit=False)], [w(1.6, 3.0), w(4.4, .95)], 0, (.2, .55))
    house(b, (-9.7, 31.6, .3), V((.84, -.54)), 4.6, 6, 3.6, 2.7, 'ochre', 'tile2', False, [w(-1.3, .95), w(-1.0, 3.2), w(1.0, 3.2, lit=True)], [w(1.5, .95), w(4, .95), w(2.6, 2.4, lit=False, h=.9)], [w(1.5, 1.2), w(4, 1.2)], .9, (-.2, .4))
    house(b, (-9.5, 38.4, .3), V((.86, -.50)), 4.8, 6, 4.2, 2.6, 'white', 'tile3', True, [w(-1.4, .95), w(1.4, .95), w(-1.2, 3.1), w(1.2, 3.1)], [w(1.6, .95), w(4.2, 3.0)], [w(1.6, 3.0)], 0, (.2, .5))
    house(b, (-9.4, 45.6, .3), V((.9, -.44)), 4.6, 6, 3.4, 2.6, 'blue', 'tile', True, [w(-1.3, .95), w(0, 3.3), w(1.3, .95)], [w(1.6, .95)], [], 0)
    house(b, (-15.8, 34, 1.5), V((.7, -.7)), 5, 6, 4.6, 2.8, 'green', 'tile2', True, [w(-1.3, 3.2), w(1.3, 3.2)], [], [w(2, 3)], None)
    # right bank
    house(b, (12.9, 30.2, .3), V((-.70, -.71)), 5.0, 6, 3.9, 2.8, 'blue', 'tile2', True, [w(-1.5, .95, fl=True), w(1.5, .95, fl=True), w(-1.1, 3.15), w(1.1, 3.15), w(0, 4.9, 2, 2, ww=.7, h=.7)], [w(1.6, .95), w(4.2, .95), w(1.6, 2.9)], [w(4.2, .95), w(1.6, .95), w(4.2, 2.9), w(1.6, 2.9)], 0, (-.2, .5))
    house(b, (12.7, 38, .5), V((-.78, -.62)), 4.6, 6, 3.3, 2.6, 'rose', 'tile', False, [w(-1.3, .95), w(-.9, 3.2), w(.9, 3.2)], [], [w(1.6, 1), w(4.2, 1)], .9)
    house(b, (12.4, 45.4, .7), V((-.84, -.54)), 4.6, 5.5, 4, 2.6, 'white', 'tile2', True, [w(-1.3, .95), w(1.3, .95), w(-1.1, 3), w(1.1, 3)], [], [w(1.6, 1), w(4, 3)], 0)
    house(b, (20, 41, 4.2), V((-.6, -.8)), 5, 6, 3.6, 2.8, 'red', 'tile3', True, [w(-1.3, 1.2), w(1.3, 1.2), w(0, 3.6)], [], [w(2, 1.2), w(4.4, 1.2)], None)
    house(b, (18.6, 52, 5.2), V((-.7, -.7)), 4.6, 5.5, 3.4, 2.6, 'ochre', 'tile', False, [w(-1.2, 1.1), w(1.2, 1.1), w(0, 3.4)], [], [w(2, 1.2)], None)
    b.M = T((12.9, 30.2, .3), math.atan2(-.70, .71)) @ T((-1.02, -.13, 3.13), s=1.15)   # the harbour master's cat, on a warm sill
    b.ball((0, 0, .13), .11, 'black', (.95, .75, 1.25), 16); b.ball((-.05, -.01, .31), .075, 'black', (1.05, .9, .92), 16); b.tube([(.08, 0, .04), (.17, -.02, .03), (.24, -.03, .0), (.26, -.03, -.1), (.23, -.03, -.17)], .018, 'black', 8)
    for q in (-1, 1): b.cyl((-.05 + q * .045, -.01, .35), (-.05 + q * .058, -.01, .425), .028, 'black', .003, 8)
    b.M = Matrix()
    # quays on both sides: stone wall, timber front, piles
    def bank(x, s, y0, y1, z=.3):
        b.box((x + s * 15, (y0 + y1) / 2, z - 1.6), (30, y1 - y0, 3.2), 'rock', .08)
        for k in range(int((y1 - y0) / .32)): b.box((x - s * .25, y0 + (k + .5) * .32, z + .06), (2.6, .3, .09), 'plank', .012, (0, 0, R.uniform(-.01, .01)))
        for k in range(int((y1 - y0) / 1.9) + 1): y = y0 + .2 + k * 1.9; b.cyl((x - s * 1.45, y, W - 1), (x - s * 1.45, y, z + .55 + R.uniform(-.1, .25)), .15, 'dark', .13, 14)
        for zz in (z - .15, z - .8): b.beam((x - s * 1.62, y0, zz), (x - s * 1.62, y1, zz), .12, .22, 'dark', .02)
        for k in range(int((y1 - y0) / .9)): b.box((x + s * .1 + R.uniform(-.05, .05), y0 + (k + .5) * .9, W + .3 + (k % 2) * .5), (.5, .86, .6), 'rock', .08)
    bank(-7.0, -1, 20.6, 50); bank(10.2, 1, 25.5, 51)
    L = []
    for p in ((-6.9, 22.3, .35), (-6.9, 29.6, .35), (-6.9, 36.9, .35), (-6.9, 44.2, .35)): L.append(street_lamp(b, p, 3.3, s=1.25))
    for p in ((10.1, 27.2, .35), (10.1, 34.4, .35), (10.1, 41.8, .35)): L.append(street_lamp(b, p, 3.3, s=1.25))
    for a, c in zip(L[:3], L[1:4]): festoon(b, a + V((0, 0, .6)), c + V((0, 0, .6)), .75, 11, r=.07)
    for a, c in zip(L[4:6], L[5:7]): festoon(b, a + V((0, 0, .6)), c + V((0, 0, .6)), .75, 11, r=.07)
    festoon(b, (-8.9, 23.2, 5.0), L[0] + V((0, 0, .6)), .35, 7, r=.07)
    for x, y, z in ((-7.6, 25.8, .4), (-7.5, 26.6, .4), (-7.6, 33.4, .4), (10.9, 29.6, .4), (10.8, 36, .4), (10.9, 37, .4)):
        for k in range(R.choice((2, 3))): crate(b, T((x + R.uniform(-.1, .1), y, z + k * .42), R.uniform(-.3, .3) + 1.5), R.choice(('crate', 'crate2', 'crate3')), 1.3)
    for x, y in ((-7.4, 24.3), (-7.5, 31), (11, 32.2)): barrel(b, (x, y, .4), .95, .33)
    b.build('town'); return L
def rocks(b, c, n, spread, r, seed=0):
    for k in range(n):
        p = V(c) + V((R.gauss(0, spread[0]), R.gauss(0, spread[1]), R.uniform(-.5, .2) * r)); q = r * R.uniform(.5, 1.25); s1 = R.uniform(0, 99); m = Euler((R.uniform(0, 3), R.uniform(0, 3), R.uniform(0, 3))).to_matrix(); rg = []
        for i in range(8):
            rg.append([])
            for j in range(12): a, e = j / 12 * math.tau, i / 7 * math.pi; d = V((math.sin(e) * math.cos(a), math.sin(e) * math.sin(a), -math.cos(e))); w = 1 / max(abs(d.x), abs(d.y) * 1.1, abs(d.z) * 1.3, (abs(d.x) + abs(d.y) + abs(d.z)) * .62); rg[-1].append(p + (m @ (d * w * q * (1 + .16 * noise.noise(d * 1.7 + V((s1, 0, 0)))))) * .8)
        b.loft(rg, 'rock')
def lighthouse(x=4.75, y=52):
    b = MB(); z0 = 1.5; r = lambda t: 2.75 - 1.15 * t ** .85; H = 13.6; n = 60; b.M = T((x, y, z0))
    prof = [(0, -2), (3.4, -2), (3.4, .35), (3.25, .5), (3.0, .5)] + [(r(i / n), .5 + (H - .5) * i / n) for i in range(n + 1)] + [(r(1) + .1, H + .05), (r(1) + .45, H + .35), (r(1) + .95, H + .55), (r(1) + .95, H + .75), (0, H + .75)]
    b.lathe(prof, (0, 0, 0), 'lcream', 72, band=lambda i, k: 'rock' if i < 4 else ('lcoral' if (i - 5) in range(12, 24) or (i - 5) in range(36, 48) else 'lcream') if i < n + 5 else 'lcream')
    for h in (.5 + (H - .5) * k / 5 for k in range(1, 5)): b.torus((0, 0, h), r((h - .5) / (H - .5)) + .01, .045, 'lcream', seg=72)
    g = H + .75; gr = r(1) + .85
    for k in range(20): a = k / 20 * math.tau; b.cyl((gr * math.cos(a), gr * math.sin(a), g), (gr * math.cos(a), gr * math.sin(a), g + .95), .03, 'iron', seg=8)
    for h in (.35, .65, .97): b.torus((0, 0, g + h), gr, .028 if h < .9 else .045, 'iron', seg=60)
    for k in range(12): a = (k + .5) / 12 * math.tau; b.beam((r(1) * math.cos(a), r(1) * math.sin(a), H - .5), ((r(1) + .8) * math.cos(a), (r(1) + .8) * math.sin(a), H + .5), .12, .16, 'lcream', .03)
    lr = 1.25; b.lathe([(lr + .12, g), (lr + .12, g + .6), (lr + .05, g + .68), (0, g + .68)], (0, 0, 0), 'lcoral', 48); lz = g + .68; lh = 1.9
    for k in range(10): a = k / 10 * math.tau; b.cyl((lr * math.cos(a), lr * math.sin(a), lz), (lr * math.cos(a), lr * math.sin(a), lz + lh), .045, 'iron', seg=8)
    b.torus((0, 0, lz + lh * .5), lr, .03, 'iron', seg=60); b.lathe([(lr - .03, lz), (lr - .03, lz + lh)], (0, 0, 0), 'clear', 40)
    b.lathe([(lr - .1, lz + lh - .03), (lr + .32, lz + lh), (lr + .34, lz + lh + .12), (lr + .1, lz + lh + .22), (lr * .92, lz + lh + .55), (lr * .68, lz + lh + .95), (lr * .32, lz + lh + 1.25), (.2, lz + lh + 1.34), (.16, lz + lh + 1.5), (.0, lz + lh + 1.52)], (0, 0, 0), 'lcoral', 48); b.ball((0, 0, lz + lh + 1.68), .24, 'brass', seg=20); b.cyl((0, 0, lz + lh + 1.8), (0, 0, lz + lh + 3.0), .035, 'iron', .015)
    b.lathe([(0, .3), (.3, .32), (.42, .6), (.48, .9), (.42, 1.2), (.3, 1.48), (0, 1.5)], (0, 0, lz), 'beacon', 24)
    for k, h in ((.15, 3.2), (-.35, 6.6), (.3, 9.9)): a = -math.pi / 2 + k - .1; q = r((h - .5) / (H - .5)); rwin(b, T((math.cos(a) * (q + .0), math.sin(a) * (q + .0), h + .4), a + math.pi / 2, rx=.0), .55, .95, .26, 'cabin', 'trim', .12)
    a = -math.pi / 2 - .55; b.M = b.M @ T((math.cos(a) * 2.72, math.sin(a) * 2.72, .5), a + math.pi / 2); b.box((0, 0, 1.1), (1.2, .3, 2.2), 'crate2', .03); b.box((0, -.02, 2.3), (1.6, .5, .2), 'trim', .03); [b.box((q * .68, -.02, 1.1), (.18, .42, 2.3), 'trim', .03) for q in (-1, 1)]; b.ball((0, -.35, 2.7), .12, 'flame', seg=10)
    b.M = Matrix(); top = V((x, y, z0 + lz + .9))
    house(b, (x + 5.2, y + .5, 1.5), V((-.25, -.97)), 3.6, 4.4, 2.3, 2.0, 'white', 'tile2', True, [(-.9, .8, .7, .95, 2, 2, True), (.9, .8, .7, .95, 2, 2, True), (0, 2.6, .5, .6, 2, 2, True)], [], [], None, (.2, .5))
    b.box((x + 3.3, y + 3, -.4), (10, 9, 3.7), 'rock', .6); rocks(b, (x + 2, y - 2, -.6), 60, (4.4, 1.7), 1.25); rocks(b, (x + 10, y, -.9), 40, (4, 1.6), 1.1); rocks(b, (x - 3.5, y, -1.0), 14, (1.2, 1.5), 1.0); b.build('light', 42); return top
def beam(p, d, L, r0, r1, e, color='#FFC690'):
    m = bpy.data.materials.new('beam'); m.use_nodes = True; n, l = nt(m); n.clear(); o = n.new('ShaderNodeOutputMaterial'); a = n.new('ShaderNodeAddShader'); t = n.new('ShaderNodeBsdfTransparent'); q = n.new('ShaderNodeEmission'); q.inputs[0].default_value = lin(color); l.new(t.outputs[0], a.inputs[0]); l.new(q.outputs[0], a.inputs[1]); l.new(a.outputs[0], o.inputs[0])
    lw = n.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5; f = n.new('ShaderNodeMath'); f.operation = 'SUBTRACT'; f.inputs[0].default_value = 1; l.new(lw.outputs['Facing'], f.inputs[1]); f2 = n.new('ShaderNodeMath'); f2.operation = 'POWER'; f2.inputs[1].default_value = 2.2; l.new(f.outputs[0], f2.inputs[0])
    uv = n.new('ShaderNodeUVMap'); uv.uv_map = 'uv'; s = n.new('ShaderNodeSeparateXYZ'); l.new(uv.outputs[0], s.inputs[0]); g = n.new('ShaderNodeMath'); g.operation = 'SUBTRACT'; g.inputs[0].default_value = 1; l.new(s.outputs[0], g.inputs[1]); g2 = n.new('ShaderNodeMath'); g2.operation = 'POWER'; g2.inputs[1].default_value = 2.4; l.new(g.outputs[0], g2.inputs[0]); k = n.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; l.new(f2.outputs[0], k.inputs[0]); l.new(g2.outputs[0], k.inputs[1]); k2 = n.new('ShaderNodeMath'); k2.operation = 'MULTIPLY'; k2.inputs[1].default_value = e; l.new(k.outputs[0], k2.inputs[0]); l.new(k2.outputs[0], q.inputs[1])
    M['beam'] = m; b = MB(); mm = Matrix.Translation(p) @ V(d).to_track_quat('Z', 'Y').to_matrix().to_4x4(); sg, nn = 64, 24; rings = [[mm @ V(((r0 + (r1 - r0) * i / nn) * math.cos(k / sg * math.tau), (r0 + (r1 - r0) * i / nn) * math.sin(k / sg * math.tau), L * i / nn)) for k in range(sg)] for i in range(nn + 1)]
    vs = [q for r in rings for q in r]; fs, us = [], []
    for i in range(nn):
        for k in range(sg): k2_ = (k + 1) % sg; fs.append([i * sg + k, i * sg + k2_, (i + 1) * sg + k2_, (i + 1) * sg + k]); us.append([(i / nn, 0), (i / nn, 0), ((i + 1) / nn, 0), ((i + 1) / nn, 0)])
    b.add(vs, fs, 'beam', us); o = b.build('beam', 180, False); o.visible_shadow = False; o.visible_diffuse = False; return o
def land():
    """Banks behind the houses, headlands, far mountains."""
    b = MB()
    def field(x0, x1, y0, y1, h, mat_, nx=60, ny=30): b.loft([[(x, y, h(x, y)) for x in np.linspace(x0, x1, nx)] for y in np.linspace(y0, y1, ny)], mat_, closed=False)
    nz = lambda x, y, s, k=0: noise.fractal(V((x * s, y * s, k)), 1, 2, 5)
    hr = lambda x, y: -2.5 + 11 * ss(11, 40, x - .06 * (y - 30)) * ss(24, 44, y) + 1.2 * nz(x, y, .12) * ss(12, 20, x)
    hl = lambda x, y: -2.5 + 12 * ss(11, 42, -x) * ss(22, 46, y) + 1.2 * nz(x, y, .12, 5) * ss(12, 20, -x)
    field(9, 75, 22, 95, hr, 'grass'); field(-75, -9, 22, 95, hl, 'grass')
    for k in range(190):
        s = R.choice((-1, 1, 1)); x, y = s * R.uniform(15, 50), R.uniform(36, 90); h = float((hr if s > 0 else hl)(x, y))
        if h < .9 or (s > 0 and abs(x - 21) < 4 and 38 < y < 58) or (s < 0 and x > -20 and y < 44): continue
        t = R.uniform(3, 6.5); a = R.uniform(0, 6); b.cyl((x, y, h - .3), (x, y, h + t * .3), .12, 'dark', seg=6)
        for i in range(5): f = i / 5; rr = t * .24 * (1 - f * .82); z = h + t * (.14 + f * .72); b.loft([[(x + q * math.cos(j / 14 * math.tau + a) * (1 + .22 * (j % 2)), y + q * math.sin(j / 14 * math.tau + a) * (1 + .22 * (j % 2)), zz - (.1 * t * .2 if j % 2 else 0)) for j in range(14)] for q, zz in ((rr * .2, z), (rr, z - .04 * t), (rr * .5, z + .11 * t), (.01, z + .27 * t))], 'pine')
    def ridge(y, x0, x1, f, mat_='hill', n=240): xs = np.linspace(x0, x1, n); b.loft([[(x, y - 30, W - 2) for x in xs], [(x, y - 8, W + .55 * (f(x) - W)) for x in xs], [(x, y, f(x)) for x in xs]], mat_, closed=False)
    ridge(150, 14, 190, lambda x: W + 13 * ss(14, 75, x) * (1 + .35 * nz(x, 0, .03, 2)) + .9 * nz(x, 0, .25, 3)); ridge(190, -190, -26, lambda x: W + 15 * ss(26, 95, -x) * (1 + .35 * nz(x, 0, .025, 8)) + .8 * nz(x, 0, .22, 9))
    ridge(420, -420, 420, lambda x: W + 9 + 26 * (.5 + .9 * nz(x, 0, .0085, 4)) * (1 - .75 * ss(150, 0, abs(x + 50))) + 1.6 * nz(x, 0, .06, 4)); ridge(900, -900, 900, lambda x: W + 26 + 92 * max(0, .42 + .9 * nz(x, 0, .0042, 14)) * (1 - .6 * ss(330, 0, abs(x + 120))) + 5 * nz(x, 0, .03, 14))
    for k in range(34): x = R.uniform(30, 120); b.ball((x, 148, W + R.uniform(.5, .45 * 13 * float(ss(14, 75, x)) + .6)), .22, 'bulb', seg=6); x = -R.uniform(40, 130); b.ball((x, 187, W + R.uniform(.5, .4 * 15 * float(ss(26, 95, -x)) + .6)), .26, 'bulb', seg=6)
    b.build('land', 60, False)

# ---------------------------------------------------------------- picture
def haze():
    """Evening air: every material fades to the sky's colour with distance (per sample, so edges stay clean)."""
    g = bpy.data.node_groups.new('air', 'ShaderNodeTree'); g.interface.new_socket('In', in_out='INPUT', socket_type='NodeSocketShader'); g.interface.new_socket('Out', in_out='OUTPUT', socket_type='NodeSocketShader'); n, l = g.nodes, g.links
    def mth(op, a, c=0):
        x = n.new('ShaderNodeMath'); x.operation = op
        for k, q in enumerate((a, c)):
            if isinstance(q, (int, float)): x.inputs[k].default_value = q
            else: l.new(q, x.inputs[k])
        return x.outputs[0]
    i, o, cam, lp, geo, sp = n.new('NodeGroupInput'), n.new('NodeGroupOutput'), n.new('ShaderNodeCameraData'), n.new('ShaderNodeLightPath'), n.new('ShaderNodeNewGeometry'), n.new('ShaderNodeSeparateXYZ'); l.new(geo.outputs['Position'], sp.inputs[0])
    k = mth('SUBTRACT', 1, mth('EXPONENT', mth('DIVIDE', mth('MAXIMUM', mth('SUBTRACT', cam.outputs['View Distance'], 12), 0), -260))); k = mth('MULTIPLY', mth('MULTIPLY', k, .97), mth('MAXIMUM', lp.outputs['Is Camera Ray'], lp.outputs['Is Glossy Ray']))
    far = mth('MAXIMUM', sp.outputs[1], 1); tx = mth('DIVIDE', sp.outputs[0], far); tz = mth('DIVIDE', mth('SUBTRACT', sp.outputs[2], EYE), far); near = mth('EXPONENT', mth('MULTIPLY', mth('POWER', mth('DIVIDE', mth('SUBTRACT', tx, SUN[0]), .2), 2), -1))
    c = n.new('ShaderNodeValToRGB'); e = c.color_ramp.elements; e[0].position, e[0].color = 0, lin('#F2949A'); e[1].position, e[1].color = .5, lin('#9A78BC'); x = e.new(.16); x.color = lin('#DD88AE'); l.new(tz, c.inputs[0]); mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; l.new(mth('MULTIPLY', near, .6), mx.inputs[0]); l.new(c.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = lin('#FFAE88')
    em, ms = n.new('ShaderNodeEmission'), n.new('ShaderNodeMixShader'); l.new(mx.outputs[2], em.inputs[0]); em.inputs[1].default_value = .95; l.new(k, ms.inputs[0]); l.new(i.outputs[0], ms.inputs[1]); l.new(em.outputs[0], ms.inputs[2]); l.new(ms.outputs[0], o.inputs[0])
    for name, m in M.items():
        if name in ('sky', 'beam', 'f'): continue
        mn, ml = nt(m); out = next(q for q in mn if q.type == 'OUTPUT_MATERIAL'); src = out.inputs[0].links[0].from_socket; a = mn.new('ShaderNodeGroup'); a.node_tree = g; ml.new(src, a.inputs[0]); ml.new(a.outputs[0], out.inputs[0])
        if name not in ('room', 'cabin', 'bulb', 'flame', 'beacon', 'navr', 'navg'): m.cycles.emission_sampling = 'NONE'
def grade(path):
    """Glow and colour on the linear render."""
    im = bpy.data.images.load(path); im.alpha_mode = 'CHANNEL_PACKED'; w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)[::-1]; c = a[..., :3].copy()
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); xx /= w; yy /= h
    fxq, fy = np.meshgrid(np.fft.rfftfreq(2 * w), np.fft.fftfreq(2 * h)); ff = fxq ** 2 + fy ** 2; hot = np.minimum(np.maximum(c - 1.15, 0), 60); bloom = np.zeros_like(c); K = sum(wt * np.exp(-2 * (math.pi * s * w) ** 2 * ff) for s, wt in ((.0022, .30), (.008, .22), (.028, .16), (.085, .10)))
    for i in range(3): bloom[..., i] = np.fft.irfft2(np.fft.rfft2(hot[..., i], (2 * h, 2 * w)) * K, (2 * h, 2 * w))[:h, :w]
    c = np.minimum(c, 14) + np.maximum(bloom, 0) * np.array([1.0, .80, .64], np.float32)
    l = (c @ np.array([.2126, .7152, .0722], np.float32))[..., None]; c = np.maximum(l + (c - l) * 1.20, 0)                       # AgX takes colour away, give some back
    c *= np.array([1.02, .985, 1.02], np.float32); r = np.hypot((xx - .5) * .9, yy - .5); c *= (1 - .38 * ss(.38, .80, r))[..., None]; c *= 1 + np.random.default_rng(1).normal(0, .010, (h, w, 1)).astype(np.float32)   # a breath of grain keeps the sky from banding
    o = np.concatenate([c, np.ones((h, w, 1), np.float32)], -1)[::-1]; q = bpy.data.images.new('o', w, h, float_buffer=True); q.colorspace_settings.name = 'Linear Rec.709'; q.pixels.foreach_set(o.astype(np.float32).ravel()); s = bpy.context.scene
    s.render.image_settings.file_format = 'PNG'; s.render.image_settings.color_mode = 'RGB'; t = '/tmp/sandbank-test/harbour.tmp.png'; q.save_render(t, scene=s); im = Image.open(t).convert('RGB')
    out = os.path.join(ROOT, 'assets/worlds/harbour.webp') if FINAL and not os.environ.get('CROP') else '/tmp/sandbank-test/harbour.png'; im.save(out, **({'quality': 90, 'method': 6} if out.endswith('.webp') else {})); print('WROTE', out, im.size, os.path.getsize(out) // 1024, 'kB', flush=True)

def main():
    s = scene(2048, 2048, 80, exposure=float(os.environ.get('EXP', .0))); t0 = time.time(); os.makedirs('/tmp/sandbank-test', exist_ok=True)
    if os.environ.get('PCT'): s.render.resolution_percentage = int(os.environ['PCT'])
    if os.environ.get('CROP'): s.render.use_border = True; s.render.border_min_x, y1, s.render.border_max_x, y0 = map(float, os.environ['CROP'].split(',')); s.render.border_min_y, s.render.border_max_y = 1 - y0, 1 - y1   # x0,y0,x1,y1 from the top left
    if os.environ.get('POST'): return grade(CACHE)
    materials(); camera((0, 0, EYE), (0, 10, EYE), 40, fstop=1.6, focus=10.5).data.shift_y = HOR - .5
    sky('#4A66B0', '#EFA0A4', '#3f4466', .62); sky_plane(); water(); quay(); land(); L = town(); top = lighthouse(); s1 = big_boat(); s2 = small_boat(); lan, lamp = props(s1, s2)
    g = MB()
    for x, y, d, a in ((.335, .155, 56, 1.1), (.372, .172, 66, 1.9), (.455, .052, 75, 1.3), (.285, .262, 62, 1.2), (.83, .245, 60, 2.0), (.875, .27, 70, 1.2)): flying(g, (fx(x, d), d, EYE + (HOR - y) * d / F), 1.5, a + R.uniform(-.2, .2), R.uniform(.5, 1.3))
    g.build('gulls')
    # last sun from behind the houses, lamps with real pools of light
    light('SUN', (-60, 120, 16), (0, 0, 0), 2.1, '#FF8A62', math.radians(5)); light('AREA', (3, -7, 9), (0, 14, 0), 420, '#B9A4FF', 9)
    light('POINT', lamp, energy=540, color='#FFA24A', size=.12); light('POINT', lan, energy=60, color='#FF9A40', size=.05)
    for p in L: light('POINT', p, energy=130, color='#FFA550', size=.12)
    for o in bpy.data.objects:
        if o.type == 'LIGHT': o.visible_camera = o.visible_transmission = False
    beam(top, V((-1, -.42, .035)), 46, .5, 4.6, .55); beam(top, V((1, .42, -.01)), 46, .5, 4.6, .4)
    haze()
    s.cycles.sample_clamp_indirect = 6; s.cycles.max_bounces = 6; s.cycles.adaptive_threshold = .02 if FINAL else .05
    f = s.render.image_settings; f.file_format = 'OPEN_EXR'; f.color_mode = 'RGBA'; f.color_depth = '32'; s.render.filepath = CACHE; print(f'built in {time.time() - t0:.0f}s', flush=True); bpy.ops.render.render(write_still=True); print(f'RENDERED in {time.time() - t0:.0f}s', flush=True); grade(CACHE)
if __name__ == '__main__': main()
