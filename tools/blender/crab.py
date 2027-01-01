"""Pinch, the crab who runs the bank. Everything about him is built here from numpy shapes: no model files.
  tools/blender/run.sh tools/blender/crab.py look [anim t] [w=420]   one test picture -> /tmp/sandbank-test/
  tools/blender/run.sh tools/blender/crab.py strip anim [n]          contact strip of an animation (small)
  FINAL=1 tools/blender/run.sh tools/blender/crab.py idle|cheer|worry|pinch|wave|big|claw   finished art -> assets/crab/
Space: x right, y away from the viewer, z up, ledge at z = 0. Everything about a pose lives in REST / the anim functions."""
import json
import numpy as np
from kit import *
from mathutils import Matrix, Quaternion, Euler
from mathutils.bvhtree import BVHTree

W, H, VIEW = 360, 320, 4.55          # sprite frame in px, and how many units wide it is
OUT = 'assets/crab/'
TMP = os.environ.get('CRABTMP', '/tmp/sandbank-crab')
CORAL, DEEP, ROSE, CREAM, TIP = '#FA5638', '#CE3122', '#FF6F5E', '#FFE2BC', '#FFD9B0'

# ------------------------------------------------------------------ maths
def col(h): return np.array(lin(h)[:3])
def sstep(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t
def mixc(a, b, t): return a + (b - a) * np.asarray(t)[..., None]
def M(loc=(0, 0, 0), rot=(0, 0, 0), sc=(1, 1, 1)):
    return Matrix.LocRotScale(Vector(loc), Euler(rot), Vector(sc))

def noise3(p, scale, seed=0):
    """Cheap smooth value noise, 0..1, for colours on vertices."""
    p = p * scale + 100; i = np.floor(p).astype(int); f = p - i; f = f * f * (3 - 2 * f); out = 0
    for c in range(8):
        o = np.array([c & 1, c >> 1 & 1, c >> 2 & 1]); q = i + o
        h = np.sin(q[:, 0] * 127.1 + q[:, 1] * 311.7 + q[:, 2] * 74.7 + seed * 13.7) * 43758.5453
        out = out + (h - np.floor(h)) * np.prod(np.where(o, f, 1 - f), 1)
    return out

# ------------------------------------------------------------------ meshes
def mesh(name, v, faces, color=None, m=None):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(v, float).tolist(), [], [tuple(int(i) for i in f) for f in faces])
    a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    if color is not None: paint(me, color)
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    if m: o.data.materials.append(m)
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); return o

def paint(me, c):
    c = np.asarray(c, 'f'); n = len(me.vertices)
    if c.ndim == 1: c = np.tile(c, (n, 1))
    if c.shape[1] == 3: c = np.hstack([c, np.ones((n, 1), 'f')])      # alpha = how freckled
    me.color_attributes['Col'].data.foreach_set('color', c.ravel())

def move(o, v): o.data.vertices.foreach_set('co', np.asarray(v, 'f').ravel()); o.data.update()

def nets(f, lo, hi, h):
    """Mesh the zero surface of a signed distance function (surface nets, then pulled onto the surface)."""
    ax = [np.arange(a, b + h, h) for a, b in zip(lo, hi)]; G = np.stack(np.meshgrid(*ax, indexing='ij'), -1); S = G.shape[:3]
    V = f(G.reshape(-1, 3)).reshape(S); I = V < 0; n = np.array(S) - 1
    acc = np.zeros((*n, 3)); cnt = np.zeros(n)
    for d in range(3):
        a, b = [u for u in range(3) if u != d]
        sl = lambda d0, a0, b0: tuple({d: slice(d0, S[d] - 1 + d0), a: slice(a0, S[a] - 1 + a0), b: slice(b0, S[b] - 1 + b0)}[k] for k in range(3))
        for i in (0, 1):
            for j in (0, 1):
                p, q = sl(0, i, j), sl(1, i, j); x = I[p] != I[q]; t = np.where(x, V[p] / np.where(x, V[p] - V[q], 1), 0)
                acc += np.where(x[..., None], G[p] + (G[q] - G[p]) * t[..., None], 0); cnt += x
    use = cnt > 0; idx = -np.ones(n, int); idx[use] = np.arange(use.sum()); v = acc[use] / cnt[use][:, None]; F = []
    for d in range(3):
        a, b = (d + 1) % 3, (d + 2) % 3
        p = [slice(None)] * 3; q = [slice(None)] * 3; p[d] = slice(0, -1); q[d] = slice(1, None)
        e = np.argwhere(I[tuple(p)] != I[tuple(q)]); e = e[(e[:, a] > 0) & (e[:, b] > 0) & (e[:, a] < n[a]) & (e[:, b] < n[b])]
        ea, eb = np.eye(3, dtype=int)[a], np.eye(3, dtype=int)[b]
        quad = np.stack([idx[tuple((e - ea * s - eb * r).T)] for s, r in ((1, 1), (0, 1), (0, 0), (1, 0))], 1)
        flip = ~I[tuple(e.T)]; quad[flip] = quad[flip][:, ::-1]; F.append(quad)
    for _ in range(3):
        g = np.stack([(f(v + np.eye(3)[k] * 1e-3) - f(v - np.eye(3)[k] * 1e-3)) / 2e-3 for k in range(3)], 1)
        v = v - f(v)[:, None] * g / np.maximum((g * g).sum(1), 1e-6)[:, None]
    return v, np.concatenate(F)

def smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k / 4
def smax(a, b, k): return -smin(-a, -b, k)
def ell(p, c, r):
    q = p - np.array(c); r = np.array(r); k0 = np.linalg.norm(q / r, axis=1); k1 = np.linalg.norm(q / r ** 2, axis=1); return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
def chain(p, pts, rad, k=.06, flat=1.0):
    """Smooth sausage through points with a radius at each, flattened in y."""
    pts = spline(np.array(pts, float), 14); rad = np.interp(np.linspace(0, 1, len(pts)), np.linspace(0, 1, len(rad)), rad); d = None
    q = p * [1, 1 / flat, 1]
    for a, b, ra, rb in zip(pts[:-1], pts[1:], rad[:-1], rad[1:]):
        ab = b - a; t = np.clip(((q - a) @ ab) / (ab @ ab), 0, 1); e = np.linalg.norm(q - a - t[:, None] * ab, axis=1) - lerp(ra, rb, t); d = e if d is None else np.minimum(d, e)
    return d * min(1, flat)

def spline(P, n=24):
    """Catmull-Rom through points."""
    P = np.asarray(P, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); t = np.linspace(0, len(P) - 1, n); i = np.minimum(t.astype(int), len(P) - 2); f = (t - i)[:, None]
    a, b, c, d = Q[i], Q[i + 1], Q[i + 2], Q[i + 3]; return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f ** 2 + (3 * b - a - 3 * c + d) * f ** 3)

class Tube:
    """A swept tube whose shape can change every frame. rad: [(t, r)...], cols: [(t, hex)...]."""
    def __init__(s, name, rad, cols, m, n=56, seg=28, closed=False):
        s.n, s.seg, s.closed = n, seg, closed; t = np.linspace(0, 1, n); s.t = t
        s.r = np.interp(t, *zip(*rad)); k = np.array([.25, .5, .25])
        for _ in range(3): s.r[1:-1] = np.convolve(s.r, k, 'valid')
        c = np.stack([np.interp(t, [x for x, _ in cols], [col(h)[i] for _, h in cols]) for i in range(3)], 1)
        q = lambda i, j: (i % n) * seg + j % seg
        F = [(q(i, j), q(i, j + 1), q(i + 1, j + 1), q(i + 1, j)) for i in range(n if closed else n - 1) for j in range(seg)]
        if not closed: F += [tuple(range(seg))[::-1], tuple(range((n - 1) * seg, n * seg))]
        s.o = mesh(name, np.zeros((n * seg, 3)), F, np.repeat(c, seg, 0), m)
    def set(s, pts, mat_=None, scale=1.0, raw=False):
        P = np.asarray(pts) if raw else spline(pts, s.n)
        T = (np.roll(P, -1, 0) - np.roll(P, 1, 0)) if s.closed else np.gradient(P, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1), 1e-9)[:, None]
        N = np.cross(T, [0, 1, .001]); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]; B = np.cross(T, N); a = np.linspace(0, math.tau, s.seg, endpoint=False)
        v = P[:, None] + (np.cos(a)[None, :, None] * N[:, None] + np.sin(a)[None, :, None] * B[:, None]) * (s.r * scale)[:, None, None]
        move(s.o, v.reshape(-1, 3)); s.o.matrix_world = mat_ or Matrix(); return s

# ------------------------------------------------------------------ materials
def skin(name='skin', speck=1.0, rough=.36, sss=.35):
    """Wet shell: vertex colour + freckles, soft light under the surface, a clear wet coat with dry patches."""
    m = mat(name, '#ffffff', rough, coat=.8, sss=sss); n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']; i = b.inputs
    i['Subsurface Radius'].default_value = (1, .32, .18); i['Subsurface Scale'].default_value = .09; i['Coat IOR'].default_value = 1.4; i['Specular IOR Level'].default_value = .4
    at = n.new('ShaderNodeVertexColor'); at.layer_name = 'Col'; tc = n.new('ShaderNodeTexCoord'); c = at.outputs[0]
    def freckles(scale, size, keep, to, fac):
        nonlocal c
        v = n.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = scale; l.new(tc.outputs['Object'], v.inputs['Vector'])
        r = n.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'; l.new(v.outputs['Distance'], r.inputs[0]); r.inputs[1].default_value = size; r.inputs[2].default_value = size * .55; r.inputs[3].default_value = 0; r.inputs[4].default_value = 1
        sx = n.new('ShaderNodeSeparateColor'); l.new(v.outputs['Color'], sx.inputs[0]); k = n.new('ShaderNodeMath'); k.operation = 'LESS_THAN'; l.new(sx.outputs[0], k.inputs[0]); k.inputs[1].default_value = keep
        a = n.new('ShaderNodeVertexColor'); a.layer_name = 'Col'   # only where the shell is red: freckles fade on cream
        sp = n.new('ShaderNodeSeparateColor'); l.new(a.outputs[0], sp.inputs[0]); rd = n.new('ShaderNodeMapRange'); l.new(sp.outputs[1], rd.inputs[0]); rd.inputs[1].default_value = .32; rd.inputs[2].default_value = .14; rd.inputs[3].default_value = 0; rd.inputs[4].default_value = fac * speck
        red = n.new('ShaderNodeMath'); red.operation = 'MULTIPLY'; l.new(rd.outputs[0], red.inputs[0]); l.new(a.outputs['Alpha'], red.inputs[1])
        p = n.new('ShaderNodeMath'); p.operation = 'MULTIPLY'; l.new(r.outputs[0], p.inputs[0]); l.new(k.outputs[0], p.inputs[1]); q = n.new('ShaderNodeMath'); q.operation = 'MULTIPLY'; l.new(p.outputs[0], q.inputs[0]); l.new(red.outputs[0], q.inputs[1])
        x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'; l.new(q.outputs[0], x.inputs['Factor']); l.new(c, x.inputs[6]); x.inputs[7].default_value = lin(to); c = x.outputs[2]
    if speck: freckles(8, .30, .40, '#FFB184', .6); freckles(17, .32, .34, '#FFC9A0', .55); freckles(11, .3, .22, '#9E1F1C', .45)
    l.new(c, i['Base Color'])
    t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 5; t.inputs['Detail'].default_value = 3; l.new(tc.outputs['Object'], t.inputs['Vector'])
    w = n.new('ShaderNodeMapRange'); l.new(t.outputs[0], w.inputs[0]); w.inputs[1].default_value = .35; w.inputs[2].default_value = .65; w.inputs[3].default_value = .03; w.inputs[4].default_value = .22; l.new(w.outputs[0], i['Coat Roughness'])
    g = n.new('ShaderNodeTexNoise'); g.inputs['Scale'].default_value = 38; g.inputs['Detail'].default_value = 4; l.new(tc.outputs['Object'], g.inputs['Vector'])
    u = n.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .22; u.inputs['Distance'].default_value = .012; l.new(g.outputs[0], u.inputs['Height']); l.new(u.outputs[0], i['Normal']); return m

def painted(name, **k):
    m = mat(name, '#ffffff', **k); n = m.node_tree.nodes; a = n.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; m.node_tree.links.new(a.outputs[0], n['Principled BSDF'].inputs['Base Color']); return m

def celluloid():
    """Green eyeshade: light comes through it, and a bit of the background too."""
    m = bpy.data.materials.new('eyeshade'); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']; b.inputs['Base Color'].default_value = lin('#0C8A4E'); b.inputs['Roughness'].default_value = .12; b.inputs['Coat Weight'].default_value = 1
    t = n.new('ShaderNodeBsdfTranslucent'); t.inputs[0].default_value = lin('#37E08A'); p = n.new('ShaderNodeBsdfTransparent'); p.inputs[0].default_value = lin('#4FE39A')
    a, c = n.new('ShaderNodeMixShader'), n.new('ShaderNodeMixShader'); a.inputs[0].default_value = .5; c.inputs[0].default_value = .3
    l.new(b.outputs[0], a.inputs[1]); l.new(t.outputs[0], a.inputs[2]); l.new(a.outputs[0], c.inputs[1]); l.new(p.outputs[0], c.inputs[2]); l.new(c.outputs[0], n['Material Output'].inputs[0]); return m

# ------------------------------------------------------------------ parts
def sphere_dirs(sub=7):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1); o = bpy.context.object; me = o.data; v = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', v)
    f = np.empty(len(me.loops), 'i'); me.loops.foreach_get('vertex_index', f); bpy.data.objects.remove(o); return v.reshape(-1, 3).astype(float), f.reshape(-1, 3)

def rim(az): return -.34 * np.exp(-(az / .85) ** 2) + .05      # where shell meets belly; az = angle from the front

def shell_shape(s):
    """Unit directions -> body surface + colour. A bun-shaped shell with a scalloped edge over a soft cream belly."""
    p = 2.35; q = s / (np.abs(s) ** p).sum(1)[:, None] ** (1 / p); az = np.arctan2(s[:, 0], -s[:, 1]); z = q[:, 2]
    wide = 1 + .07 * z - .16 * np.clip(-z, 0, 1) ** 1.5
    v = np.stack([q[:, 0] * 1.0 * wide, q[:, 1] * .84 * wide, q[:, 2] * np.where(z > 0, .93, .76)], 1)
    n = v / np.linalg.norm(v, axis=1)[:, None]; e = z - rim(az); side = sstep(.55, 1.1, np.abs(az)) * sstep(3.1, 2.3, np.abs(az))
    up = sstep(-.055, .02, e); lip = np.exp(-((e - .05) / .075) ** 2); scal = .5 + .5 * np.cos(az * 17)
    d = .045 * up + lip * (.030 + .055 * scal * (.45 + .55 * side))                       # shell lies over the belly, with a beaded edge
    d += .035 * np.exp(-(((np.abs(v[:, 0]) - .50) / .20) ** 2 + ((v[:, 2] - .17) / .17) ** 2)) * (v[:, 1] < 0)   # cheeks
    for k in (-.34, -.58): d -= .012 * np.exp(-((z - k) / .018) ** 2) * (e < -.03) * (np.abs(az) < 1.4)          # belly folds
    v = v + n * d[:, None]
    top = sstep(.1, .95, z); c = mixc(col(CORAL), col(DEEP), .55 * top * (.6 + .8 * noise3(s, 2.6)))
    c = mixc(c, col('#FF7A55'), .5 * sstep(.25, -.3, z)); c = mixc(c, col(DEEP), .5 * np.exp(-((e + .005) / .035) ** 2))
    cheek = np.exp(-(((np.abs(v[:, 0]) - .56) / .17) ** 2 + ((v[:, 2] - .10) / .12) ** 2)) * (v[:, 1] < 0); c = mixc(c, col('#FF3F55'), .55 * cheek)
    face = np.exp(-((v[:, 0] / .74) ** 4 + ((v[:, 2] - .12) / .42) ** 4)) * (v[:, 1] < 0); belly = sstep(-.035, -.065, e); b = mixc(col(CREAM), col('#F5A983'), np.clip(.15 + .7 * sstep(-.35, -1, z), 0, 1)); return v, np.hstack([mixc(c, b, belly), (1 - .93 * face)[:, None]])

def claw_parts(big=True):
    """Palm with the fixed finger, and the moving finger (pivot at its own origin). Points up, in the xz plane. Returns (meshes, hinge)."""
    k = 1.0; hinge = np.array([-.17, 0, .64]); inner = lambda p: p[:, 0]
    def palm(p):
        d = ell(p, (0, 0, .42), (.42, .29, .41)); d = smin(d, ell(p, (.13, 0, .58), (.28, .25, .30)), .2); d = smin(d, chain(p, [(0, 0, .02), (0, 0, .2)], [.12, .2]), .12)
        d = smin(d, chain(p, [(.20, 0, .62), (.335, 0, .88), (.27, 0, 1.13), (.06, 0, 1.30)], [.20, .185, .135, .05], flat=.95), .12)
        for x, z, r in ((.155, .93, .05), (.135, 1.07, .042)): d = smin(d, np.linalg.norm(p - [x, 0, z], axis=1) - r, .05)
        return smax(d, .075 - np.linalg.norm((p - [hinge[0] - .0, 0, hinge[2] + .17]) * [1, .45, 1], axis=1), .08)
    def dact(p):
        d = chain(p, [(0, 0, -.03), (-.115, 0, .20), (-.05, 0, .44), (.15, 0, .60)], [.175, .165, .12, .045], flat=.95)
        for x, z, r in ((.03, .25, .045), (.07, .38, .038)): d = smin(d, np.linalg.norm(p - [x, 0, z], axis=1) - r, .05)
        return d
    h = .014 if FINAL else .02; out = []
    for f, lo, hi, z0 in ((palm, (-.5, -.36, -.14), (.62, .36, 1.42), .0), (dact, (-.36, -.26, -.26), (.28, .26, .72), .64)):
        v, F = nets(f, lo, hi, h); z = v[:, 2] + z0; c = mixc(col(CORAL), col(DEEP), .5 * noise3(v, 3.1, 4) * sstep(.2, .6, z)); c = mixc(c, col('#FF7A55'), .5 * sstep(.35, 0, z))
        out.append((v, F, mixc(c, col(TIP), sstep(.98, 1.2, z))))
    return out, hinge

def dome(half, r0, r1, n=40, seg=96):
    """Thick spherical cap around +z with a rounded edge, polar half angle `half`. Returns vertices, n rings."""
    k = 10; th = np.concatenate([np.linspace(0, half, n), half + (r1 - r0) / 2 / r0 * np.sin(np.linspace(0, math.pi, k)[1:-1]), np.linspace(half, 0, n)])
    rr = np.concatenate([np.full(n, r1), (r0 + r1) / 2 + (r1 - r0) / 2 * np.cos(np.linspace(0, math.pi, k)[1:-1]), np.full(n, r0)]); a = np.linspace(0, math.tau, seg, endpoint=False)
    return np.stack([np.outer(rr * np.sin(th), np.cos(a)), np.outer(rr * np.sin(th), np.sin(a)), np.repeat((rr * np.cos(th))[:, None], seg, 1)], -1).reshape(-1, 3), len(th)
def rings(n, seg, closed=False): return [(i * seg + j, i * seg + (j + 1) % seg, (i + 1) % n * seg + (j + 1) % seg, (i + 1) % n * seg + j) for i in range(n if closed else n - 1) for j in range(seg)]

EYE_R = .375
REST = dict(
    x=0, z=0, sq=0, roll=0, twist=0, pitch=0,                                  # whole crab: slide, jump, squash, lean
    by=0, bx=0, breath=0,                                                     # body on its legs
    eye=(0, 0), look=(0, .0), lids=(.15, .15), low=(0, 0), brow=(0, 0), pupil=1, apart=0, ext=(0, 0),   # lids: 0 open .. 1 shut, per eye; brow + = worried
    visor=(0, 0, 0), bow=0, bowz=0,
    mouth=(.35, .08, .175, 0, 0, .05),                                         # half width, open, smile, x, z, smirk
    big=(1.28, -.36, 1.02, -.10, .0, .0, .22), small=(-1.24, -.56, .86, -.02, 0, -.25, .24),   # wrist x y z (body space), lean, tip to viewer, turn, open
    feet=[0] * 6, drop=-1)
LEGS = [(s, k) for s in (-1, 1) for k in range(3)]
HIP = [(.62, -.30, -.38), (.76, .0, -.34), (.76, .30, -.30)]; KNEE = [(1.10, -.62, .40), (1.40, -.12, .58), (1.44, .42, .70)]; FOOT = [(1.10, -.80, 0), (1.60, -.38, 0), (1.84, .22, 0)]

class Pinch:
    def __init__(s, speck=1.0):
        s.skin = skin(speck=speck); s.lid = skin('lid', speck=.5); s.lips = skin('lips', speck=0); s.cloth = mat('linen', '#FFF6E6', .75, sheen=.3, bump=.25, bump_scale=90); s.ink = painted('satin', rough=.42, sheen=.3, coat=.25, bump=.1, bump_scale=60); s.brass = brass()
        s.dark = mat('mouth', '#7A1626', .5, coat=.3); s.pink = mat('tongue', '#F2647A', .35, coat=.6, sss=.3); s.white = painted('eye', rough=.15, coat=1, sss=.0); s.glint = mat('glint', '#ffffff', emit=3.2); s.green = celluloid()
        # body
        d, F = sphere_dirs(7 if FINAL else 6); v, c = shell_shape(d); s.body = mesh('body', v, F, c, s.skin); s.body.data.materials.append(s.dark); s.tree = BVHTree.FromPolygons(v.tolist(), F.tolist())
        s.cut = mesh('mouthcut', np.zeros((28 * 48, 3)), [f[::-1] for f in rings(28, 48)] + [tuple(range(48)), tuple(range(27 * 48, 28 * 48))[::-1]], None, s.dark); s.cut.hide_render = True; s.cut.display_type = 'WIRE'
        b = s.body.modifiers.new('mouth', 'BOOLEAN'); b.object = s.cut; b.operation = 'DIFFERENCE'; b.solver = 'MANIFOLD'; b.material_mode = 'TRANSFER'
        s.lip = Tube('lip', [(0, .021), (1, .021)], [(0, '#D8402F'), (1, '#D8402F')], s.lips, n=80, seg=12, closed=True)
        s.tongue = lathe([(math.sin(a) * 1, math.cos(a)) for a in np.linspace(0.001, math.pi - .001, 24)], m=s.pink, seg=40)
        # eyes
        s.eyes = []; n = 180; seg = 128; th = np.concatenate([np.linspace(0, 1.0, 130), np.linspace(1.0, math.pi, n - 130 + 1)[1:]]); a = np.linspace(0, math.tau, seg, endpoint=False)
        R = EYE_R * (1 + .035 * sstep(.95, .25, th)); s.th, s.ea = th, a; rng = np.random.default_rng(3)
        ev = np.stack([np.outer(R * np.sin(th), np.cos(a)), -np.repeat((R * np.cos(th))[:, None], seg, 1), np.outer(R * np.sin(th), np.sin(a))], -1).reshape(-1, 3)
        st = np.zeros(seg)
        for f in (7, 11, 17, 23, 31): st += np.cos(a * f + rng.uniform(0, 7)) / f ** .4
        s.streak = st / np.abs(st).max()
        dv, dn = dome(1.5, EYE_R * 1.03, EYE_R * 1.13)
        for k in (-1, 1):
            e = dict(k=k, ball=mesh('eye', ev, rings(n, seg), None, s.white), up=mesh('lid', dv, rings(dn, 96), None, s.lid), lo=mesh('lid', dv, rings(dn, 96), None, s.lid), stalk=Tube('stalk', [(0, .24), (.18, .165), (.5, .13), (.8, .15), (1, .19)], [(0, CORAL), (.5, '#F4674A'), (1, CORAL)], s.skin, n=32))
            edge = np.repeat(np.exp(-((np.arange(dn) - dn / 2) / 9.0) ** 4), 96); paint(e['up'].data, mixc(col('#F4583D'), col('#6E0F14'), edge)); paint(e['lo'].data, mixc(col('#F96A4E'), col('#C5392C'), .6 * edge))
            e['g'] = [mesh('glint', *s.disc(r), None, s.glint) for r in (.072, .034)]; s.eyes.append(e)
        # eyeshade
        s.visor_parts()
        # bow tie
        def bow(p):
            q = p.copy(); q[:, 0] = np.abs(q[:, 0]); d = chain(q, [(.02, 0, 0), (.16, 0, .0), (.27, 0, 0)], [.05, .125, .185], flat=.5); d = smax(d, q[:, 0] - .32 - .025 * np.cos(q[:, 2] * 20), .035)
            fold = .016 * np.exp(-((np.abs(q[:, 2]) - .035 - q[:, 0] * .12) / .014) ** 2) * sstep(.05, .1, q[:, 0]) * sstep(.25, .15, q[:, 0]); return d + fold
        v, F = nets(bow, (-.42, -.16, -.24), (.42, .16, .24), .007 if FINAL else .014); dots = np.array([(x * k, z) for k in (-1, 1) for x, z in ((.13, .03), (.21, -.06), (.235, .09), (.30, .015), (.285, -.135), (.15, -.075))]); near = np.min(np.linalg.norm(v[:, None, [0, 2]] - dots[None], axis=2), 1); s.bow = mesh('bow', v, F, mixc(col('#2C2350'), col('#FFE9C4'), sstep(.027, .019, near)), s.ink)
        v, F = nets(lambda p: ell(p, (0, 0, 0), (.062, .075, .078)), (-.1, -.1, -.1), (.1, .1, .1), .012); s.knot = mesh('knot', v, F, col('#2C2350'), s.ink)
        # claws
        s.claws = {}
        for name, size in (('big', 1.0), ('small', .66)):
            (pv, dv), hinge = claw_parts(); o = [mesh(name + 'palm', *pv, s.skin), mesh(name + 'finger', *dv, s.skin)]
            arm = Tube('arm', [(0, .15), (.2, .17), (.42, .15), (.5, .125), (.6, .15), (.9, .13), (1, .12)], [(0, CORAL), (.5, DEEP), (.6, CORAL), (1, CORAL)], s.skin)
            s.claws[name] = dict(size=size, parts=o, hinge=hinge, arm=arm, cuff=s.cuff(), k=1 if name == 'big' else -1)
        s.drop = lathe([(1e-3, 1.9), (.10, 1.55), (.34, 1.0), (.72, .45), (.95, .0), (.98, -.3), (.8, -.68), (.45, -.92), (1e-3, -1.0)], m=mat('drop', '#9FE0FF', .05, coat=1, trans=.6, ior=1.33), seg=40)
        s.legs = [Tube('leg', [(0, .13), (.25, .155), (.42, .125), (.47, .105), (.56, .125), (.8, .085), (.96, .04), (1, .015)], [(0, CORAL), (.42, CORAL), (.48, DEEP), (.56, CORAL), (.78, '#F97A5A'), (1, TIP)], s.skin) for _ in LEGS]

    def disc(s, r, n=8, seg=32):
        t = np.linspace(0, math.pi / 2, n); a = np.linspace(0, math.tau, seg, endpoint=False); v = np.stack([np.outer(np.sin(t), np.cos(a)) * r, np.repeat(-np.cos(t)[:, None] * r * .25, seg, 1), np.outer(np.sin(t), np.sin(a)) * r], -1).reshape(-1, 3); return v, rings(n, seg)

    def cuff(s):
        pr = [(.118, -.02), (.128, -.03), (.152, -.02), (.172, .05), (.19, .15), (.198, .165), (.192, .178), (.176, .172), (.155, .1), (.12, .0), (.118, -.02)]
        pr = spline(np.array([(a, 0, b) for a, b in pr]), 60)[:, [0, 2]]; a = lathe(pr.tolist(), m=s.cloth, seg=64); b = lathe([(1e-3, .034), (.02, .032), (.036, .02), (.04, .0), (.034, -.012)], m=s.brass, seg=32); return a, b

    def visor_parts(s):
        """Band round both eyes and a peak of green celluloid. Local space: origin in the middle of the band, peak to -y."""
        A, B = .80, .43; s.VA, s.VB = A, B; n = 120; t = np.linspace(0, math.tau, n, endpoint=False)
        ring = np.stack([A * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .8, B * np.sin(t), 0 * t], 1)
        prof = np.array([(-.02, -.05), (.02, -.05), (.028, -.03), (.028, .03), (.02, .05), (-.02, .05)]); nn = ring / np.array([A * A, B * B, 1]); nn /= np.linalg.norm(nn, axis=1)[:, None]
        v = (ring[:, None] + nn[:, None] * prof[None, :, :1] + np.array([0, 0, 1]) * prof[None, :, 1:]).reshape(-1, 3); s.band = mesh('band', v, rings(n, 6, True), None, mat('strap', '#14503A', .6, sheen=.4, bump=.2, bump_scale=80))
        nu, nv = 90, 20; u = np.linspace(-1, 1, nu); w = np.linspace(0, 1, nv); ang = -math.pi / 2 + u * math.radians(84)
        base = np.stack([A * np.sign(np.cos(ang)) * np.abs(np.cos(ang)) ** .8, B * np.sin(ang), 0 * ang], 1); L = .56 * np.cos(u * math.pi / 2) ** .55 + .0
        out = np.stack([base[:, 0] * .16, -np.ones(nu), 0 * ang], 1); out /= np.linalg.norm(out, axis=1)[:, None]
        P = base[:, None] + out[:, None] * (L[:, None] * w)[..., None]; P[..., 2] += -.16 * (P[..., 0] / A) ** 2 * w + L[:, None] * (.62 * w - .22 * w ** 2)
        q = lambda i, j: i * nv + j; o = mesh('peak', P.reshape(-1, 3), [(q(i, j), q(i + 1, j), q(i + 1, j + 1), q(i, j + 1)) for i in range(nu - 1) for j in range(nv - 1)], None, s.green)
        m = o.modifiers.new('t', 'SOLIDIFY'); m.thickness = .022; m.offset = 0; s.peak = o
        s.edge = Tube('edge', [(0, .017), (1, .017)], [(0, CREAM), (1, CREAM)], s.brass, n=90, seg=10); s.edge.set(P[:, -1], raw=True); s.hat = [s.band, s.peak, s.edge.o]

    def front(s, x, z):
        hit = s.tree.ray_cast(Vector((x, -5, z)), Vector((0, 1, 0))); return hit[0], hit[1]

    def pose(s, **over):
        p = {**REST, **over}; sq = p['sq']; xy = 1 / math.sqrt(1 + sq)
        R = M((p['x'], 0, p['z'])) @ Matrix.Diagonal((xy, xy, 1 + sq, 1)); br = p['breath']
        B = M((p['bx'], 0, .95 + p['by']), (p['pitch'], p['roll'], p['twist'])); Bs = B @ Matrix.Diagonal((1 + br * .5, 1 + br * .5, 1 + br, 1)); W_ = R @ Bs
        s.body.matrix_world = W_; s.cut.matrix_world = W_
        # mouth: an outline lofted into the body
        w, o, c, mx, mz, sk = p['mouth']; a = np.linspace(0, math.tau, 48, endpoint=False); ca, sa = np.cos(a), np.sin(a); o = max(o, .035)
        X = w * np.sign(ca) * np.abs(ca) ** .85; top = c * (X / w) ** 2 + sk * X / w; Z = np.where(sa > 0, top + .10 * o * sa, top - o * np.abs(sa) ** .9); mzc = .26 + mz; xs = X + mx; zs = Z + mzc
        hit = [s.front(x, z) for x, z in zip(xs, zs)]; y = np.array([h[0].y if h[0] else -.5 for h in hit]); L = []
        for d in np.linspace(0, 1, 28): k = 1 - .35 * d ** 2; L.append(np.stack([mx + X * k, y - .06 + d * .36, mzc + np.where(Z > top - 1e-9, Z, Z) * k], 1))
        move(s.cut, np.concatenate(L)); s.lip.set(np.stack([xs, y, zs], 1)[np.round(np.linspace(0, 48, 80, endpoint=False)).astype(int) % 48] if 0 else np.stack([np.interp(np.linspace(0, 48, 80, endpoint=False), np.arange(49), np.append(q, q[0])) for q in (xs, y + .004, zs)], 1), W_, raw=True)
        s.tongue.hide_render = o < .07; s.tongue.matrix_world = W_ @ M((mx, float(y.min()) + .17, mzc - o * .95), (.25, 0, 0), (w * .62, .15, max(o * .45, .01)))
        # eyes
        cs = []
        for i, e in enumerate(s.eyes):
            k = e['k']; c_ = Vector((k * (.405 + p['apart']) + p['eye'][0], -.34, 1.41 + p['eye'][1] + p['ext'][i])); cs.append(c_); base = Vector((k * .30, -.27, .80))
            mid = (base + c_) / 2 + Vector((k * .02 - p['eye'][0] * .25, .03, 0)); e['stalk'].set([base, mid, c_ + Vector((0, .02, -EYE_R * .8))], W_)
            lid, low, brow = p['lids'][i], p['low'][i], p['brow'][i]; E = W_ @ M(c_)
            lx, lz = p['look']; e['ball'].matrix_world = E @ M((0, 0, 0), (-lz, 0, lx - k * .06)); s.iris(e['ball'], p['pupil'])
            lowe = max(lerp(-58, -27, lid), lerp(-58, -12, low)); upe = lerp(56, lowe + 1, lid); half = math.radians(lerp(76, 90, lid)); off = half - math.pi / 2
            dv, _ = dome(half, EYE_R * 1.03, EYE_R * 1.135); move(e['up'], dv); up = math.radians(90 - upe) ; e['up'].matrix_world = E @ Matrix.Rotation(k * brow, 4, 'Y') @ Matrix.Rotation(math.radians(upe) + half - math.pi / 2 - 0, 4, 'X').inverted()
            dv, _ = dome(math.radians(lerp(74, 90, max(lid, low * .6))), EYE_R * 1.02, EYE_R * 1.085); move(e['lo'], dv); hl = math.radians(lerp(74, 90, max(lid, low * .6)))
            e['lo'].matrix_world = E @ Matrix.Rotation(-k * brow * .3, 4, 'Y') @ Matrix.Rotation(math.radians(-lowe) + hl - math.pi / 2, 4, 'X') @ Matrix.Rotation(math.pi, 4, 'X')
            for g, (gx, gz) in zip(e['g'], ((-.27, .30), (.24, -.26))):
                q = Matrix.Rotation(lx * .55 - k * .06, 4, 'Z') @ Matrix.Rotation(-lz * .55, 4, 'X') @ Matrix.Rotation(gx, 4, 'Z').inverted().inverted() @ Matrix.Rotation(-gz, 4, 'X'); g.matrix_world = E @ q @ M((0, -EYE_R * 1.032, 0)); g.hide_render = lid > .7
        # eyeshade rides on the eyes
        mid = (cs[0] + cs[1]) / 2; dx = cs[1] - cs[0]; tilt = math.atan2(dx.z, dx.x); vx, vz, vr = p['visor']; V = W_ @ M(mid + Vector((vx, .03, .255 + vz)), (-.30 - .5 * vz, -tilt + .07 + vr, 0))
        for o_ in s.hat: o_.matrix_world = V
        # a drop of sweat rolls down his forehead
        t = p['drop']; s.drop.hide_render = t < 0 or t > .8
        if t >= 0: dp, dn = s.front(-.66 - .10 * t, .62 - .50 * (t / .8) ** 2); g = .062 * min(1, t * 8 + .3) * (1 if t < .68 else max((.8 - t) / .12, .1)); s.drop.matrix_world = W_ @ M(dp + dn * .02, (-.3, .25, 0), (g, g * .8, g * (1 + .3 * t)))
        # bow tie
        hp, hn = s.front(0, -.225); q = Vector((0, -1, 0)).rotation_difference(hn).to_matrix().to_4x4(); K = W_ @ M(hp + hn * .05 + Vector((0, 0, p['bowz']))) @ q @ M((0, 0, 0), (0, .05 + p['bow'], 0)); s.bow.matrix_world = K @ M((0, 0, 0), (0, 0, 0), (1.3, 1.2, 1.25)); s.knot.matrix_world = K @ M((0, -.03, 0), (0, 0, 0), (1.35,) * 3)
        # arms and claws
        for name, e in s.claws.items():
            x, y, z, lean, tip, turn, op = p[name]; k, sz = e['k'], e['size']; wr = B @ Vector((x, y, z - .95)); C = R @ M(wr) @ M((0, 0, 0), (tip, lean, turn)) ; Cs = C @ Matrix.Diagonal((sz * (1 if k > 0 else -1), sz, sz, 1))
            e['parts'][0].matrix_world = Cs; e['parts'][1].matrix_world = Cs @ M(e['hinge'], (0, -op, 0))
            sh = B @ Vector((k * .76, -.34, -.08)); d = wr - sh; up = (C.to_3x3() @ Vector((0, 0, 1))).normalized(); el = sh + d * .5 + Vector((k * .20, -.06, -.24)) * (1.0 if k > 0 else .8); e['arm'].set([sh - Vector((k * .12, -.1, 0)), sh.lerp(el, .55) + Vector((k * .03, 0, 0)), el, wr - up * .16 * sz, wr + up * .05], R, .95 if k > 0 else .78)
            u = Matrix.Diagonal((1.0, 1.0, 1.0, 1)) if k > 0 else Matrix.Diagonal((.82,) * 3 + (1,)); e['cuff'][0].matrix_world = C @ M((0, 0, -.13 * (1 if k > 0 else .85))) @ u; e['cuff'][1].matrix_world = C @ M((0, 0, -.05 * (1 if k > 0 else .85))) @ u @ M((.06, -.172, 0), (math.pi / 2, 0, 0))
        # legs: feet stay put, the rest follows the body
        for i, (k, j) in enumerate(LEGS):
            h = B @ Vector((k * HIP[j][0], HIP[j][1], HIP[j][2])); f = Vector((k * FOOT[j][0], FOOT[j][1], FOOT[j][2] + p['feet'][i])); kn = Vector((k * KNEE[j][0], KNEE[j][1], KNEE[j][2] + p['by'] * .7 + p['feet'][i] * .6)) + Vector((p['bx'] * .5, 0, 0))
            s.legs[i].set([h, h.lerp(kn, .55) + Vector((0, 0, .07)), kn, kn.lerp(f, .5) + Vector((k * .07, 0, .03)), f], R)

    def iris(s, o, pupil):
        th, a, seg = s.th, s.ea, len(s.ea); r1, r0 = .80, .50 * pupil; t = th[:, None]; g = np.sin(a)[None]
        edge = sstep(r1 + .02, r1 - .03, t); u = np.clip((t - r0) / (r1 - r0), 0, 1); lowl = .5 - .5 * g
        iris = mixc(col('#3B1A10'), col('#B5631E'), np.clip(u * 1.5, 0, 1) * np.ones_like(g)); iris = mixc(iris, col('#FFC45A'), np.clip(lowl ** 1.5 * .95 * np.sin(np.clip(u, 0, 1) * math.pi) + .22 * s.streak[None] * (u > 0), 0, 1)); iris = mixc(iris, col('#2A120C'), .9 * sstep(.72, 1, u) * np.ones_like(g))
        c = mixc(np.ones_like(iris) * col('#FFFBF2'), iris, edge * np.ones_like(g)); c = mixc(c, col('#150A12'), sstep(r0 + .012, r0 - .02, t) * np.ones_like(g)); paint(o.data, c.reshape(-1, 3))

# ------------------------------------------------------------------ set
def stage(w, h, view=VIEW, samples=96, look='AgX - Punchy', foot_px=3, floor=True):
    s = scene(w, h, samples, True, look, .5); s.render.resolution_percentage = 100; s.cycles.sample_clamp_indirect = 4;
    if os.environ.get('THREADS'): s.render.threads_mode = 'FIXED'; s.render.threads = int(os.environ['THREADS'])
    s.cycles.max_bounces = 5; s.cycles.adaptive_threshold = .03
    sky('#BFD9F2', '#FFE9CF', '#C79A6B', .55)
    D = 13; lens = 36 * D / view; cam = camera((0, -D * math.cos(.13), 1.5 + D * math.sin(.13)), (0, 0, 1.5), lens)
    from bpy_extras.object_utils import world_to_camera_view as wv
    cam.data.sensor_fit = 'HORIZONTAL'; bpy.context.view_layer.update(); y = wv(s, cam, Vector((0, -.60, 0))).y; cam.data.shift_y = (y - foot_px / h) * h / w
    light('AREA', (-3.6, -5.2, 6.2), (0, 0, 1.2), 560, '#FFE2BD', 1.9); light('AREA', (4.5, -5, 2.6), (0, 0, 1.2), 110, '#BFD8FF', 4)
    light('AREA', (3.4, 4.2, 4.6), (0, 0, 1.4), 800, '#FFD3A0', 2.0); light('AREA', (-4.2, 3.4, 3.2), (0, 0, 1.4), 480, '#BFE4FF', 2.0)
    if not floor: return s
    f = box((9, 3.2, .1), (0, .9, -.06), 0, mat('ledge', '#D9AE62', .4)); f.visible_camera = False; return s

def shot(path):
    s = bpy.context.scene; os.makedirs(os.path.dirname(path), exist_ok=True); s.render.filepath = path; t = time.time(); bpy.ops.render.render(write_still=True); print(f'{path} {time.time() - t:.1f}s', flush=True); return path

def note(**k):
    """Merge facts into crab.json."""
    f = os.path.join(ROOT, OUT, 'crab.json'); os.makedirs(os.path.dirname(f), exist_ok=True); j = json.load(open(f)) if os.path.exists(f) else {}
    j.update(w=W, h=H); j['anims'] = {**j.get('anims', {}), **k.pop('anims', {})}; j.update(k); json.dump(j, open(f, 'w'), indent=1)

def droplets(P, n=46):
    """Beads of sea water on the shell, away from the face."""
    m = bpy.data.materials.new('water'); m.use_nodes = True; nn, l = m.node_tree.nodes, m.node_tree.links; t, g, x, f = nn.new('ShaderNodeBsdfTransparent'), nn.new('ShaderNodeBsdfGlossy'), nn.new('ShaderNodeMixShader'), nn.new('ShaderNodeFresnel')
    f.inputs[0].default_value = 1.38; g.inputs['Roughness'].default_value = .04; t.inputs[0].default_value = (1, 1, 1, 1); l.new(f.outputs[0], x.inputs[0]); l.new(t.outputs[0], x.inputs[1]); l.new(g.outputs[0], x.inputs[2]); l.new(x.outputs[0], nn['Material Output'].inputs[0])
    rng = np.random.default_rng(11); k = 0
    while k < n:
        d = rng.normal(size=3); d[2] = abs(d[2]) * .9 - .12; d[1] = -abs(d[1]); d /= np.linalg.norm(d); p, q = P.tree.ray_cast(Vector(d * 4), Vector(-d))[:2]
        if p is None or abs(p.x) > .86 or (abs(p.x) < .62 and -.3 < p.z < .5): continue
        r = .012 + .026 * rng.random() ** 2.5; bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1); o = put(bpy.context.object, m); k += 1
        o.matrix_world = P.body.matrix_world @ M(p) @ Vector((0, 0, 1)).rotation_difference(q).to_matrix().to_4x4() @ M((0, 0, r * .12), (0, 0, 0), (r, r * (1 + .3 * rng.random()), r * .55))

def coin(P):
    """His first gold coin, held up in the small claw."""
    c = lathe([(1e-3, .022), (.10, .022), (.112, .032), (.125, .022), (.205, .020), (.215, .036), (.242, .038), (.252, .028), (.254, 0), (.252, -.028), (.242, -.038), (1e-3, -.03)], m=mat('gold', '#FFCF55', .24, 1, bump=.06, bump_scale=10))
    c.matrix_world = P.claws['small']['parts'][0].matrix_world @ M((.04, -.02, 1.38), (math.pi / 2 - .42, 0, -.18), (1.8, 1.8, 1.8)); return c

HERO = dict(roll=-.035, twist=.05, lids=(.10, .10), low=(.30, .30), brow=(-.10, -.10), look=(.06, .05), mouth=(.35, .19, .17, 0, .02, .03), ext=(0, .03), visor=(0, .01, .05),
    big=(1.34, -.42, 1.20, .06, .0, .0, .34), small=(-1.24, -.66, 1.12, -.14, 0, -.2, .40), bow=-.04)

def on(im, c='#5b86a8'): b = Image.new('RGBA', im.size, c); b.alpha_composite(im.convert('RGBA')); return b

# ------------------------------------------------------------------ acting
def K(t, *k):
    """Eased keys: K(frame, (frame, value), ...). Values may be tuples."""
    if t <= k[0][0]: return k[0][1]
    for (a, x), (b, y) in zip(k, k[1:]):
        if t <= b: f = (t - a) / (b - a); f = f * f * (3 - 2 * f); return tuple(lerp(p, q, f) for p, q in zip(x, y)) if isinstance(x, tuple) else lerp(x, y, f)
    return k[-1][1]
def add(a, *b): return tuple(x + y for x, y in zip(a, b))
def wob(t, f, ph=0): return math.sin(math.tau * (t * f) - ph)
BIG, SMALL = REST['big'], REST['small']

def idle(f, n):
    u = f / n; b = wob(u, 2); bl = K(f, (23, .15), (24.2, 1), (25, 1), (27.5, .15)); tick = K(f, (29, .24), (30, .03), (31, .24), (32, .03), (33.5, .24)); g = K(f, (6, 0), (8, 1), (22, 1), (24, 0))
    return dict(breath=.022 * b, by=.022 * wob(u, 2, .5), roll=.018 * wob(u, 1, .4), lids=(bl, bl), look=(.30 * g, .06 * g), eye=(.03 * g, .018 * wob(u, 2, 1.0)), ext=(.0, .03 * g), brow=(-.05 * g, .10 * g),
        big=add(BIG, .012 * wob(u, 2, 1.1), 0, .035 * wob(u, 2, 1.1), .05 * wob(u, 2, 1.7), 0, 0, .05 * wob(u, 1, 1)), small=add(SMALL, 0, 0, .03 * wob(u, 2, 1.4), .05 * wob(u, 2, 2) , 0, 0, tick - .24), mouth=(.35, .08, .175 + .012 * b, 0, 0, .05 + .02 * g))

def cheer(f, n):
    z = K(f, (5, 0), (6, .05)) if f < 6 else max(0, .26 - .26 * ((f - 10) / 4.1) ** 2) if f < 14.2 else max(0, .10 - .10 * ((f - 17) / 2.6) ** 2)
    sq = K(f, (0, 0), (4, -.17), (6.5, .13), (10, .02), (13, .08), (15, -.16), (17.5, .05), (20.5, -.06), (23, .02), (25, 0)); up = K(f, (0, 0), (4, -.35), (8, 1), (17, 1), (25, 0)); hap = K(f, (1, 0), (4, .5), (8, 1), (18, 1), (24, 0)); fl = wob(f, .19) * K(f, (8, 0), (10, 1), (16, 1), (19, 0))
    tk = K(f, (5, 0), (7, -.05), (10, .13), (13.5, -.02), (14.5, 0)); return dict(z=z, sq=sq, roll=.05 * fl, lids=(lerp(.15, .0, hap),) * 2 if f > 5 else (K(f, (0, .15), (4, .55)),) * 2, low=(.72 * hap,) * 2, look=(0, .12 * hap), brow=(.10 * hap,) * 2,
        mouth=(.35 + .02 * hap, .08 + .255 * hap, .175 + .05 * hap, 0, .05 * hap, .05 * (1 - hap)), visor=(0, K(f, (6, 0), (11.5, .15), (15.5, 0), (18, .05), (20, 0)), .10 * K(f, (7, 0), (11, 1), (16, -.5), (20, 0))),
        big=add(BIG, .09 * up, 0, .42 * up, .20 * up + .22 * fl, 0, 0, .42 * hap * (1 + .5 * fl)), small=add(SMALL, -.06 * up, .1 * up, .66 * up, -.18 * up + .22 * fl, 0, .2 * up, .42 * hap * (1 - .5 * fl)), feet=[tk * (1 + .5 * (i % 3)) for i in range(6)])

def worry(f, n):
    w = K(f, (0, 0), (3, -.25), (8, 1)); u = (f - 8) / (n - 8); j = (1 if int(f) % 2 else -1) * w * (f > 5); look = K(f, (0, 0.), (4, 0.), (8, -.42), (16, -.42), (18, .42), (26, .42), (28, -.42), (40, -.42)); nib = .5 + .5 * wob(u, 4)
    bl = K(f, (16, 0), (17, 1), (18, 0), (26, 0), (27, 1), (28, 0)); return dict(x=.008 * j, sq=-.07 * w, by=-.06 * w + .012 * wob(u, 4) * w, pitch=.05 * w, breath=.02 * wob(u, 4) * w, lids=(max(lerp(.15, .24, w), bl),) * 2, low=(0, 0), brow=(.50 * w,) * 2, pupil=1 - .30 * w, look=(look * max(w, 0), .05 * w),
        eye=(.05 * look * w, -.02 * w), visor=(0, .07 * w, -.10 * w), mouth=(.35 - .12 * w, .08 + .08 * w + .03 * nib * w, .175 - .275 * w, 0, .05 * w, .05 * (1 - w)),
        big=add(BIG, -.22 * w, -.55 * w, (-.42 + .03 * nib) * w, -.42 * w + .02 * j, .25 * w, .25 * w, (-.10 + .12 * nib) * w), small=add(SMALL, .34 * w, -.46 * w, (-.28 + .03 * (1 - nib)) * w, .50 * w - .02 * j, .2 * w, -.1 * w, (-.1 + .14 * (1 - nib)) * w), drop=(f - 8) / (n - 8) if f >= 8 else -1)

def pinch(f, n):
    c = K(f, (0, BIG), (5, add(BIG, .12, .05, .34, .30, -.15, 0, .50)), (9, (1.00, -1.15, .98, -.30, 2.05, 0, .62)), (10.2, (.98, -1.15, .90, -.30, 2.2, 0, -.04)), (12, (.98, -1.15, .99, -.30, 2.1, 0, .5)), (13.3, (.98, -1.15, .89, -.30, 2.2, 0, -.04)), (16.5, (.98, -1.12, .95, -.28, 2.1, 0, -.04)), (23, BIG))
    d = K(f, (0, 0), (5, -.5), (9, 1), (16, 1), (22, 0)); sq = K(f, (0, 0), (5, .05), (9.5, -.08), (12, -.01), (13.5, -.07), (16, 0), (20, .02), (23, 0)); l = K(f, (1, .15), (4, 0), (8, .22), (15, .22), (17, .5), (20, .45), (23, .15)); return dict(sq=sq, roll=.09 * d, twist=.14 * d, pitch=.07 * max(d, 0), by=-.03 * max(d, 0), big=c, lids=(l, l), look=(K(f, (0, 0), (4, .30), (8, .32), (16, .30), (19, 0)), K(f, (0, 0), (4, .30), (8, -.50), (16, -.45), (19, 0))), low=(.35 * max(d, 0),) * 2,
        brow=(-.14 * abs(d),) * 2, mouth=(.35 - .05 * max(d, 0), .08, .175, .03 * d, 0, .05 + .05 * max(d, 0)), small=add(SMALL, -.03 * d, 0, .05 * d, -.15 * d, 0, 0, 0), eye=(.05 * d, 0))

def wave(f, n):
    w = K(f, (0, 0), (3, -.22), (8, 1), (22, 1), (29, 0)); e = K(f, (7, 0), (9, 1), (20, 1), (23, 0)); s1, s2 = wob(f - 8, 1 / 5.0), wob(f - 8, 1 / 5.0, .9); hap = K(f, (3, 0), (8, 1), (23, 1), (28, 0)); bl = K(f, (14, 0), (15, 1), (15.6, 1), (17, 0))
    return dict(sq=K(f, (0, 0), (3, -.06), (7, .05), (10, 0), (22, 0), (26, -.03), (29, 0)) + .012 * s2 * e, roll=-.05 * w + .025 * s2 * e, bx=-.05 * w, lids=(max(.15 - .11 * hap, bl),) * 2, low=(.6 * hap,) * 2, look=(.08 * w, .08 * hap), brow=(.05 * hap,) * 2,
        mouth=(.35 + .01 * hap, .08 + .19 * hap, .175 + .04 * hap, 0, .03 * hap, .05 * (1 - hap)), big=add(BIG, .03 * w + .07 * s1 * e, 0, .48 * w - .03 * abs(s1) * e, .16 * w + .34 * s2 * e, 0, 0, .28 * hap + .16 * s2 * e), small=add(SMALL, .0, 0, .03 * s2 * e, -.08 * w, 0, 0, 0), eye=(.02 * s1 * e, 0))

ANIMS = dict(idle=(idle, 42, 12, True, 0), cheer=(cheer, 26, 22, False, 0), worry=(worry, 32, 15, True, 8), pinch=(pinch, 24, 20, False, 0), wave=(wave, 30, 17, False, 0))   # function, frames, fps, loop, first frame of the loop

def frames(name):
    """All poses of an animation, with eyes, eyeshade and bow tie dragging behind on springs."""
    fn, n, fps, loop, frm = ANIMS[name]; P = [{**REST, **fn(f, n)} for f in range(n)]; order = list(range(n)) + (list(range(frm, n)) * 2 if loop else [])
    sig = lambda p: np.array([p['x'] + p['bx'] + 1.5 * p['roll'], p['z'] + 1.7 * p['sq'] + p['by'] + 1.5 * p['breath'] * .5]); x0 = sig(P[0]); S = {k: [x0.copy(), np.zeros(2)] for k in ('eye', 'bow')}
    for c, i in enumerate(order):
        a, b = sig(P[order[c - 1]] if c else P[0]), sig(P[i])
        for k, hz, z in (('eye', 5.0, .38), ('bow', 3.6, .25)):
            y, v = S[k]; w = math.tau * hz; dt = 1 / fps / 24
            for q in range(24): v += (w * w * (lerp(a, b, (q + 1) / 24) - y) - 2 * z * w * v) * dt; y += v * dt
            d = np.clip(y - b, -.22, .22); P[i][k + '_'] = d
    for p in P:
        e, b = p.pop('eye_'), p.pop('bow_'); p['eye'] = (p['eye'][0] + .8 * e[0], p['eye'][1] + .45 * e[1]); p['visor'] = (p['visor'][0], p['visor'][1] + max(0, .25 * e[1]), p['visor'][2] + .5 * e[0]); p['bow'] = p['bow'] + 1.6 * b[0] + .5 * b[1]; p['bowz'] = .2 * b[1]
    return P

def sheet(ims, cols): b = Image.new('RGBA', (cols * ims[0].width, -(-len(ims) // cols) * ims[0].height)); [b.paste(m, (i % cols * m.width, i // cols * m.height)) for i, m in enumerate(ims)]; return b

if __name__ == '__main__':
    a = sys.argv[1:] or ['look']; E = os.environ.get; kind = a[0]
    if kind == 'look':                                    # look "z=.2, roll=.1"  or  look cheer 9
        w = int(E('WPX', 420)); s = stage(w, w * H // W); s.cycles.samples = int(E('SPP', 16)); P = Pinch(); P.pose(**(frames(a[1])[int(a[2])] if len(a) > 2 else eval('dict(%s)' % (a[1] if len(a) > 1 else ''))))
        o = '/tmp/sandbank-test/crab-look.png'; on(Image.open(shot(o))).save(o)
    elif kind in ANIMS:                                   # a finished sheet
        fn, n, fps, loop, frm = ANIMS[kind]; cols = 6; s = stage(W, H); s.cycles.samples = int(E('SPP', 24)); P = Pinch(); ims = []
        for i, p in enumerate(frames(kind)):
            f = f'{TMP}/{kind}-{i:02}.png'
            if not (os.path.exists(f) and os.path.getmtime(f) > os.path.getmtime(__file__)): P.pose(**p); shot(f)
            im = Image.open(f).convert('RGBA'); ims.append(im); al = np.array(im)[..., 3]
            if al[0].max() > 20 or al[:, 0].max() > 20 or al[:, -1].max() > 20: print(f'CUT OFF {kind} {i}', flush=True)
        im = sheet(ims, cols); im.save(os.path.join(ROOT, OUT, kind + '.webp'), quality=86, alpha_quality=95, method=6); note(anims={kind: dict(file=kind + '.webp', frames=n, cols=cols, fps=fps, loop=loop, **({'from': frm} if frm else {}))})
    elif kind == 'big':                                   # portrait
        w = 1000 if FINAL else int(E('WPX', 420)); h = w * 22 // 25; s = stage(w, h, 4.35, foot_px=3 * w / 360); s.cycles.samples = int(E('SPP', 72 if FINAL else 12)); s.cycles.max_bounces = 8; P = Pinch(); P.pose(**HERO); bpy.context.view_layer.update(); droplets(P); coin(P)
        if FINAL: im = Image.open(shot(f'{TMP}/big.png')); im.save(os.path.join(ROOT, OUT, 'big.webp'), quality=90, alpha_quality=95, method=6); note(big=dict(file='big.webp', w=w, h=h))
        else: on(Image.open(shot(f'{TMP}/big.png'))).save('/tmp/sandbank-test/crab-big.png')
    elif kind == 'claw':                                  # the big claw reaching in from above, open and shut
        k = 1 if FINAL else .4; w, h = int(440 * k), int(1200 * k); s = stage(w, h, 1.3, floor=False); s.cycles.samples = int(E('SPP', 72 if FINAL else 12)); P = Pinch(); P.pose(); e = P.claws['big']; keep = {*e['parts'], *e['cuff'], e['arm'].o}
        for o in bpy.context.scene.objects:
            if o.type == 'MESH' and o not in keep: o.hide_render = True
        from bpy_extras.object_utils import world_to_camera_view as wv
        C = M((0, 0, 1.46), (0, math.pi - .04, 0)); ims = []; e['parts'][0].matrix_world = C; u = Matrix.Scale(1.25, 4); e['cuff'][0].matrix_world = C @ M((0, 0, -.16)) @ u; e['cuff'][1].matrix_world = C @ M((0, 0, -.07)) @ u @ M((-.05, -.176, 0), (math.pi / 2, 0, 0)) @ u
        e['arm'].o.hide_render = True
        rope = Tube('arm', [(0, .17), (.05, .165), (.16, .215), (.33, .19), (.40, .15), (.47, .20), (.70, .225), (.84, .19), (.89, .155), (.95, .20), (1, .21)], [(0, CORAL), (.34, CORAL), (.40, DEEP), (.46, CORAL), (.84, CORAL), (.89, DEEP), (.94, CORAL), (1, CORAL)], P.skin, n=160, seg=48); rope.set([C @ Vector(q) for q in spline([(0, 0, -.06), (-.01, 0, -.6), (.035, .0, -1.15), (.0, 0, -1.9), (0, 0, -2.9)], 160)], raw=True)
        for name, op in (('open', .62), ('shut', -.02)):
            e['parts'][1].matrix_world = C @ M(e['hinge'], (0, -op, 0)); ims.append(Image.open(shot(f'{TMP}/claw-{name}.png')).convert('RGBA'))
            if FINAL: ims[-1].save(os.path.join(ROOT, OUT, f'claw-{name}.webp'), quality=90, alpha_quality=95, method=6)
        t = wv(s, s.camera, C @ Vector((.03, 0, 1.28))); tip = [round(t.x * w), round((1 - t.y) * h)]; print('tip', tip)
        if FINAL: note(claw=dict(open='claw-open.webp', shut='claw-shut.webp', w=w, h=h, tip=tip))
        else: on(sheet(ims, 2)).save('/tmp/sandbank-test/crab-claw.png')
    elif kind == 'some':                                  # some worry:20 pinch:10 ...  (a few frames side by side)
        w = int(E('WPX', 300)); s = stage(w, w * H // W); s.cycles.samples = int(E('SPP', 8)); P = Pinch(); ims = []
        for q in a[1:]: n, f = q.split(':'); P.pose(**(frames(n)[int(f)])); ims.append(Image.open(shot(f'{TMP}/some.png')).convert('RGBA'))
        on(sheet(ims, 4)).save('/tmp/sandbank-test/crab-some.png')
    elif kind == 'strip':                                 # strip cheer 2  (every 2nd frame)
        s = stage(180, 160); s.cycles.samples = 8; P = Pinch(); fs = frames(a[1])[::int(a[2]) if len(a) > 2 else 1]; ims = []
        for p in fs: P.pose(**p); ims.append(Image.open(shot(f'{TMP}/strip.png')).convert('RGBA'))
        on(sheet(ims, 6)).save(f'/tmp/sandbank-test/crab-{a[1]}.png')
