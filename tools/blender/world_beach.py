"""Beach world backdrop: a golden North Sea morning. Writes assets/worlds/beach.webp (2048x2048).
CROP="x0,x1,y0,y1,percent ..." (0..1, from the top left) test-renders details instead."""
from kit import *
import numpy as np
from bpy.types import NodeSocket
from mathutils import Euler
from PIL import ImageFilter
rng = np.random.default_rng(7)
Q = float(os.environ.get('Q', .75 if FINAL else .45))      # mesh density
HOR, EYE, K = .31, 2.2, 35 / 36                         # horizon on screen, eye height, lens / sensor
SUN = Vector((-.80, .06, .42)).normalized()             # direction towards the sun
C = {k: np.array(lin(v)[:3]) for k, v in dict(horizon='#FFC06A', low='#FFDC9E', mid='#A2D6DC', top='#3F97C6').items()}

# ---------------------------------------------------------------- numbers
def sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t
PERM = np.random.default_rng(3).random((256, 256)).astype(np.float32)
def noise(x, y, s=0):
    """Smooth value noise, 0..1."""
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = x - xi, y - yi
    fx, fy = fx ** 3 * (fx * (fx * 6 - 15) + 10), fy ** 3 * (fy * (fy * 6 - 15) + 10)
    g = lambda i, j: PERM[(xi + i + s * 37) & 255, (yi + j + s * 91) & 255]
    return lerp(lerp(g(0, 0), g(1, 0), fx), lerp(g(0, 1), g(1, 1), fx), fy)
def fbm(x, y, o=4, s=0): return sum(noise(x * 2 ** i, y * 2 ** i, s + i) * .5 ** i for i in range(o)) / (2 - .5 ** (o - 1))
def curve(pts, n):
    """Catmull-Rom through the points, evenly spaced."""
    p = np.array(pts, float); p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); t = np.linspace(0, 1, 24)[:, None]; out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]): out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)[:-1])
    q = np.vstack(out + [p[-2:-1]]); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    return np.stack([np.interp(np.linspace(0, l[-1], n), l, q[:, k]) for k in range(q.shape[1])], 1)

# ---------------------------------------------------------------- meshes
def mesh(name, V, F, m, attrs={}, loc=(0, 0, 0), smooth=True, bevel=0):
    V, F = np.asarray(V, np.float32).reshape(-1, 3), np.asarray(F, np.int32); k = F.shape[1]; me = bpy.data.meshes.new(name)
    me.vertices.add(len(V)); me.vertices.foreach_set('co', V.ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, k, dtype=np.int32)); me.update(calc_edges=True); me.validate()
    for a, d in attrs.items():
        d = np.asarray(d, np.float32); v3 = d.ndim == 2; at = me.attributes.new(a, 'FLOAT_VECTOR' if v3 else 'FLOAT', 'POINT'); at.data.foreach_set('vector' if v3 else 'value', d.ravel())
    o = bpy.data.objects.new(name, me); o.location = loc; bpy.context.collection.objects.link(o)
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 3; b.limit_method = 'ANGLE'; b.harden_normals = True
    return put(o, m, smooth)
def gridf(nu, nv, closed=False):
    """Quads for nv rows of nu points."""
    i = np.arange(nu if closed else nu - 1); j = np.arange(nv - 1)[:, None] * nu; n = (i + 1) % nu
    return np.stack([j + i, j + n, j + nu + n, j + nu + i], -1).reshape(-1, 4)
class Bag:
    """Collects pieces into one mesh."""
    def __init__(s): s.V, s.F, s.A, s.n = [], [], [], 0
    def add(s, V, F, v=None):
        V = np.asarray(V).reshape(-1, 3); s.V.append(V); s.F.append(np.asarray(F) + s.n); s.n += len(V); s.A.append(np.broadcast_to(rng.random() if v is None else v, len(V))); return s
    def make(s, name, m, **k): return mesh(name, np.vstack(s.V), np.vstack(s.F), m, {'v': np.concatenate(s.A)}, **k)
def tube(P, r, seg=10, ref=(0, 0, 1)):
    """Sweep a circle (or ellipse, r = n x 2: side, up) along P."""
    P = np.asarray(P, float); n = len(P); r = np.asarray(r, float); r = np.broadcast_to(r[:, None] if r.ndim == 1 else r, (n, 2)); t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9
    s = np.cross(t, np.array(ref, float)); s /= np.linalg.norm(s, axis=1)[:, None] + 1e-9; u = np.cross(s, t); a = np.arange(seg) / seg * math.tau
    return P[:, None] + s[:, None] * (np.cos(a)[None, :, None] * r[:, None, :1]) + u[:, None] * (np.sin(a)[None, :, None] * r[:, None, 1:]), gridf(seg, n, True)
def boxes(name, L, m, bevel=.01, **k):
    """Many boards [(size, centre, euler)] in one mesh; 'g' runs along each board's grain."""
    c = np.array([(x, y, z) for z in (-.5, .5) for y in (-.5, .5) for x in (-.5, .5)]); f = np.array([(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]); V, F, A, G = [], [], [], []
    for i, (s, p, *e) in enumerate(L):
        q = c * np.array(s); o = np.argsort(-np.array(s)); G.append(q[:, o] + rng.random(3) * 40); A.append(np.full(8, rng.random()))
        V.append(q @ np.array(Euler(e[0] if e else (0, 0, 0)).to_matrix()).T + np.array(p)); F.append(f + 8 * i)
    return mesh(name, np.vstack(V), np.vstack(F), m, {'v': np.concatenate(A), 'g': np.vstack(G)}, bevel=bevel, **k)
def beam(a, b, w, h=None):
    """A board from a to b for boxes()."""
    a, b = Vector(a), Vector(b); d = b - a; return ((d.length, w, h or w), (a + b) / 2, d.to_track_quat('X', 'Z').to_euler())
def pillow(size, loc, m, rot=(0, 0, 0), e=.38, n=40):
    u, v = np.meshgrid(np.linspace(-math.pi, math.pi, n + 1)[:-1], np.linspace(-math.pi / 2, math.pi / 2, n // 2)); p = lambda x, k=e: np.sign(x) * np.abs(x) ** k
    o = mesh('pillow', np.stack([p(np.cos(v)) * p(np.cos(u)) * size[0] / 2, p(np.cos(v)) * p(np.sin(u)) * size[1] / 2, p(np.sin(v), .8) * size[2] / 2], -1), gridf(n, n // 2, True), m, loc=loc); o.rotation_euler = rot; return o
def join(obs, name):
    """Bake modifiers and merge into one object, origin at the world origin."""
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); new = []
    for o in obs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world); q = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(q); new.append(q); bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action='DESELECT'); [q.select_set(True) for q in new]; bpy.context.view_layer.objects.active = new[0]; bpy.ops.object.join(); return new[0]
def copy(o, loc, rot=0, s=1, tilt=(0, 0)):
    c = bpy.data.objects.new(o.name, o.data); bpy.context.collection.objects.link(c); c.location = loc; c.rotation_euler = (*tilt, rot); c.scale = (s,) * 3; return c

# ---------------------------------------------------------------- shading
def nd(t, kind, props={}, **inp):
    n = t.nodes.new('ShaderNode' + kind); [setattr(n, k, v) for k, v in props.items()]
    for k, v in inp.items():
        s = n.inputs[int(k[1:])] if k[0] == 'i' and k[1:].isdigit() else n.inputs[k.replace('_', ' ')]
        if isinstance(v, NodeSocket): t.links.new(v, s)
        else: s.default_value = v
    return n.outputs[0]
def mth(t, op, a, b=0., c=0.): return nd(t, 'Math', {'operation': op, 'use_clamp': False}, i0=a, i1=b, i2=c)
def rng_(t, x, a, b, c=0., d=1.): return nd(t, 'MapRange', {'interpolation_type': 'SMOOTHSTEP'}, i0=x, i1=a, i2=b, i3=c, i4=d)
def ramp(t, f, stops):
    o = nd(t, 'ValToRGB', i0=f); e = o.node.color_ramp.elements
    for i, (p, c) in enumerate(stops): x = e[i] if i < 2 else e.new(p); x.position = p; x.color = lin(c)
    return o
def mixc(t, f, a, b, mode='MIX'): n = nd(t, 'Mix', {'data_type': 'RGBA', 'blend_type': mode}, i0=f, i6=a, i7=b).node; return n.outputs[2]
def att(t, name, out=2): return nd(t, 'Attribute', {'attribute_name': name}).node.outputs[out]
def obj(t): return nd(t, 'TexCoord').node.outputs['Object']
def tex(t, v, scale, detail=4, rough=.55, dist=0): return nd(t, 'TexNoise', Vector=v, Scale=scale, Detail=detail, Roughness=rough, Distortion=dist)
def stretch(t, v, s): return nd(t, 'Mapping', Vector=v, Scale=s)
def bump(t, h, strength, dist, n=None): return nd(t, 'Bump', Height=h, Strength=strength, Distance=dist, **({'Normal': n} if n else {}))
def new(name, **k): m = mat(name, **k); return m, m.node_tree, m.node_tree.nodes['Principled BSDF'].inputs
def link(t, a, b): t.links.new(a, b)

def timber(name, dark, light, grey='#B9AFA2', silver=.3, sandy=0, rough=.7):
    """Weathered board: grain along 'g', knots, every board its own tone, sand in the gaps of the grain."""
    m, t, i = new(name, rough=rough); g, v = att(t, 'g', 1), att(t, 'v')
    a = tex(t, stretch(t, g, (1.6, 60, 60)), 1, 6, .68, .5); b = tex(t, stretch(t, g, (.7, 9, 9)), 1, 4, .55, 1.6)
    k = nd(t, 'TexVoronoi', Vector=stretch(t, g, (1.1, 8, 8)), Scale=1.); knot = rng_(t, k, .05, .2, 1, 0)
    c = mixc(t, rng_(t, b, .32, .62), lin(dark), lin(light)); c = mixc(t, .55, c, lin(light)); c = mixc(t, mth(t, 'MULTIPLY', rng_(t, tex(t, stretch(t, g, (1.1, 5, 5)), 1, 3), .4, .7), silver), c, lin(grey))
    c = mixc(t, mth(t, 'MULTIPLY', rng_(t, a, .54, .36), .8), c, lin(dark)); c = mixc(t, mth(t, 'MULTIPLY', knot, .7), c, lin(dark))      # fine dark grain, knots
    c = nd(t, 'HueSaturation', Hue=mth(t, 'ADD', .497, mth(t, 'MULTIPLY', v, .012)), Saturation=mth(t, 'ADD', .8, mth(t, 'MULTIPLY', v, .35)), Value=mth(t, 'ADD', .74, mth(t, 'MULTIPLY', mth(t, 'FRACT', mth(t, 'MULTIPLY', v, 7.3)), .5)), Color=c)
    h = mth(t, 'SUBTRACT', a, mth(t, 'MULTIPLY', knot, .2)); n = bump(t, h, .8, .012)
    if sandy:
        o = obj(t); d = mth(t, 'ADD', mth(t, 'MULTIPLY', tex(t, o, 1.3, 2), .6), mth(t, 'ADD', mth(t, 'MULTIPLY', tex(t, o, 38, 5, .8), .4), mth(t, 'MULTIPLY', mth(t, 'SUBTRACT', .5, a), .8))); up = nd(t, 'SeparateXYZ', i0=nd(t, 'NewGeometry').node.outputs['True Normal']).node.outputs[2]
        d = mth(t, 'MULTIPLY', mth(t, 'MULTIPLY', rng_(t, d, .53, .62), rng_(t, up, .5, .9)), mth(t, 'MULTIPLY', sandy, rng_(t, mth(t, 'ABSOLUTE', nd(t, 'SeparateXYZ', i0=o).node.outputs[0]), .5, 1.9, .3, 1))); c = mixc(t, d, c, lin('#F3DDB4'))
        n = bump(t, mth(t, 'MULTIPLY', tex(t, o, 420, 2), d), .5, .004, n)
    link(t, c, i['Base Color']); link(t, n, i['Normal']); link(t, mth(t, 'ADD', rough - .15, mth(t, 'MULTIPLY', a, .3)), i['Roughness']); return m
def striped(name, c, width=.085, cream='#FFF1D6', axis=0):
    """Canvas with woven stripes along object space."""
    m, t, i = new(name, rough=.85, sheen=.35); o = obj(t); x = nd(t, 'SeparateXYZ', i0=o).node.outputs[axis]
    w = mth(t, 'PINGPONG', mth(t, 'ADD', x, width * .5), width); f = rng_(t, w, width * .47, width * .53); thin = mth(t, 'MULTIPLY', rng_(t, w, width * .1, width * .14), rng_(t, w, width * .22, width * .18, 0, 1))
    k = mixc(t, f, lin(cream), lin(c)); k = mixc(t, mth(t, 'MULTIPLY', thin, .75), k, lin(c)); n = tex(t, o, 9, 4); k = mixc(t, .5, k, ramp(t, n, [(.3, '#C9B8A8'), (.65, '#FFFFFF')]), 'MULTIPLY')
    link(t, k, i['Base Color']); link(t, bump(t, tex(t, o, 300, 2), .35, .003, bump(t, tex(t, o, 7, 3), .5, .03)), i['Normal']); return m
def wicker(name, a='#8F5F34', b='#E0B57A'):
    m, t, i = new(name, rough=.42); v, o = att(t, 'v'), obj(t); f = mth(t, 'ADD', mth(t, 'MULTIPLY', v, .55), mth(t, 'MULTIPLY', tex(t, o, 5, 5, .7), .5))
    link(t, ramp(t, f, [(.18, a), (.5, '#BD8A52'), (.85, b)]), i['Base Color']); link(t, bump(t, tex(t, o, 160, 3), .3, .003), i['Normal']); i['Specular IOR Level'].default_value = .4; return m
def grassy(name, root, tip, straw):
    m, t, i = new(name, rough=.45); v, h = att(t, 'v'), att(t, 'h'); c = ramp(t, h, [(0, straw), (.22, root), (.75, tip), (1, straw)])
    c = mixc(t, rng_(t, v, .55, 1), c, lin(straw)); c = nd(t, 'HueSaturation', Value=mth(t, 'ADD', .7, mth(t, 'MULTIPLY', v, .6)), Color=c); link(t, c, i['Base Color'])
    tr = nd(t, 'BsdfTranslucent', Color=nd(t, 'HueSaturation', Saturation=1.15, Value=1.5, Color=c)); out = t.nodes['Material Output']; link(t, nd(t, 'MixShader', i0=.45, i1=t.nodes['Principled BSDF'].outputs[0], i2=tr), out.inputs[0]); return m
def haze(col='#FFC88A', start=10, k=175, top=.80, strength=.95):
    """Sea air: every surface melts into the horizon colour with distance."""
    for m in bpy.data.materials:
        t = m.node_tree
        if m.name.startswith('sky') or not t or not t.nodes.get('Material Output'): continue
        o = t.nodes['Material Output'].inputs[0]; s = o.links[0].from_socket; d = nd(t, 'CameraData').node.outputs[2]
        f = mth(t, 'SUBTRACT', 1, mth(t, 'EXPONENT', mth(t, 'DIVIDE', mth(t, 'MAXIMUM', mth(t, 'SUBTRACT', d, start), 0), -k)))
        f = mth(t, 'MULTIPLY', mth(t, 'MULTIPLY', f, top), nd(t, 'LightPath').node.outputs[0]); link(t, nd(t, 'MixShader', i0=f, i1=s, i2=nd(t, 'Emission', Color=lin(col), Strength=strength)), o)

# ---------------------------------------------------------------- sky
def clouds(W=1600, H=480, D=150):
    """Cumulus grown from spheres on spheres, lit through a voxel grid. Returns (sunlight, alpha), rows from the bottom; x -.6...6, z 0...36 in tangents."""
    px = W / 1.2; d = np.zeros((W, H, D), np.float32); r = np.random.default_rng(int(os.environ.get('SEED', 5)))
    def ball(x, y, z, R, k=1., floor=-99):
        a, b = [int(max(0, q - R)) for q in (x, z, y)], [int(min(n, q + R + 2)) for q, n in ((x, W), (z, H), (y, D))]
        if any(p >= q for p, q in zip(a, b)): return
        g = np.ogrid[a[0]:b[0], a[1]:b[1], a[2]:b[2]]; s = d[a[0]:b[0], a[1]:b[1], a[2]:b[2]]
        np.maximum(s, k * np.clip(1.9 * (1 - np.sqrt((g[0] - x) ** 2 + (g[1] - z) ** 2 + (g[2] - y) ** 2) / R), 0, 1) * np.clip((g[1] - floor) / 7, 0, 1), out=s)
    def cumulus(cx, base, w, h, n, k=1.):
        for _ in range(n):
            t = np.clip(r.normal(0, .42), -1, 1); hh = h * (1 - abs(t) ** 1.6) * r.uniform(.45, 1); R = max(.018, hh * .42) * r.uniform(.8, 1.15); x, z = cx + t * w / 2, base + max(hh - R, R * .35); y = D / 2 + r.normal(0, D * .11)
            X, Z, RR, f = (x + .6) * px, z * px, R * px, (base + r.normal(0, .0015)) * px; ball(X, y, Z, RR, k, f)
            for _ in range(16):
                v = r.normal(size=3); v[2] = abs(v[2]) * .9 - .15; v /= np.linalg.norm(v); q = RR * r.uniform(.3, .55); c = np.array([X, y, Z]) + v * RR * .86
                if c[2] - q < base * px - RR * .1: continue
                ball(*c, q, k, f)
                for _ in range(9): e = r.normal(size=3); e /= np.linalg.norm(e); ball(*(c + e * q * .85), q * r.uniform(.28, .5), k, f)
    cumulus(-.37, .050, .36, .19, 15); cumulus(-.20, .046, .20, .085, 8); cumulus(.40, .058, .30, .15, 12); cumulus(.24, .052, .16, .06, 6); cumulus(-.06, .165, .11, .022, 5, .62); cumulus(.245, .20, .12, .026, 5, .62); cumulus(.50, .262, .2, .04, 6, .7)
    for x in np.arange(-.58, .6, .07): cumulus(x + r.uniform(-.02, .02), .012, .1, r.uniform(.018, .034), 4, .8)
    lat = r.random((64, 64, 64)).astype(np.float32); lat = np.pad(lat, ((0, 1),) * 3, mode='wrap')
    def n3(x, z, y, s):
        x, z, y = x / s % 64, z / s % 64, y / s % 64; X, Z, Y = int(x), z.astype(int), y.astype(int); fx = x - X; fx = fx * fx * (3 - 2 * fx); fz, fy = (z - Z)[:, None], (y - Y)[None]; fz, fy = fz * fz * (3 - 2 * fz), fy * fy * (3 - 2 * fy)
        p = lat[X] * (1 - fx) + lat[X + 1] * fx; return (p[Z][:, Y] * (1 - fy) + p[Z][:, Y + 1] * fy) * (1 - fz) + (p[Z + 1][:, Y] * (1 - fy) + p[Z + 1][:, Y + 1] * fy) * fz
    z, y = np.arange(H, dtype=np.float32), np.arange(D, dtype=np.float32); tau = np.zeros((H, D), np.float32); L = np.zeros_like(d); q = px / 1333; dz, dy = SUN.z / -SUN.x, SUN.y / -SUN.x
    def shift(a, s, ax): b = np.roll(a, -1, ax); (b[-1:] if ax == 0 else b[:, -1:])[...] = 0; return a * (1 - s) + b * s
    for x in range(W):                                     # sweep away from the sun, carrying the shadow along
        e = sum(n3(x, z + 9 * i, y + 5 * i, s * q) * a for i, (s, a) in enumerate([(34, .42), (15, .28), (7, .18), (3.4, .12)]))
        s = np.clip(d[x] * 1.7 - e * 1.02, 0, 1) * np.clip(d[x] * 6, 0, 1); d[x] = s * .34 / q; tau = shift(shift(tau, dz, 0), dy, 1) + d[x]; L[x] = tau
    lit, T = np.zeros((W, H), np.float32), np.ones((W, H), np.float32)
    for k in range(D): a, l = 1 - np.exp(-d[:, :, k]), L[:, :, k]; lit += T * a * (.50 * np.exp(-l * .24) + .32 * np.exp(-l * .05) + .18 * np.exp(-l * .010)); T *= 1 - a    # front to back
    return lit.T, 1 - T.T
def backdrop():
    cache = '/tmp/sandbank-test/beach_clouds.npz'; os.makedirs(os.path.dirname(cache), exist_ok=True)
    if os.path.exists(cache) and not FINAL: z = np.load(cache); c, a = z['c'], z['a']
    else: t = time.time(); c, a = clouds(); np.savez(cache, c=c, a=a); print(f'clouds {time.time() - t:.0f}s')
    H, W = a.shape; z, x = np.meshgrid(np.linspace(0, .36, H), np.linspace(-.6, .6, W), indexing='ij'); t = z[..., None]
    s = lerp(C['horizon'], C['low'], sstep(0, .05, t)); s = lerp(s, C['mid'], sstep(.03, .17, t)); s = lerp(s, C['top'], sstep(.14, .36, t))
    s = s * (1.1 + .55 * np.exp(-t / .09)); s = s + np.array([3.4, 2.0, .60]) * (np.exp(-((x + .72) / .42) ** 2 - ((z - .10) / .2) ** 2))[..., None]     # glow of the sun just outside the frame
    w = fbm(x * 5 + z * 9, z * 34 - x * 5, 5, 11); w = sstep(.5, .85, w) * sstep(.10, .24, z) * .38; s = lerp(s, np.array([1.25, 1.08, .93]), w[..., None])
    far = (1 - np.exp(-np.maximum(z, 0) / .032))[..., None]; c = (c / np.maximum(a, 1e-3))[..., None] * np.array([3.3, 2.0, .80]) + np.array([.48, .62, .86]) * (.50 + 1.5 * t) + np.array([.11, .078, .042]); c = lerp(C['low'] * 1.6, c, .25 + .75 * far); s = lerp(s, c, (a * (.55 + .45 * far[..., 0]))[..., None])
    im = bpy.data.images.new('sky', W, H, float_buffer=True); im.colorspace_settings.name = 'Linear Rec.709'; im.pixels.foreach_set(np.dstack([s, np.ones_like(a)]).astype(np.float32).ravel()); im.update()
    m, t, i = new('sky'); tx = nd(t, 'TexImage', {'image': im, 'extension': 'EXTEND', 'interpolation': 'Cubic'}, Vector=nd(t, 'TexCoord').node.outputs['UV']); link(t, nd(t, 'Emission', Color=tx, Strength=1), t.nodes['Material Output'].inputs[0])
    Y = 1400; o = mesh('sky', [(-.6 * Y, Y, -8), (.6 * Y, Y, -8), (.6 * Y, Y, .36 * Y), (-.6 * Y, Y, .36 * Y)], [(0, 1, 2, 3)], m); o.data.uv_layers.new().data.foreach_set('uv', [0, 0, 1, 0, 1, 1, 0, 1]); o.visible_diffuse = o.visible_shadow = False

# ---------------------------------------------------------------- land and sea
SEA = -1.62
TUFTS = ((-2.45, 4.75, .80), (-2.62, 5.15, .95), (-2.95, 5.5, 1.05), (-2.38, 4.35, .55), (2.5, 4.9, .85), (2.72, 5.3, 1.0), (3.0, 5.65, 1.05), (2.42, 4.5, .55), (-3.35, 5.9, 1.0), (3.45, 6.1, 1.0))      # the big ones framing the deck
def shore(x): return 22 + .115 * np.maximum(x - 3, 0) ** 2 + .25 * np.sin(x * .5) + .9 * np.sin(x * .17 + 1)
def ground(x, y, fine=True):
    z = lerp(-.11, -1.18, sstep(5.3, 14.5, y)) + np.where(y > 14.5, (SEA + 1.18) * (y - 14.5) / (shore(x) - 14.5), 0); z = np.maximum(z, -4)
    hill = lambda cx, cy, sx, sy, h: h * np.exp(-((x - cx) / sx) ** 2 - ((y - cy) / sy) ** 2)
    z = z + hill(-4.3, 6.6, 1.9, 3, .55) + hill(4.6, 7.4, 2., 3.2, .62) + hill(-8.6, 13.5, 2.6, 4, 1.3) + hill(9.6, 15, 3, 5, 1.5)
    i = shore(x) - y; z = z + 4.4 * sstep(4, 20, i) * sstep(13, 22, x) * (.55 + .6 * fbm(x * .12, y * .12, 3, 5))
    z = z + np.maximum(2.2274 - z, 0) * np.exp(-np.minimum(((x - 30.5) / 7.5) ** 6 + ((y - 72) / 5.) ** 6, 50))      # level ground for the house
    dry = sstep(1, 6, i) * sstep(4.9, 6.5, y); z = z + dry * ((fbm(x * .55, y * .55, 4, 2) - .5) * .34)
    side = sstep(1.35, 2.5, np.abs(x + .12 * np.sin(y * 3))) * sstep(6.4, 4.6, y); z = z + side * (.06 + .24 * fbm(x * 1.5, y * 1.5, 3, 8))
    for a, b, h in TUFTS: z = z + .10 * h * np.exp(-((x - a) ** 2 + (y - b) ** 2) / .07)
    if fine:                                               # wind ripples, and sand blown over the deck
        p = sstep(.42, .6, fbm(x * .35, y * .35, 3, 14)) * dry; w = x * 5.2 + y * 6.4 + 5 * fbm(x * .8, y * .8, 3, 9); z = z + np.maximum((.25 + .75 * p) * dry, side * .7) * .016 * (1 - np.abs(np.sin(w * 1.15))) * sstep(26, 12, y)
        z = z + .012 * (fbm(x * 11, y * 11, 4, 4) - .5) * 2 * np.maximum(dry, side * .6)
    return z
def prints():
    """Two walks across the sand."""
    for pts in ([(-1.9, 6.4), (-2.6, 9), (-2.0, 12), (-3.3, 15.5), (-3.0, 19.5)], [(2.9, 20), (2.4, 15), (3.3, 11.5), (2.0, 8.6), (1.9, 6.3)], [(-7, 18.5), (-4.5, 17.4), (-1.5, 18.2), (2, 17.6), (6, 19)]):
        P = curve(pts, 400); L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum(); n = int(L / .62); P = curve(pts, n); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
        for k in range(n): yield P[k] + np.array([-T[k, 1], T[k, 0]]) * (.11 if k % 2 else -.11) + rng.normal(0, .02, 2), T[k]
def land():
    n, k = int(1500 * Q), int(1300 * Q); u = np.linspace(1 / 2.6, 1 / 130, n); Y = 1 / u[:, None] * np.ones((1, k)); r = np.linspace(-.66, .66, k); X = Y * r; Z = ground(X, Y)
    for p, t in prints():
        a, b = np.searchsorted(-u, [-1 / (p[1] - .4), -1 / (p[1] + .4)]); c, d = np.searchsorted(r, [(p[0] - .4) / p[1], (p[0] + .4) / p[1]])
        x, y = X[a:b, c:d] - p[0], Y[a:b, c:d] - p[1]; f = (x * t[0] + y * t[1]) / .165; s = (x * -t[1] + y * t[0]) / (.066 * (1 + .25 * f)); q = np.sqrt(np.minimum(f * f + s * s, 9)); Z[a:b, c:d] += -.045 * sstep(1.1, .55, q) + .016 * np.exp(-((q - 1.35) / .3) ** 2)
    d = Y - shore(X) + .9 * (fbm(X * .35, Y * .2, 3, 6) - .5); wet = sstep(-6.5, -1.0, d + 1.6 * (fbm(X * .5, Y * .9, 3, 16) - .5)) * sstep(SEA + .85, SEA + .45, Z)
    m, t, i = new('sand', rough=.95); o, w = obj(t), att(t, 'v'); a = tex(t, o, .9, 6, .6); b = tex(t, o, 55, 3, .7); g = tex(t, o, 260, 2, .6)
    c = ramp(t, mth(t, 'ADD', mth(t, 'MULTIPLY', a, .6), mth(t, 'ADD', mth(t, 'MULTIPLY', b, .25), mth(t, 'MULTIPLY', g, .2))), [(.38, '#C6A078'), (.50, '#E5C9A0'), (.62, '#FAEACB')])
    c = mixc(t, w, c, mixc(t, 1, c, lin('#8F7C68'), 'MULTIPLY')); link(t, c, i['Base Color']); link(t, rng_(t, w, .25, .95, .95, .09), i['Roughness']); link(t, mth(t, 'MULTIPLY', w, .6), i['Coat Weight']); i['Coat Roughness'].default_value = .04
    link(t, bump(t, mth(t, 'ADD', mth(t, 'MULTIPLY', b, .6), mth(t, 'MULTIPLY', g, .5)), rng_(t, w, .1, .9, 1., .05), .022), i['Normal']); mesh('land', np.dstack([X, Y, Z]), gridf(k, n), m, {'v': wet.ravel()})
def sea():
    N, M = int(900 * Q), int(1500 * Q); u = np.linspace(1 / 17, 1 / 1390, N); Y = 1 / u[:, None] * np.ones((1, M)); X = Y * np.linspace(-.62, .62, M); dY = Y * Y * (u[0] - u[1]); d = Y - shore(X); far = sstep(-1, 9, d); Z = np.zeros_like(X)
    for j in range(26):
        L = .5 * 1.17 ** j; a = -math.pi / 2 + rng.normal(0, .5); ph = (X * math.cos(a) + Y * math.sin(a)) * math.tau / L + rng.random() * 9 + 1.5 * noise(X / L / 3, Y / L / 3, j); Z += .011 * L ** .72 * ((1 - np.abs(np.sin(ph / 2))) * 2 - .8) * np.clip(L / dY / 3 - .6, 0, 1)
    Z *= .12 + .88 * far; foam = np.zeros_like(X); lift = np.zeros_like(X)
    for D0, h, s, cut in ((3.4, .22, 1, .30), (7.6, .42, 2, .36), (13.5, .52, 3, .42), (22, .5, 4, .47), (34, .5, 5, .5)):
        c = D0 + 2.6 * (fbm(X * .09, X * 0 + s * 7, 3, s) - .5) * 2; e = sstep(cut, cut + .2, fbm(X * .11 + 5 * s, X * 0 + s, 3, s + 20)); q = np.clip(d - c, -50, 50); prof = np.where(q < 0, np.exp(-(q / .42) ** 2), np.exp(-(q / 1.5) ** 2)); lift += h * (.35 + .65 * e) * prof
        foam = np.maximum(foam, e * np.where(q < 0, np.exp(-((q + .12) / (.5 + .3 * s / 3)) ** 2), np.exp(-q / .38)) * 1.1); foam = np.maximum(foam, .56 * e * np.where(q > 0, np.exp(-(q / 2.6) ** 2), np.exp(-(q / .9) ** 2)))
    edge = d + .55 + 1.5 * (fbm(X * .42, X * 0 + 3, 3, 31) - .5) * 2                # lobes of the last wave running up the sand
    foam = np.maximum(foam, .98 * np.exp(-((edge - .16) / .17) ** 2)); foam = np.maximum(foam, .58 * sstep(0, .3, edge) * sstep(4.0, .3, edge))
    Z = Z * sstep(0, 3, edge) + lift + .05 * np.clip(foam, 0, 1) * (1 + 2.2 * (fbm(X * 5, Y * 3, 3, 40) - .5)) * sstep(60, 20, Y); G = ground(X, Y, False); Z = np.where(d < 2.5, np.maximum(SEA + Z, G + .012 + .03 * sstep(0, .25, edge)), SEA + Z); Z = np.where((edge < 0) | (G > SEA + .45), np.minimum(G - .08, SEA + .45), Z)
    m, t, i = new('sea', rough=.07); o, f, cr = obj(t), att(t, 'v'), att(t, 'h'); i['IOR'].default_value = 1.33
    lace = nd(t, 'TexVoronoi', {'feature': 'DISTANCE_TO_EDGE'}, Vector=nd(t, 'VectorMath', {'operation': 'ADD'}, i0=stretch(t, o, (1, .7, 1)), i1=nd(t, 'TexNoise', Vector=o, Scale=2.2, Detail=5.).node.outputs[1]), Scale=3.4); n = tex(t, o, 3.2, 6, .65)
    cov = mth(t, 'ADD', f, mth(t, 'SUBTRACT', mth(t, 'MULTIPLY', n, .5), mth(t, 'ADD', .25, mth(t, 'MULTIPLY', rng_(t, lace, 0, .32), .62)))); cov = rng_(t, cov, .26, .50)
    water = mixc(t, rng_(t, cr, -.1, .5), lin('#0E6E7C'), lin('#5CBFAE')); deep = rng_(t, nd(t, 'SeparateXYZ', i0=o).node.outputs[1], 22, 90); water = mixc(t, deep, water, lin('#1C7E96')); water = mixc(t, att(t, 's'), water, lin('#9C8A6C'))
    link(t, mixc(t, cov, water, lin('#FFF6E8')), i['Base Color']); link(t, mth(t, 'ADD', .07, mth(t, 'MULTIPLY', cov, .7)), i['Roughness']); i['Subsurface Radius'].default_value = (.5, .6, .6); i['Subsurface Scale'].default_value = .2; link(t, mth(t, 'MULTIPLY', cov, .3), i['Subsurface Weight'])
    rip = tex(t, stretch(t, o, (.55, 1.1, 1)), 2.6, 5, .6, .4); link(t, bump(t, mth(t, 'MULTIPLY', n, cov), .5, .1, bump(t, rip, .45, .09)), i['Normal'])
    mesh('sea', np.dstack([X, Y, Z]), gridf(M, N), m, {'v': np.clip(foam, 0, 1.2).ravel(), 'h': (lift + .5 * (Z - SEA) * far).ravel(), 's': sstep(2.8, 0, d).ravel()})

# ---------------------------------------------------------------- wood
def deck():
    w = timber('deckwood', '#5E3D22', '#D2A974', '#CFC8B6', .65, .8); L, S = [], Bag(); y, p = 2.55, .158
    while y < 5.25:
        x0, x1 = -2.22 + rng.normal(0, .03), 2.22 + rng.normal(0, .03); z = -.022 + rng.normal(0, .0025); L.append(((x1 - x0, p - .013, .045), ((x0 + x1) / 2, y, z), (rng.normal(0, .009), rng.normal(0, .0008), rng.normal(0, .0016))))
        for x in (-1.95, -.66, .66, 1.95):
            for dy in (-.04, .04): a = np.arange(10) / 10 * math.tau; c = np.array([x + rng.normal(0, .006), y + dy, z + .0235]); S.add(np.vstack([c + np.stack([np.cos(a), np.sin(a), a * 0], 1) * .0068 + (0, 0, -.003), c + np.stack([np.cos(a), np.sin(a), a * 0], 1) * .005, c + np.zeros((10, 3))]), gridf(10, 3, True))
        y += p
    boxes('deck', L, w, .008); S.make('screws', mat('screw', '#8C7A66', .45, 1))
    P = curve([(0, 5.3), (.25, 8), (-.1, 12), (.5, 16), (1.6, 20.5)], 400); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; L = []                # path down to the water
    for s in np.arange(.06, l[-1], .185):
        x, y = np.interp(s, l, P[:, 0]), np.interp(s, l, P[:, 1]); q = np.interp(s + .1, l, P[:, 0]) - x; e = .05; z = float(ground(np.array(x), np.array(y), False)); z = max(z, -.055 if y < 5.9 else -9) + .05
        L.append(((1.95 + rng.normal(0, .03), .168, .045), (x + rng.normal(0, .015), y, z), (math.atan2(float(ground(np.array(x), np.array(y + .3), False)) + .05 - z, .3) + rng.normal(0, .015), rng.normal(0, .01), -math.atan2(q, .1) + rng.normal(0, .012))))
    boxes('path', L, w, .01); post = timber('postwood', '#6B4A30', '#C29A6C', '#CFC6B8', .6); L, R = Bag(), Bag(); tops = {-1: [], 1: []}
    for s in np.arange(.25, l[-1], 2.15):
        x, y = np.interp(s, l, P[:, 0]), np.interp(s, l, P[:, 1])
        for k in (-1, 1): px = x + k * 1.22; g = float(ground(np.array(px), np.array(y), False)); a, b = rng.normal(0, .03, 2); V, F = tube([(px, y, g - .4), (px + a * .3, y, g + .3), (px + a, y + b, g + .80), (px + a, y + b, g + .835), (px + a, y + b, g + .84)], np.array([.052, .051, .049, .042, 0]), 18, (0, 1, 0)); L.add(V, F); tops[k].append(np.array([px + a * .9, y + b, g + .68]))
    o = L.make('posts', post); g = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', g); o.data.attributes.new('g', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', g.reshape(-1, 3)[:, [2, 0, 1]].ravel())
    for T in tops.values():
        for a, b in zip(T, T[1:]): rope(R, a, b, .17)
        for c in T: coil(R, c, .056)
    R.make('rope', mat('rope', '#D9B98A', .9, vary=.15, bump=.4, bump_scale=120, sheen=.3)); return tops
def rope(B, a, b, sag, r=.017):
    n = max(12, int(np.linalg.norm(b - a) / .018)); t = np.linspace(0, 1, n)[:, None]; P = lerp(a, b, t) - np.array([0, 0, 1]) * sag * 4 * t * (1 - t); ang = np.linspace(0, np.linalg.norm(b - a) / .085 * math.tau, n)
    for k in range(3): q = ang + k * math.tau / 3; B.add(*tube(P + np.stack([np.cos(q), q * 0, np.sin(q)], 1) * r * .55, np.full(n, r * .62), 6, (1, 0, .2)))
def coil(B, c, r, turns=2.5):
    a = np.linspace(0, turns * math.tau, 60); B.add(*tube(np.stack([c[0] + np.cos(a) * r, c[1] + np.sin(a) * r, c[2] - .03 + a / turns / math.tau * .06], 1), np.full(60, .014), 6))

def stilts(cx=2.75, cy=33.5, top=6.1):
    """The landmark: a little bank on stilts, high above the tide."""
    dark = timber('pile', '#4A3526', '#9A7550', '#B5A48F', .4); wall = timber('siding', '#9C6B42', '#E0B07A', '#D8C6AC', .35); roof = timber('shingle', '#7E3B2B', '#CE6A4C', '#C89A80', .25); white = enamel('#FFF6E4'); L = []; X, Y = 3.3, 2.5; W, D, H = 2.55, 1.75, 2.15
    B = Bag()
    for x in np.linspace(-X + .35, X - .35, 4):
        for y in (-Y + .3, 0, Y - .3): f = 1.1; B.add(*tube([(cx + x * f, cy + y * f, -4), (cx + x * (1 + .1 * .4), cy + y * 1.04, 2), (cx + x, cy + y, top + .05)], np.array([.20, .18, .155]), 12, (0, 1, 0)))
    o = B.make('piles', dark); g = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', g); o.data.attributes.new('g', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', g.reshape(-1, 3)[:, [2, 0, 1]].ravel())
    xs = np.linspace(-X + .35, X - .35, 4)
    for y in (-Y + .2, Y - .2):
        for a, b in zip(xs, xs[1:]): L += [beam((cx + a * 1.03, cy + y * 1.05, 1.9), (cx + b, cy + y, top - .3), .07, .17), beam((cx + b * 1.03, cy + y * 1.07, 1.9), (cx + a, cy + y * 1.02, top - .3), .07, .17)]
        L += [beam((cx - X, cy + y * 1.05, 1.75), (cx + X, cy + y * 1.05, 1.75), .09, .2)]
    L += [beam((cx - X - .1, cy + y, top - .12), (cx + X + .1, cy + y, top - .12), .14, .24) for y in (-Y + .1, 0, Y - .1)]; boxes('brace', L, dark, .015)
    L = [((.19, 2 * Y + .3, .07), (cx + x, cy, top + .03)) for x in np.arange(-X - .2, X + .25, .205)]; boxes('platform', L, wall, .01)
    L = []; zc = top + .06                                 # cabin
    for s in (-1, 1): L += [((.155, .05, H), (cx + x, cy + s * D, zc + H / 2)) for x in np.arange(-W + .08, W, .165)] + [((.05, .155, H + .95 * (1 - abs(y) / D) + .1), (cx + s * W, cy + y, zc + (H + .95 * (1 - abs(y) / D)) / 2)) for y in np.arange(-D + .08, D, .165)]
    boxes('siding', L, wall, .012); L = []; rise, run = 1.5, D + .5; a = math.atan2(rise, run); sl = math.hypot(rise, run)
    for s in (-1, 1):
        for r in range(11):
            q = (r + .5) / 11; x = -W - .45 + (r % 2) * .1
            while x < W + .42: w = rng.uniform(.17, .28); L.append(((w - .012, sl / 11 * 1.45, .045), (cx + x + w / 2, cy + s * run * (1 - q), zc + H - .36 + rise * q + .07 + rng.normal(0, .006)), (-s * (a - .10), 0, rng.normal(0, .015)))); x += w
    boxes('shingles', L, roof, .008); L = [((2 * W + 1, .3, .07), (cx, cy + .1 * s, zc + H + rise - .24), (-s * a, 0, 0)) for s in (-1, 1)]; boxes('ridge', L, roof, .012); L = []
    for s in (-1, 1): L += [beam((cx - W - .48, cy + s * run, zc + H - .36), (cx - W - .48, cy, zc + H + rise - .30), .06, .22), beam((cx + W + .48, cy + s * run, zc + H - .36), (cx + W + .48, cy, zc + H + rise - .30), .06, .22), ((2 * W + 1, .06, .16), (cx, cy + s * run, zc + H - .40))]
    yf = cy - D - .04; warm = mat('glow', '#FFB55A', .2, emit=2.6)
    for x, w, z, h in ((-1.55, .95, 1.25, 1.0), (1.55, .95, 1.25, 1.0), (0, .86, .98, 1.86)):      # two windows and the door
        box((w, .05, h), (cx + x, yf + .03, zc + z), .01, warm if x else mat('door', '#1E7F8C', .4, coat=.6)); L += [((w + .22, .09, .11), (cx + x, yf - .02, zc + z + s * (h / 2 + .05))) for s in (-1, 1)] + [((.11, .09, h), (cx + x + s * (w / 2 + .05), yf - .02, zc + z)) for s in (-1, 1)]
        if x: L += [((.05, .06, h), (cx + x, yf - .01, zc + z)), ((w, .06, .05), (cx + x, yf - .01, zc + z + .1))] + [((.30, .04, h + .1), (cx + x + s * (w / 2 + .28), yf, zc + z)) for s in (-1, 1)]
        else: box((.5, .06, .5), (cx, yf - .0, zc + 1.45), .01, warm)
    for x in np.arange(-X - .15, X + .2, .55): L += [((.06, .06, .92), (cx + x, cy - Y - .05, zc + .46))]
    for y in np.arange(-Y, Y + .1, .62): L += [((.06, .06, .92), (cx + s * (X + .2), cy + y, zc + .46)) for s in (-1, 1)]
    for z in (.32, .62, .93): L += [((2 * X + .5, .05, .07), (cx, cy - Y - .05, zc + z))] + [((.05, 2 * Y, .07), (cx + s * (X + .2), cy, zc + z)) for s in (-1, 1)]
    boxes('trim', L, white, .012); c = lathe([(0, 0), (.30, 0), (.36, .02), (.38, .05), (.36, .08), (.30, .07), (.28, .05), (0, .07)], (cx, yf - .02, zc + H + .42), brass(), 48); c.rotation_euler = (math.pi / 2, 0, 0); L = []
    box((.9, .5, .9), (cx, yf + .22, zc + H + .40), .02, white); boxes('dormer', [((.85, 1.1, .05), (cx + s * .30, yf + .36, zc + H + .98), (0, s * .72, 0)) for s in (-1, 1)], roof, .01)       # dormer with the brass seal
    st, n = [], 26; x0, x1, zb = cx - X - .2, cx - X - 5.6, SEA - .6; yy = cy - Y + .5
    for k in range(n): q = (k + .5) / n; st.append(((.30, 1.0, .05), (lerp(x0, x1, q), yy, lerp(top, zb, q))))
    st += [beam((x0, yy + s * .5, top - .05), (x1, yy + s * .5, zb - .05), .07, .24) for s in (-1, 1)] + [beam((x0, yy + s * .5, top + .9), (x1, yy + s * .5, zb + .9), .05, .07) for s in (-1, 1)] + [((.06, .06, 1), (lerp(x0, x1, q), yy + s * .5, lerp(top, zb, q) + .45)) for q in np.linspace(.02, .98, 9) for s in (-1, 1)]; boxes('stairs', st, wall, .01)
    fx, fz = cx + W + .1, zc + H + rise - .2; p, f = tube([(fx, cy, fz - .5), (fx, cy, fz + 1.75)], np.array([.035, .025]), 10, (0, 1, 0)); mesh('pole', p, f, white); u, v = np.meshgrid(np.linspace(0, 1, 40), np.linspace(0, 1, 16))
    mesh('flag', np.stack([fx + .03 + u * 1.25, cy + .16 * u * np.sin(u * 8 + v), fz + 1.0 + v * .68 * (1 - .15 * u) - .16 * u ** 2 + .04 * np.sin(u * 7)], -1), gridf(40, 16), mat('flag', '#F2644B', .7, sheen=.3))
    light('POINT', (cx, cy - D - 1, zc + 1.6), energy=60, color='#FFB060', size=.3)

def frisian(cx=30.5, cy=72):
    """Thatched house on the headland."""
    g = float(ground(np.array(cx), np.array(float(cy)))) - .2; W, D, H = 5.6, 2.9, 2.3; brick = mat('brick', '#C98B6B', .9, vary=.15); th = mat('thatch', '#A98B62', .95, vary=.2, bump=.8, bump_scale=6); white = mat('whitewash', '#FFF4E2', .8); obs = [box((2 * W, 2 * D, H), (cx, cy, g + H / 2), .05, white), box((2 * W + .1, 2 * D + .1, 1.7), (cx, cy, g - .35), .03, brick)]
    def gable(w, d, h, rise, loc, rot=0):
        t = np.linspace(-1, 1, 15); prof = np.stack([t * (d + .55), h - .35 + (rise + .35) * (1 - np.abs(t) ** 1.25)], 1); k = np.array([-1, -.97, .97, 1]); V = [[(q * (w + .25) * (1 if 0 < j < 3 else .985), y, z + (0 if 0 < j < 3 else -.12)) for y, z in prof] for j, q in enumerate(k)]; o = mesh('thatch', V, gridf(15, 4), th, loc=loc); o.rotation_euler[2] = rot; s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = .42; s.offset = 1; b = o.modifiers.new('b', 'BEVEL'); b.width = .14; b.segments = 3
        mesh('gable', [(q * w * .97, y, z) for q in (-1, 1) for y, z in ((-d, h - .1), (d, h - .1), (0, h + rise * .96), (0, h + rise * .96))], [(0, 1, 2, 3), (4, 6, 5, 7)], white, loc=loc).rotation_euler[2] = rot
    gable(W, D, H, 3.0, (cx, cy, g)); gable(1.7, 1.5, H + .5, 1.7, (cx - .4, cy - D + .6, g), math.pi / 2); box((3.0, 1.2, H + .5), (cx - .4, cy - D + .3, g + H / 2 + .25), .05, white); blue = mat('shutter', '#2F7F95', .6); pane = mat('pane', '#3A4650', .15, emit=0)
    for x in (-4.3, -2.9, 2.2, 3.5, 4.7): box((.7, .1, 1.0), (cx + x, cy - D - .03, g + 1.35), .02, pane); [box((.24, .12, 1.05), (cx + x + s * .5, cy - D - .05, g + 1.35), .02, blue) for s in (-1, 1)]
    box((.95, .1, 1.9), (cx - .4, cy - D - .32, g + .95), .03, blue); box((.7, .1, .8), (cx - .4, cy - D - .32, g + 3.1), .02, pane); [box((.7, .7, 1.3), (cx + x, cy, g + H + 3.35), .05, brick) for x in (-3.6, 3.4)]
def groyne():
    """Old timber breakwater running out through the surf."""
    B = Bag()
    for k in range(130): t = k / 129; x, y = lerp(-6.6, -31, t) + rng.normal(0, .05), lerp(24, 80, t); h = SEA + lerp(.45, .95, t) * (.15 + .85 * sstep(1.02, .72, t)) + rng.normal(0, .09); a, b = rng.normal(0, .05, 2); r = rng.uniform(.10, .15); B.add(*tube([(x, y, -4), (x + a, y + b, h - .05), (x + a, y + b, h), (x + a, y + b, h + .01)], np.array([r, r * .97, r * .8, 0]), 12, (0, 1, 0)))
    o = B.make('groyne', timber('groynewood', '#3B2C22', '#8A6B4E', '#A39A88', .5)); g = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', g); o.data.attributes.new('g', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', g.reshape(-1, 3)[:, [2, 0, 1]].ravel())

# ---------------------------------------------------------------- beach chairs
def weave(B, S, rows, stakes, amp=.0065, h=None, th=.0035, seg=6):
    """Real basketwork over a surface S(u, v) -> xyz: flat canes going over and under the stakes."""
    n = stakes * 5 + 1; u, v = np.meshgrid(np.linspace(0, 1, n), (np.arange(rows) + .5) / rows); e = 1e-3; P = S(u, v); U, T = S(u + e, v) - S(u - e, v), S(u, v + e) - S(u, v - e); N = np.cross(U, T); N /= np.linalg.norm(N, axis=-1)[..., None] + 1e-12; l = np.linalg.norm(T, axis=-1)[..., None] / (2 * e); T = T / (l * 2 * e + 1e-12)
    P = P + N * (amp * np.sin(np.pi * (u * stakes + np.arange(rows)[:, None])))[..., None]; a = np.arange(seg) / seg * math.tau; hh = l / rows * .5
    V = P[:, :, None] + T[:, :, None] * hh[:, :, None] * np.cos(a)[None, None, :, None] + N[:, :, None] * th * np.sin(a)[None, None, :, None]; f = gridf(seg, n, True)
    F = (f[None] + (np.arange(rows) * n * seg)[:, None, None]).reshape(-1, 4); tone = rng.random(rows); B.add(V, F, np.repeat(tone, n * seg))
def chair(c, number, flap=True):
    """Wicker beach chair (Strandkorb), front towards -y."""
    fz = [.42, .70, .76, .80, .86, 1.0, 1.15, 1.30, 1.45, 1.54, 1.60, 1.645]; fy = [-.42, -.43, -.40, -.27, -.17, -.13, -.15, -.22, -.32, -.38, -.30, -.08]; bz = [.42, .9, 1.2, 1.40, 1.55, 1.62, 1.65]; by = [.40, .45, .42, .34, .20, .06, -.06]
    front, back = lambda z: np.interp(z, fz, fy), lambda z: np.interp(z, bz, by); roof = curve([(-.38, 1.54), (-.30, 1.60), (-.10, 1.645), (.06, 1.62), (.20, 1.55), (.34, 1.40), (.42, 1.2), (.45, .9), (.40, .42)], 160); ts = np.linspace(0, 1, 160); W = .60; B = Bag(); obs = []; q = .7 if Q < 1 else 1
    side = lambda s, w=W: lambda u, v: np.stack([np.full_like(u, s * w), lerp(front(.42 + v * 1.215), back(.42 + v * 1.215), u if s < 0 else 1 - u), .42 + v * 1.215], -1)
    hood = lambda w, k=0: lambda u, v: np.stack([(u - .5) * 2 * w, np.interp(v, ts, roof[:, 0]) * (1 - k), np.interp(v, ts, roof[:, 1]) - k * .5], -1)
    for s in (-1, 1): weave(B, side(s), int(66 * q), 13); weave(B, (lambda s: lambda u, v: np.stack([np.full_like(u, s * W), lerp(-.42, .40, u if s < 0 else 1 - u), .07 + v * .35], -1))(s), int(19 * q), 13)
    weave(B, lambda u, v: hood(W)(1 - u, v), int(92 * q), 20); weave(B, lambda u, v: np.stack([(u - .5) * 2 * W, u * 0 - .43, .07 + v * .35], -1), int(19 * q), 20); wk = wicker('wicker'); obs.append(B.make('weave', wk))
    R = Bag(); out = curve([(-.42, .42), (-.435, .70), (-.40, .775), (-.27, .81), (-.17, .87), (-.13, 1.0), (-.15, 1.15), (-.22, 1.30), (-.32, 1.45)] + [tuple(x) for x in roof[::20]] + [(.40, .42)], 260)
    def braid(P, r=.017):
        n = len(P); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))] / .055 * math.tau
        for k in range(3): a = l + k * math.tau / 3; R.add(*tube(P + np.stack([np.sin(a), np.cos(a) * .7, np.cos(a) * .7], 1) * r * .5, np.full(n, r * .7), 7, (1, .1, .1)))
    for s in (-1, 1): braid(np.stack([np.full(260, s * W), out[:, 0], out[:, 1]], 1)); braid(np.stack([np.full(60, s * W), np.linspace(-.43, .40, 60), np.full(60, .42)], 1)); braid(np.stack([np.full(40, s * W), np.full(40, -.43), np.linspace(.06, .42, 40)], 1), .015)
    x = np.linspace(-W, W, 90); [braid(np.stack([x, np.full(90, y), np.full(90, z)], 1)) for y, z in ((-.38, 1.54), (-.43, .42), (-.43, .07), (.40, .42))]; obs.append(R.make('braid', wicker('braid', '#A87440', '#EAC48C')))
    cream, canvas = mat('lining', '#F3DFBD', .9, vary=.08, sheen=.3), striped('canvas' + c, c); u, v = np.meshgrid(np.linspace(0, 1, 30), np.linspace(0, 1, 60)); dark = mat('caneback', '#5A3A22', .9)
    for s in (-1, 1): obs += [mesh('lin', side(s, W - .018)(u, v), gridf(30, 60), cream), mesh('lin', side(s, W - .012)(u, v), gridf(30, 60), dark)]
    obs += [mesh('lin', hood(W - .01, .035)(u, v), gridf(30, 60), canvas), mesh('lin', hood(W - .01, .012)(u, v), gridf(30, 60), dark), box((2 * W - .03, .78, .33), (0, 0, .245), .01, dark)]
    for s in (-1, 1): obs += [pillow((.55, .55, .15), (s * .278, -.16, .50), canvas), pillow((.55, .15, .62), (s * .278, .24, .83), canvas, (-.20, 0, 0)), pillow((.50, .14, .22), (s * .278, .28, 1.21), canvas, (-.2, 0, 0)), pillow((.12, .50, .12), (s * .535, -.15, .74), cream)]
    wd = wood('#F4E6CC'); obs += [box((.06, .9, .07), (s * .5, -.02, .035), .015, wd) for s in (-1, 1)]
    for s in (-1, 1): obs += [box((.50, .34, .20), (s * .27, -.66 - (.06 if s > 0 else 0), .17), .02, wd), pillow((.50, .36, .10), (s * .27, -.66 - (.06 if s > 0 else 0), .305), canvas)]
    if flap:                                               # scalloped valance with the chair's number
        n, h = 97, 9; u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, h)); drop = .10 + .045 * np.abs(np.sin(u * math.pi * 3.5)); obs.append(mesh('flap', np.stack([u * (W - .01), -.395 - .022 * np.sin(v * 2.5) - .006 * np.sin(u * 22) * v, 1.535 - v * drop], -1), gridf(n, h), canvas))
        o = lathe([(0, .012), (.055, .012), (.06, .006), (.06, 0)], (0, -.43, 1.47), enamel(), 40); o.rotation_euler[0] = math.pi / 2; obs.append(o); f = bpy.data.curves.new('no', 'FONT'); f.body = str(number); f.size = .085; f.align_x = f.align_y = 'CENTER'; f.extrude = .002; o = bpy.data.objects.new('no', f); bpy.context.collection.objects.link(o); o.location = (0, -.445, 1.47); o.rotation_euler[0] = math.pi / 2; f.materials.append(mat('ink', '#2B2138', .5)); obs.append(o)
    o = join(obs, 'chair'); o.location = (0, -60, 0); return o

# ---------------------------------------------------------------- grass, birds, toys
def tuft(n, hmin, hmax, spread, m, ears=0, seg=9):
    t = np.linspace(0, 1, seg)[None, :]; a = rng.random(n) * math.tau; r = np.sqrt(rng.random(n)) * spread; h = rng.uniform(hmin, hmax, n)[:, None]; b = np.stack([np.cos(a) * r, np.sin(a) * r], 1); out = rng.uniform(.10, .62, n)[:, None] * h; bend = rng.uniform(1.6, 2.6, n)[:, None]; dx, dy = np.cos(a + rng.normal(0, .5, n))[:, None] * out + .22 * h, np.sin(a + rng.normal(0, .5, n))[:, None] * out
    x, y = b[:, :1] + dx * t ** bend, b[:, 1:] + dy * t ** bend; z = h * (t - .30 * t ** 3 * rng.uniform(.2, 1.3, n)[:, None]) - .05; w = (rng.uniform(.0035, .0065, n)[:, None] * (1 - t ** 2.2) + .0004); f = rng.random(n)[:, None] * math.pi; P = np.stack([x, y, z], -1); s = np.stack([np.cos(f) * w, np.sin(f) * w, w * 0], -1); V = np.stack([P - s, P + s], 2).reshape(-1, 3); q = gridf(2, seg); F = (q[None] + (np.arange(n) * seg * 2)[:, None, None]).reshape(-1, 4); v = np.repeat(rng.random(n), seg * 2); hh = np.broadcast_to(np.repeat(t, 2, 1), (n, seg * 2)).ravel()
    for _ in range(ears):
        k = rng.integers(n); hk = hmax * rng.uniform(1.0, 1.25); p = curve([(b[k, 0], b[k, 1], 0), (b[k, 0] + .06 * hk, b[k, 1], hk * .55), (b[k, 0] + .24 * hk, b[k, 1] + .02, hk)], 16); rr = np.r_[np.full(11, .0025), .006, .009, .009, .006, .0]; e, g = tube(p, rr, 6, (0, 1, 0)); F = np.vstack([F, g + len(V)]); V = np.vstack([V, e.reshape(-1, 3)]); v = np.r_[v, np.full(96, .95)]; hh = np.r_[hh, np.full(96, 1.)]
    return mesh('tuft', V, F, m, {'v': v, 'h': hh}, loc=(0, -70, 0))
def plants(keep):
    m = grassy('marram', '#5F8240', '#A8B65C', '#D9C48A'); big = [tuft(230, .40, 1.0, .14, m, 3) for _ in range(5)]; small = [tuft(100, .3, .75, .13, m, 1) for _ in range(4)]; far = [tuft(60, .4, .9, .3, m, 0, 5) for _ in range(3)]; n = 0
    for x, y, s in TUFTS: copy(big[n % 5], (x, y, float(ground(np.array(x), np.array(y)))), rng.normal(0, .5), s, (0, .05)); n += 1; [copy(small[rng.integers(4)], (x + a, y + b, float(ground(np.array(x + a), np.array(y + b)))), rng.random() * 6, rng.uniform(.3, .62)) for a, b in rng.normal(0, .2, (6, 2)) if abs(x + a) > 2.28]
    for _ in range(9000):
        y = 1 / rng.uniform(1 / 30, 1 / 5.4); x = rng.uniform(-.68, .68) * y; i = shore(x) - y
        if abs(x) < 2.5 or i < 6: continue
        d = math.exp(-((x + 4.6) / 1.7) ** 2 - ((y - 7.6) / 3.4) ** 2) + math.exp(-((x - 5.0) / 1.8) ** 2 - ((y - 8.6) / 3.6) ** 2) + 1.2 * math.exp(-((x + 8.8) / 2.5) ** 2 - ((y - 13.5) / 3.6) ** 2) + 1.2 * math.exp(-((x - 9.8) / 2.9) ** 2 - ((y - 15) / 4.6) ** 2)
        if rng.random() > d * sstep(.40, .62, float(fbm(np.array(x * .8), np.array(y * .8), 3, 50))) * .8 or any(math.hypot(x - a, (y - b) * .7) < r for a, b, r in keep): continue
        copy((big if y < 11 else small)[rng.integers(4)], (x, y, float(ground(np.array(x), np.array(y)))), rng.normal(0, .6), rng.uniform(.6, 1.05), (0, .06)); n += 1
    for _ in range(5000):                                  # headland
        y = rng.uniform(45, 120); x = rng.uniform(.30, .60) * y; i = shore(x) - y
        if i < 9 or rng.random() > sstep(.38, .6, float(fbm(np.array(x * .25), np.array(y * .25), 3, 60))) or (abs(x - 30.5) < 6.6 and abs(y - 70) < 5): continue
        copy(far[rng.integers(3)], (x, y, float(ground(np.array(x), np.array(y)))), rng.normal(0, .6), rng.uniform(1.2, 2.2)); n += 1
    print('tufts', n)
def gull(loc, rot, s=1):
    """Herring gull, side on, looking along +x."""
    white, grey, black, beak, leg = mat('gullwhite', '#FFF9EF', .75, sheen=.3, bump=.15, bump_scale=60), mat('gullgrey', '#9FB0BE', .7, sheen=.3, bump=.25, bump_scale=45), mat('gullblack', '#2B2A33', .6), mat('beak', '#F4B22E', .35), mat('leg', '#E9A08E', .5); obs = []
    def part(pts, r, m, off=(0, 0, 0), seg=28, flat=None): P = curve([(x, y, z) for x, y, z in pts], 40); R = np.interp(np.linspace(0, 1, 40), np.linspace(0, 1, len(r)), r); R = np.convolve(np.pad(R, 2, mode='edge'), [.1, .2, .4, .2, .1], 'valid'); R[0] = R[-1] = 0; R = R if flat is None else np.stack([R * flat, R], 1); V, F = tube(P, R, seg, (0, .02, 1)); obs.append(mesh('gull', V + np.array(off), F, m))
    part([(-.27, 0, .20), (-.15, 0, .225), (0, 0, .235), (.10, 0, .262), (.145, 0, .32), (.155, 0, .375), (.175, 0, .415), (.215, 0, .42)], [0, .05, .088, .093, .082, .058, .047, .050, .052, .03, 0], white, flat=.88)
    for k in (-1, 1): part([(.10, k * .066, .285), (0, k * .083, .262), (-.13, k * .062, .235), (-.27, k * .03, .205)], [0, .045, .062, .055, .032, 0], grey, flat=.42); part([(-.17, k * .045, .228), (-.27, k * .026, .208), (-.37, k * .012, .195)], [0, .024, .020, .0], black, flat=.5); obs.append(mesh('gull', *tube([(-.0 + k * .012, k * .03, .17), (.005 + k * .012, k * .03, .08), (-.005 + k * .012, k * .03, 0)], np.array([.011, .007, .007]), 10, (0, 1, 0)), leg)); obs.append(box((.055, .04, .008), (.018 + k * .012, k * .03, .003), .003, leg))
    part([(.20, 0, .415), (.245, 0, .410), (.272, 0, .392)], [0, .018, .015, .012, .009, .004], beak, flat=.7)
    for k in (-1, 1): bpy.ops.mesh.primitive_uv_sphere_add(radius=.0085, location=(.187, k * .0405, .428)); obs.append(put(bpy.context.object, mat('eye', '#1A1216', .05, coat=1)))
    o = join(obs, 'gull'); o.location = loc; o.rotation_euler[2] = rot; o.scale = (s,) * 3; return o
def flying(loc, rot, s, bank=.15, flap=.35):
    B, T = Bag(), Bag(); P = curve([(-.26, 0, 0), (-.1, 0, .01), (.08, 0, .01), (.2, 0, .03), (.27, 0, .02)], 20); B.add(*tube(P, np.interp(np.linspace(0, 1, 20), [0, .25, .55, .8, .9, 1], [.01, .05, .065, .04, .035, 0]), 14))
    for k in (-1, 1):
        u, v = np.meshgrid(np.linspace(0, 1, 30), np.linspace(-1, 1, 7)); c = .11 * (1 - u ** 3) * (1 - .25 * u) + .004; V = np.stack([v * c + .05 + .10 * np.sin(u * 3) - .26 * u ** 2, k * (u * .72 + .02), .03 + flap * (np.sin(u * 2.3) * .55 - .25 * u ** 2) - .018 * v ** 2], -1); F = gridf(30, 7); tip = (np.arange(len(F)) % 29) > 23; B.add(V, F[~tip]); T.add(V, F[tip])
    o = join([B.make('bird', bpy.data.materials['gullwhite']), T.make('bird', bpy.data.materials['gullblack'])], 'bird'); o.location = loc; o.rotation_euler = (bank, -.08, rot); o.scale = (s,) * 3
def toys():
    coral, teal, gold = mat('coral', '#F2644B', .35, coat=.5), mat('teal', '#1E8C98', .35, coat=.5), mat('gold', '#F2B33D', .4, coat=.4); x, y = 1.72, 4.72; z = float(ground(np.array(x), np.array(y))) ; z = max(z, 0) - .01
    lathe([(0, .004), (.072, .004), (.078, .012), (.104, .19), (.112, .195), (.112, .212), (.100, .212), (.095, .19), (.073, .03), (0, .03)], (x, y, z), coral, 64); lathe([(0, .15), (.05, .172), (.093, .165)], (x, y, z), bpy.data.materials['sand'], 40); a = np.linspace(-.15, math.pi * .62, 40); mesh('handle', *tube(np.stack([x + np.cos(a * 1.4 - .1) * .115, y - .10 * np.sin(a * 1.6), z + .2 - .09 * np.sin(a * 1.6)], 1), np.full(40, .005), 8), mat('creamplastic', '#FFF3DC', .4))
    hs = [mesh('sp', *tube([(0, 0, .05), (0, 0, .30)], np.array([.011, .011]), 12, (0, 1, 0)), gold), box((.10, .018, .13), (0, 0, 0), .008, gold), box((.085, .02, .02), (0, 0, .31), .009, gold)]; o = join(hs, 'spade'); o.location = (x - .22, y + .02, z + .035); o.rotation_euler = (1.50, .1, .9)
    wet = mat('castle', '#CFA36C', .95, bump=.9, bump_scale=70, vary=.12); cx, cy = 2.25, 8.35; g = float(ground(np.array(cx), np.array(cy))) - .03; C = []           # sandcastle
    def tower(px, py, r, h): C.append(lathe([(r * 1.12, -.05), (r * 1.04, 0), (r * .86, h), (r * .95, h + .01), (r * .95, h + .05), (r * .7, h + .05), (r * .68, h + .02), (0, h + .02)], (cx + px, cy + py, g), wet, 40)); [C.append(box((r * .34, r * .26, .05), (cx + px + math.cos(k) * r * .82, cy + py + math.sin(k) * r * .82, g + h + .07), .012, wet, (0, 0, k + math.pi / 2))) for k in np.arange(0, 6.2, math.tau / 7)]
    for px, py in ((-.34, -.22), (.34, -.22), (-.34, .28), (.34, .28)): tower(px, py, .12, .27)
    tower(0, .05, .17, .50); [C.append(box(s, (cx + a, cy + b, g + .08), .025, wet)) for s, a, b in (((.68, .1, .22), 0, -.22), ((.68, .1, .22), 0, .28), ((.1, .5, .22), -.34, 0), ((.1, .5, .22), .34, 0))]; lathe([(.72, -.06), (.60, .025), (.5, .04), (0, .05)], (cx, cy, g), wet, 48)
    mesh('stick', *tube([(cx, cy + .05, g + .5), (cx, cy + .05, g + .86)], np.array([.006, .005]), 8, (0, 1, 0)), mat('stick', '#C9A878')); mesh('pennant', [(cx, cy + .05, g + .85), (cx + .2, cy + .03, g + .78), (cx + .2, cy + .03, g + .78), (cx, cy + .05, g + .71)], [(0, 1, 2, 3)], teal)
    star = mat('star', '#EE8457', .8, sss=.15, bump=.7, bump_scale=130, vary=.12)
    for px, py, s, r in ((-.70, 3.60, .078, .4), (2.05, 4.35, .06, 1.1)):
        a = np.linspace(0, math.tau, 81)[:-1]; rr = .42 + .58 * (np.abs(np.cos(a * 2.5)) ** 2.2); rings = np.linspace(1, 0, 9); R = rings[:, None] * rr; h = .24 * np.sqrt(np.clip(1 - rings[:, None] ** 2, 0, 1)) * (.55 + .45 * rr); o = mesh('star', np.stack([R * np.cos(a), R * np.sin(a), h], -1), gridf(80, 9, True), star, loc=(px, py, max(.002, float(ground(np.array(px), np.array(py))))), ); o.scale = (s,) * 3; o.rotation_euler[2] = r
    shell = mat('shell', '#FBE6CF', .35, coat=.3, vary=.12)
    for px, py, s, r in ((-.50, 3.50, .034, 2.2), (.70, 3.46, .03, .6), (.79, 3.57, .022, 2.9), (-1.75, 4.2, .034, 1.0), (1.4, 4.1, .03, 4.0), (-1.55, 4.95, .03, 5.), (1.95, 4.2, .035, .3)):
        u, v = np.meshgrid(np.linspace(-1.25, 1.25, 61), np.linspace(0, 1, 14)); q = v * (1 + .045 * np.cos(u * 30)); o = mesh('shell', np.stack([q * np.sin(u), q * np.cos(u) * .92, .42 * np.sin(np.clip(v, 0, 1) * math.pi * .92) * np.cos(u * .9) + .05 * v * np.cos(u * 30) * .7], -1), gridf(61, 14), shell, loc=(px, py, .004 + max(0, float(ground(np.array(px), np.array(py)))))); o.scale = (s,) * 3; o.rotation_euler[2] = r; o.modifiers.new('s', 'SOLIDIFY').thickness = .05
def sails():
    w, h = mat('sail', '#FFF5E3', .8), mat('hull', '#7A3E2C', .5); red = mat('redsail', '#D9573F', .8)
    for x, y, s, m in ((-66, 210, 1, red), (-45, 330, 1.15, w), (52, 420, 1.2, w)):
        u, v = np.meshgrid(np.linspace(0, 1, 8), np.linspace(0, 1, 12)); o = mesh('sail', np.stack([-.2 - u * 3.6 * (1 - v) ** .9, .5 * np.sin(u * 3) * (1 - v), 1.1 + v * 8.2], -1), gridf(8, 12), m, loc=(x, y, SEA)); p = mesh('jib', np.stack([.2 + u * 2.7 * (1 - v), .4 * np.sin(u * 3) * (1 - v), 1.1 + v * 6.6], -1), gridf(8, 12), w, loc=(x, y, SEA)); b = lathe([(0, -.3), (.5, -.2), (.9, .5), (.95, .8), (0, .75)], (x - .4, y, SEA), h, 32); b.scale = (4.0, 1, 1); o.scale = p.scale = (s,) * 3
def kite(loc, hand, s=1.0):
    a, b = mat('kiteA', '#F2644B', .7), mat('kiteB', '#FFE9C4', .7); x, y, z = loc; p = [(0, 0, .75), (.52, 0, .2), (0, -.08, .12), (-.52, 0, .2), (0, 0, -.75)]; o = [mesh('kite', [p[i] for i in f], [range(len(f))], m) for f, m in (((0, 1, 2), a), ((0, 2, 3), b), ((2, 1, 4), b), ((3, 2, 4), a))]; t = curve([(0, 0, -.75), (-.25, 0, -1.3), (.08, 0, -1.8), (-.3, 0, -2.4), (-.1, 0, -2.9)], 60); o.append(mesh('tail', *tube(t, np.full(60, .012), 6), b))
    for k in (12, 24, 36, 48, 58): c = t[k]; o += [mesh('bow', [c, c + (d * .17, 0, .09), c + (d * .17, 0, -.07)], [(0, 1, 2)], a if k % 24 else b, smooth=False) for d in (-1, 1)]
    o = join(o, 'kite'); o.location = loc; o.rotation_euler = (0, .45, .2); o.scale = (s,) * 3; q = np.linspace(0, 1, 60)[:, None]; L = lerp(np.array(loc), np.array(hand), q); L[:, 2] -= 1.1 * np.sin(q[:, 0] * math.pi); mesh('line', *tube(L, np.full(60, .004), 5), b)

# ---------------------------------------------------------------- picture
def grade(path):
    """Soft lens bloom and a little warmth in the corners."""
    im = Image.open(path).convert('RGB'); a = np.asarray(im, np.float32) / 255; w, h = im.size; from_ = lambda x: Image.fromarray((np.clip(x, 0, 1) * 255).astype(np.uint8)); l = a @ np.array([.3, .59, .11], np.float32); hi = a * sstep(.68, 1., l)[..., None]; g = np.zeros_like(a)
    for r, k in ((w / 200, .10), (w / 60, .10), (w / 18, .12)): g += np.asarray(from_(hi).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255 * k
    a = 1 - (1 - a) * (1 - g); m = a @ np.array([.3, .59, .11], np.float32); a = np.clip(m[..., None] + (a - m[..., None]) * 1.14, 0, 1); a = lerp(a, a * a * (3 - 2 * a), .28); y, x = np.mgrid[-1:1:h * 1j, -1:1:w * 1j]; v = 1 - .2 * sstep(.95, 1.5, np.hypot(x, y)); a = a * lerp(np.array([.88, .85, .84]), 1, sstep(.8, 1, v)[..., None]); return from_(a)

def crops(s):
    if FINAL or not os.environ.get('CROP'): return 0
    r = s.render; r.use_border = r.use_crop_to_border = True; 
    for n, q in enumerate(os.environ['CROP'].split()):
        a, b, c, d, *e = map(float, q.split(',')); r.resolution_percentage = int(e[0]) if e else 75; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = a, b, 1 - d, 1 - c; p = render(f'assets/worlds/beach-{n}.webp'); grade(p).save(p)
    return 1

def bands(s, n=8, pad=24):
    """Full render in strips that are kept in /tmp, so an interrupted run carries on where it stopped."""
    r = s.render; N = r.resolution_x; h = N // n; out = Image.new('RGB', (N, N)); d = '/tmp/sandbank-test/beach-bands'; os.makedirs(d, exist_ok=True); r.use_border = r.use_crop_to_border = True
    for k in range(n):
        a, b, f = max(0, k * h - pad), min(N, (k + 1) * h + pad), f'{d}/{k}.png'
        if not os.path.exists(f): t = time.time(); r.border_min_y, r.border_max_y = 1 - (b - .25) / N, min(1, 1 - (a - .25) / N); r.filepath = f'{d}/new.png'; bpy.ops.render.render(write_still=True); os.replace(r.filepath, f); print(f'band {k} {time.time() - t:.0f}s', flush=True)
        out.paste(Image.open(f).convert('RGB').crop((0, k * h - a, N, (k + 1) * h - a)), (0, k * h))
    p = f'{d}/whole.png'; out.save(p); [os.remove(f'{d}/{k}.png') for k in range(n)]; return p

def main():
    s = scene(2048, 2048, samples=int(os.environ.get('SAMPLES', 64))); s.cycles.adaptive_threshold = .03; cam = camera((0, 0, EYE), (0, 10, EYE), 35, fstop=3.0, focus=5.2); cam.data.shift_y = HOR - .5; cam.data.dof.aperture_blades = 0
    sky('#4F9FDC', '#FFDDB4', '#C79A68', .85); light('SUN', SUN * 50, energy=5.2, color='#FFC98E', size=.012); backdrop(); land(); sea(); tops = deck(); stilts(); frisian(); groyne()
    A, B, D = chair('#E4553C', 7), chair('#1E7F8C', 12), chair('#E0A030', 3); keep = []
    for o, x, y, r, t in ((A, -2.75, 7.0, .42, .03), (B, 3.15, 7.9, -.50, -.03), (D, -4.9, 11.6, .5, .02), (B, -3.5, 14.2, .25, -.02), (A, 5.1, 12.2, -.35, .02), (D, 4.3, 15.5, -.2, 0), (A, -6.6, 16.8, .6, 0), (B, 7.6, 17.2, -.6, 0)):
        copy(o, (x, y, float(ground(np.array(x), np.array(y), False)) - .05), r, 1, (0, t)); keep.append((x, y - .5, 1.0))
    for o in (A, B, D): bpy.data.objects.remove(o)
    plants(keep + [(2.25, 8.35, .9)]); t = tops[-1][0]; gull((t[0] - .01, t[1], t[2] + .155), .35, 1.0); flying((-2.3, 14, 4.9), .5, 1.0); flying((6.3, 19, 5.3), 2.6, 1.1, -.2, .2); flying((-2.0, 24, 6.6), .7, 1.0, .3, .45); toys(); sails(); kite((-7.3, 22, 5.9), (-5.9, 17, -.6), 1.15); haze()
    if not crops(s): p = bands(s) if FINAL else render('assets/worlds/beach.webp'); grade(p).save(os.path.join(ROOT, 'assets/worlds/beach.webp') if FINAL else p, **({'quality': 88, 'method': 6} if FINAL else {}))
if __name__ == '__main__':
    main()
