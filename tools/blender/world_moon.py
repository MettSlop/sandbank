"""Moon backdrop -> assets/worlds/moon.webp (2048x2048).
Pinch's furthest branch: a bank safe on gold foil legs, a landing pad for the vault, a deck chair, a blue planet.
  tools/blender/run.sh tools/blender/world_moon.py                      whole picture, small
  CROP=.0,.3,.25,.55 tools/blender/run.sh tools/blender/world_moon.py   full-size detail of one area (fractions, from the top left)
  FINAL=1 tools/blender/run.sh tools/blender/world_moon.py              the real thing
Add 'grade' to redo only the sky and the colours on the last render of that kind, 'planet' to render the planet again.
Screen positions are fractions of the picture, from the top left: at(x, y) gives the spot on the ground seen there."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import numpy as np
from PIL import ImageFilter

SIZE, LENS, EYE, HORIZON = 2048, 45, 2.5, .46
F = LENS / 36
SUN = Vector((.86, -.34, .36)).normalized()
PLANET = (.605, .118, .092)                      # centre x, y and radius on screen
CROP = [float(v) for v in os.environ['CROP'].split(',')] if os.environ.get('CROP') and not FINAL else None
rng = np.random.default_rng(7)

def at(sx, sy): d = F * EYE / (sy - HORIZON); return np.array([(sx - .5) * d / F, d])

# ---------------------------------------------------------------- noise
def perlin(x, y, seed=0):
    """Gradient noise, about -1..1, for arrays."""
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64); u, v = x - xi, y - yi
    def g(i, j, a, b):
        n = ((i * 374761393 + j * 668265263 + seed * 982451653) & 0xffffffff); n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; n ^= n >> 16
        t = (n & 0xffff) * (math.tau / 65536); return np.cos(t) * a + np.sin(t) * b
    f = lambda t: t * t * t * (t * (t * 6 - 15) + 10); a, b = f(u), f(v)
    return 1.5 * ((g(xi, yi, u, v) * (1 - a) + g(xi + 1, yi, u - 1, v) * a) * (1 - b) + (g(xi, yi + 1, u, v - 1) * (1 - a) + g(xi + 1, yi + 1, u - 1, v - 1) * a) * b)

def fbm(x, y, oct=5, seed=0, gain=.5, ridge=False):
    s, a, k = 0, 1, 1
    for o in range(oct):
        n = perlin(x * k + o * 17.3, y * k - o * 9.1, seed + o); s = s + a * ((1 - 2 * np.abs(n)) if ridge else n); a *= gain; k *= 2.03
    return s

def blur(a, r):
    """Three box blurs: close enough to a gaussian of sigma r, for float pictures (h, w[, c])."""
    n = max(1, int(round(r)))
    for ax in (0, 1):
        for _ in range(3):
            p = [(0, 0)] * a.ndim; p[ax] = (n + 1, n); c = np.cumsum(np.pad(a, p, mode='edge'), axis=ax, dtype=np.float64)
            k = 2 * n + 1; hi = np.take(c, range(k, c.shape[ax]), axis=ax); lo = np.take(c, range(0, c.shape[ax] - k), axis=ax); a = (hi - lo) / k
    return a

smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))

# ---------------------------------------------------------------- the ground
PAD, PAD_R, PAD_Z = np.array([0, 9.2]), 2.2, .17
LANDER, LANDER_YAW, LANDER_S = np.array([-3.5, 12.2]), math.radians(30), 1.06
CHAIR, CHAIR_YAW = np.array([3.72, 11.3]), math.radians(-10)
PARASOL = np.array([4.15, 12.6])
CASTLE = np.array([2.62, 10.35])

def feet():
    for k in range(4):
        a = LANDER_YAW + math.pi / 4 + k * math.pi / 2; yield LANDER + np.array([math.cos(a), math.sin(a)]) * 1.5 * LANDER_S

CRATERS = [(*at(.785, .622), 1.9, .62), (*at(.325, .600), 2.3, .75), (*at(.60, .535), 6.5, .9), (*at(.03, .60), 2.0, .5), (*at(.10, .885), .62, .22), (*at(.93, .885), .74, .25),
           (*at(.965, .575), 3.2, .95), (*at(.20, .525), 6, 1.2), (*at(.44, .625), .8, .16), (*at(.235, .955), .26, .07), (*at(.71, .955), .2, .05), (*at(.62, .61), .5, .1), (21, 66, 3.4, .8), (31, 74, 2.0, .5), (-14, 70, 1.7, .6), (-22, 72, 3.0, 1.0), (9, 88, 4, .8)]
for _ in range(150):
    d = 5.5 * math.exp(rng.random() * 2.9); x = (rng.random() - .5) * 1.1 * d / F; r = min(.05 * (1 - rng.random()) ** -.75, .8) * (1 + d / 30)
    if all(np.hypot(x - p[0], d - p[1]) > q + r * 1.3 for p, q in ((PAD, 2.5), (LANDER, 2.2), (CHAIR, 1.3), (PARASOL, .5), (CASTLE, .9))): CRATERS.append((x, d, r, r * .2))

HILLS = [(-19, 78, 12, 8.2), (-35, 95, 13, 10.5), (-7, 120, 15, 5.2), (11, 130, 20, 6.2), (27, 84, 16, 9.0), (43, 100, 18, 12.5), (14, 74, 11, 3.2), (-52, 120, 16, 12)]

def ground(x, y, fine=True):
    x, y = np.asarray(x, np.float32), np.asarray(y, np.float32)
    far = lambda p, a, b: smooth(a, b, np.hypot(x - p[0], y - p[1]))
    calm = far(PAD, 2.3, 4.6) * (.3 + .7 * far(LANDER, 1.5, 3.5)) * (.35 + .65 * far(CHAIR, .9, 2.6))
    z = calm * (.30 * fbm(x / 9, y / 9, 2, 1) + .11 * fbm(x / 2.6, y / 2.6, 2, 5)) + .022 * (.35 + .65 * calm) * fbm(x / .8, y / .8, 2, 9)
    if fine:
        near = 1 - smooth(14, 40, y)
        z += near * (.0075 * fbm(x / .19, y / .19, 3, 21) + .006 * np.maximum(0, fbm(x / .11, y / .11, 2, 31) - .35))
    wob = 1 + .07 * fbm(x / 1.1, y / 1.1, 3, 40)
    for cx, cy, r, dep in CRATERS:
        if x.ndim == 2:                                                # a fan-shaped grid: only touch the part near this crater
            i0, i1 = np.searchsorted(y[:, 0], (cy - 3.2 * r, cy + 3.2 * r))
            if i1 - i0 < 2: continue
            s_ = x[0] / y[0, 0]; a = np.array([(cx + e * 3.2 * r) / max(d, 1e-3) for e in (-1, 1) for d in (y[i0, 0], y[i1 - 1, 0])]); j0, j1 = np.searchsorted(s_, (a.min(), a.max())); sl = np.s_[i0:i1, j0:j1]
            if j1 - j0 < 2: continue
        else: sl = ...
        t = np.hypot(x[sl] - cx, y[sl] - cy) / r * (1 + (wob[sl] - 1) * 1.0 + .05 * np.sin(3 * np.arctan2(y[sl] - cy, x[sl] - cx) + cx))
        bowl = -dep * (1 - np.clip(t, 0, 1) ** 2.4); rim = .30 * dep * np.where(t < 1, np.exp(-((t - 1) / .16) ** 2), np.exp(-(t - 1) * 2.6))
        z[sl] += bowl + rim * (1 - smooth(2.2, 3.2, t)) if z.ndim else bowl + rim
    hz = 0
    for cx, cy, r, h in HILLS:
        hz = hz + (h * np.exp(-1.1 * (np.hypot(x - cx, (y - cy) * .8) / r) ** 2)) ** 3
    if np.max(y) > 35: z = z + np.cbrt(hz) * (1 + .07 * fbm(x / 13, y / 13, 3, 60, .35)) + smooth(30, 60, y) * .22 * fbm(x / 9, y / 9, 2, 70)
    # dust piled up against the pad and the feet
    r = np.hypot(x - PAD[0], y - PAD[1]); a = np.arctan2(y - PAD[1], x - PAD[0])
    drift = .5 + .5 * np.sin(a * 2 + 2.2) + .6 * fbm(x / .7, y / .7, 3, 80)
    z = z + np.exp(-((r - PAD_R - .06) / .20) ** 2) * (.05 + .085 * np.clip(drift, 0, 1.4)) - .25 * (1 - smooth(PAD_R - .3, PAD_R - .1, r))
    for p in feet(): r = np.hypot(x - p[0], y - p[1]); z = z + .055 * np.exp(-((r - .36) / .09) ** 2) - .03 * np.exp(-(r / .3) ** 4)
    return z

def spot(p, up=0): return Vector((p[0], p[1], float(ground(np.array([p[0]]), np.array([p[1]]), False)[0]) + up))

def walk(pts, step=.47):
    """A smooth path through screen points, as evenly spaced (x, y, direction)."""
    p = np.array([at(*q) for q in pts]); p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); o = []
    for i in range(1, len(p) - 2):
        t = np.linspace(0, 1, 60, endpoint=False)[:, None]; a, b, c, d = p[i - 1:i + 3]
        o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    o = np.vstack(o); s = np.r_[0, np.cumsum(np.hypot(*np.diff(o, axis=0).T))]; q = np.arange(0, s[-1], step)
    x, y = np.interp(q, s, o[:, 0]), np.interp(q, s, o[:, 1]); return list(zip(x, y, np.arctan2(np.gradient(y), np.gradient(x))))

WALKS = [walk([(.19, .757), (.163, .80), (.17, .86), (.25, .925), (.38, .962), (.55, .965), (.70, .935), (.82, .875), (.885, .81), (.90, .765)]),
         walk([(.90, .735), (.965, .70), (.93, .655), (.86, .642), (.775, .665), (.70, .655), (.655, .60)], .50),
         walk([(.10, .78), (.05, .83), (-.03, .87)])]

def steps():
    """Where each pointed crab toe went in: x, y, direction, length, width."""
    for w in WALKS:
        for i, (x, y, a) in enumerate(w):
            for side in (-1, 1):
                for k in range(4):
                    along = (k - 1.5) * .094 + rng.normal(0, .008) + (i % 2) * .02 * side; out = .18 + .07 * (1 - abs(k - 1.5) / 1.5) + rng.normal(0, .008)
                    yield (x + math.cos(a) * along - math.sin(a) * out * side, y + math.sin(a) * along + math.cos(a) * out * side,
                           a + side * (math.pi / 2 + (1.5 - k) * .38), rng.uniform(.050, .064), rng.uniform(.019, .024))

def dust_material():
    m = bpy.data.materials.new('dust'); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']
    b.inputs['Roughness'].default_value = 1; b.inputs['Specular IOR Level'].default_value = .12; b.inputs['Sheen Weight'].default_value = .12; b.inputs['Sheen Roughness'].default_value = .6
    g = n.new('ShaderNodeNewGeometry'); at_ = n.new('ShaderNodeAttribute'); at_.attribute_name = 'tone'
    big = n.new('ShaderNodeTexNoise'); big.inputs['Scale'].default_value = .55; big.inputs['Detail'].default_value = 7; l.new(g.outputs['Position'], big.inputs['Vector'])
    add = n.new('ShaderNodeMath'); add.operation = 'MULTIPLY_ADD'; l.new(big.outputs[0], add.inputs[0]); add.inputs[1].default_value = .55; l.new(at_.outputs['Fac'], add.inputs[2])
    r = n.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position, e[0].color = .35, lin('#6F6878'); e[1].position, e[1].color = 1.1, lin('#D9D0CB')
    x = e.new(.76); x.color = lin('#A9A1A8'); l.new(add.outputs[0], r.inputs[0]); l.new(r.outputs[0], b.inputs['Base Color'])
    prev = None
    for scale, dist, strength in ((34, .012, .55), (150, .004, .75)):
        t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = 4; l.new(g.outputs['Position'], t.inputs['Vector'])
        u = n.new('ShaderNodeBump'); u.inputs['Distance'].default_value = dist; u.inputs['Strength'].default_value = strength; l.new(t.outputs[0], u.inputs['Height'])
        if prev: l.new(prev.outputs[0], u.inputs['Normal'])
        prev = u
    l.new(prev.outputs[0], b.inputs['Normal']); return m

def terrain(m):
    q = 1 if FINAL or CROP else 2.2                                     # one vertex per ~1.4 final pixels
    d, D = 4.6, []
    while d < 260: D.append(d); d += min(1.5 * q * d * d / (F * EYE * SIZE), .0030 * q * d)
    D = np.array(D); S = np.linspace(-.60, .62, int(1900 / q))
    if CROP:                                                            # details only need the ground around them
        S = S[(S > (CROP[0] - .58) / F) & (S < (CROP[2] - .36) / F)]; far = CROP[1] < HORIZON + .05; D = D[(D > F * EYE / max(.02, CROP[3] + .06 - HORIZON)) & (far | (D < F * EYE / max(.01, CROP[1] - .07 - HORIZON)))]
    X = D[:, None] * S; Y = np.repeat(D[:, None], len(S), 1); Z = ground(X, Y)
    pit, lip = np.zeros_like(Z), np.zeros_like(Z)
    for px, py, a, L, W in steps():
        i0, i1 = np.searchsorted(D, (py - .15, py + .15)); j0, j1 = np.searchsorted(S, ((px - .15) / py, (px + .15) / py))
        if i1 <= i0 or j1 <= j0: continue
        x, y = X[i0:i1, j0:j1] - px, Y[i0:i1, j0:j1] - py; u, v = x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)
        t = np.sqrt((u / L) ** 2 + (v / (W * (1.25 - .75 * np.clip(u / L, -1, 1)))) ** 2)   # teardrop
        c = np.s_[i0:i1, j0:j1]; pit[c] = np.maximum(pit[c], np.exp(-t ** 2.5 * .7)); lip[c] = np.maximum(lip[c], np.exp(-((t - 1.75) / .5) ** 2))
    Z += .011 * lip * (1 - pit) - .040 * pit; k = 9 / q; tone = (Z - blur(Z, k)) / (D[:, None] * .0036 * k); tone = .42 + np.clip(tone, -1, 1) * .55
    # the landing blew the fine grey dust away in streaks
    a = np.arctan2(Y - LANDER[1], X - LANDER[0]); r = np.hypot(X - LANDER[0], Y - LANDER[1]); tone += .16 * np.exp(-(r / 3.2) ** 2) * (.4 + perlin(a * 9, r * .25, 90))
    tone -= .05 * smooth(40, 120, Y)
    h, w = X.shape; v = np.stack([X, Y, Z], -1).reshape(-1, 3).astype(np.float32); i = np.arange(h * w, dtype=np.int32).reshape(h, w)
    f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); me = bpy.data.meshes.new('ground')
    me.vertices.add(len(v)); me.vertices.foreach_set('co', v.ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel())
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, 4, dtype=np.int32)); me.update(calc_edges=True)
    me.attributes.new('tone', 'FLOAT', 'POINT').data.foreach_set('value', tone.ravel().astype(np.float32))
    o = bpy.data.objects.new('ground', me); bpy.context.collection.objects.link(o); return put(o, m)

# ---------------------------------------------------------------- building blocks
class group:
    """Everything made inside gets parented to one empty."""
    def __init__(s, loc=(0, 0, 0), rot=(0, 0, 0), scale=1): s.a = (loc, rot, scale)
    def __enter__(s): s.old = set(bpy.data.objects)
    def __exit__(s, *_):
        e = bpy.data.objects.new('group', None); bpy.context.collection.objects.link(e); e.location, e.rotation_euler = s.a[0], s.a[1]; e.scale = (s.a[2],) * 3
        for o in set(bpy.data.objects) - s.old - {e}:
            if not o.parent: o.parent = e

def mesh(v, f, m=None, smooth=True):
    me = bpy.data.meshes.new('m'); me.from_pydata([tuple(p) for p in v], [], f); me.validate(); o = bpy.data.objects.new('m', me); bpy.context.collection.objects.link(o)
    return put(o, m, smooth) if m else o

def rod(pts, r, m, res=6, cyclic=False, smooth=False):
    c = bpy.data.curves.new('rod', 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = res; c.use_fill_caps = True
    s = c.splines.new('BEZIER' if smooth else 'POLY'); P = s.bezier_points if smooth else s.points; P.add(len(pts) - 1)
    for p, q in zip(P, pts):
        if smooth: p.co = q; p.handle_left_type = p.handle_right_type = 'AUTO'
        else: p.co = (*q, 1)
    s.use_cyclic_u = cyclic; s.resolution_u = 16; o = bpy.data.objects.new('rod', c); bpy.context.collection.objects.link(o); c.materials.append(m); return o

def ball(loc, r, m, scale=(1, 1, 1)):
    o = lathe([(max(1e-4, r * math.sin(t)), -r * math.cos(t)) for t in np.linspace(0, math.pi, 17)], loc, m, 32); o.scale = scale; return o

def turn(o, *rot): o.rotation_euler = rot; return o
OUT = (math.pi / 2, 0, 0)                                               # lathe axis points at -y, out of a front face

def dusty(m, amount=.6, scale=2.5):
    """Moon dust settled on whatever faces up."""
    n, l = m.node_tree.nodes, m.node_tree.links; out = next(x for x in n if x.type == 'OUTPUT_MATERIAL'); src = out.inputs[0].links[0].from_socket
    g, s = n.new('ShaderNodeNewGeometry'), n.new('ShaderNodeSeparateXYZ'); l.new(g.outputs['Normal'], s.inputs[0])
    t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = 9; t.inputs['Roughness'].default_value = .62; l.new(g.outputs['Position'], t.inputs['Vector'])
    a = n.new('ShaderNodeMapRange'); a.inputs[1].default_value, a.inputs[2].default_value, a.inputs[3].default_value, a.inputs[4].default_value = .66 - amount * .35, .80 - amount * .25, 0, .95; l.new(t.outputs[0], a.inputs[0])
    u = n.new('ShaderNodeMapRange'); u.inputs[1].default_value, u.inputs[2].default_value = .25, .8; l.new(s.outputs[2], u.inputs[0])
    k = n.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; l.new(a.outputs[0], k.inputs[0]); l.new(u.outputs[0], k.inputs[1])
    d = n.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value = lin('#A69EA4'); x = n.new('ShaderNodeMixShader')
    l.new(k.outputs[0], x.inputs[0]); l.new(src, x.inputs[1]); l.new(d.outputs[0], x.inputs[2]); l.new(x.outputs[0], out.inputs[0]); return m

def foil_tube(a, b, r, m, rings=14, seg=9, r1=None):
    """Crinkled gold foil wrapped round a strut: flat facets with random dents."""
    a, b = Vector(a), Vector(b); d = (b - a); q = d.to_track_quat('Z', 'Y'); v, f = [], []; r1 = r1 or r
    for i in range(rings + 1):
        for k in range(seg):
            t = (i + rng.uniform(-.35, .35) * (0 < i < rings)) / rings; w = (k + .5 * (i % 2) + rng.uniform(-.25, .25)) / seg * math.tau; R = (r + (r1 - r) * t) * rng.uniform(.84, 1.13)
            v.append(a + q @ Vector((R * math.cos(w), R * math.sin(w), t * d.length)))
    for i in range(rings):
        for k in range(seg): p, n = i * seg + k, i * seg + (k + 1) % seg; f += [(p, n, n + seg), (p, n + seg, p + seg)] if rng.random() < .5 else [(p, n, p + seg), (n, n + seg, p + seg)]
    return mesh(v, f, m, False)

def foil_drum(R, z0, z1, m, sides=8, seg=150, rings=17):
    v, f = [], []; c = math.pi / sides
    for i in range(rings + 1):
        for k in range(seg):
            t = i / rings; a = (k + rng.uniform(-.38, .38)) / seg * math.tau; z = z0 + (z1 - z0) * (t + rng.uniform(-.38, .38) / rings * (0 < i < rings))
            r = R * math.cos(c) / math.cos(((a + c) % (2 * c)) - c); r = min(r, R * .975) - .07 * abs(2 * t - 1) ** 6 + .020 * float(fbm(a * 5, z * 6, 2, 3, .6, True)) + rng.uniform(-.011, .011)
            v.append((r * math.cos(a), r * math.sin(a), z))
    for i in range(rings):
        for k in range(seg): p, n = i * seg + k, i * seg + (k + 1) % seg; f += [(p, n, n + seg), (p, n + seg, p + seg)] if rng.random() < .5 else [(p, n, p + seg), (n, n + seg, p + seg)]
    return mesh(v, f, m, False)

def wedge(r0, r1, a0, a1, z0, z1, m, bevel=.012):
    n = max(2, int((a1 - a0) / .04)); A = np.linspace(a0, a1, n + 1); ring = [(r1 * math.cos(a), r1 * math.sin(a)) for a in A] + [(r0 * math.cos(a), r0 * math.sin(a)) for a in A[::-1]]; N = len(ring)
    o = mesh([(x, y, z0) for x, y in ring] + [(x, y, z1) for x, y in ring], [tuple(range(N, 2 * N))] + [(i, (i + 1) % N, N + (i + 1) % N, N + i) for i in range(N)], m)
    b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 3; b.limit_method = 'ANGLE'; b.harden_normals = True; return o

# ---------------------------------------------------------------- things
def landing_pad():
    br = dusty(brass(), .25); cream = [dusty(mat('padcream%d' % i, c, .42, coat=.35, bump=.12, bump_scale=9, vary=.06), .52) for i, c in enumerate(('#EBDDC0', '#DCCBAA'))]
    teal, coral, dark = dusty(mat('padteal', '#1B6672', .4, coat=.4, vary=.12), .5), dusty(mat('padcoral', '#DE5A42', .45, coat=.3, vary=.1), .42), mat('groove', '#3A3340', .9)
    bulb = mat('bulb', '#FFAE48', .3, emit=6); R = PAD_R
    with group((PAD[0], PAD[1], 0)):
        lathe([(.001, PAD_Z - .03), (R - .04, PAD_Z - .03), (R - .04, -.2)], m=dark)
        lathe([(R - .05, PAD_Z - .05), (R + .005, PAD_Z - .05), (R + .03, PAD_Z - .07), (R + .03, -.02), (R + .06, -.05), (R + .06, -.3)], m=cream[1], seg=160)
        lathe([(R + .02, PAD_Z - .075), (R + .045, PAD_Z - .085), (R + .045, PAD_Z - .105), (R + .02, PAD_Z - .115)], m=br, seg=160)
        z = PAD_Z
        lathe([(.001, z), (.40 * R, z), (.405 * R, z - .012), (.405 * R, z - .1)], m=cream[0]); 
        for r, w in ((.425, .018), (.815, .014)): lathe([((r - w) * R, z - .03), ((r - w) * R, z + .004), ((r - w * .6) * R, z + .009), ((r + w * .6) * R, z + .009), ((r + w) * R, z + .004), ((r + w) * R, z - .03)], m=br, seg=160)
        N = 24
        for k in range(N):
            a, g = k / N * math.tau, .006
            wedge(.45 * R, .795 * R, a + g, a + math.tau / N - g, z - .1, z, teal if k % 2 else cream[0])
            for j in (0, 1): wedge(.835 * R, .995 * R, a + g * .6 + j * math.pi / N, a + (j + 1) * math.pi / N - g * .6, z - .1, z, coral if (k % 2 == 0 and j == 0) else cream[j], .014)
        for k in range(12):
            a = (k + .125) / 12 * math.tau + math.pi / 48; p = (math.cos(a) * .915 * R, math.sin(a) * .915 * R)
            lathe([(.085, z - .01), (.085, z + .018), (.07, z + .032), (.055, z + .034), (.055, z)], (*p, 0), br, 32); ball((*p, z + .03), .052, bulb)

def lamplight():
    """A lit porthole: pale in the middle, deep orange at the rim."""
    m = bpy.data.materials.new('lamplight'); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']; b.inputs['Base Color'].default_value = lin('#5A2A10'); b.inputs['Roughness'].default_value = .15
    v = n.new('ShaderNodeVectorMath'); v.operation = 'LENGTH'; l.new(n.new('ShaderNodeTexCoord').outputs['Object'], v.inputs[0]); r = n.new('ShaderNodeValToRGB'); e = r.color_ramp.elements
    e[0].position, e[0].color = .01, lin('#FFC766'); e[1].position, e[1].color = .10, lin('#8A2C04'); x = e.new(.055); x.color = lin('#F5820F'); l.new(v.outputs['Value'], r.inputs[0]); l.new(r.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 2.6; return m

def lander():
    foil = mat('foil', '#F2AE3A', .17, 1, bump=.25, bump_scale=30); br, cream = brass(), enamel('#F6E8CC'); teal = mat('safe', '#17707C', .28, coat=1, bump=.05, bump_scale=7, vary=.07)
    dark, steel, coral = mat('dark', '#2B2138', .5), mat('nozzle', '#7A5A48', .32, 1, vary=.25), mat('coral', '#E8472C', .35, coat=.6); warm = lamplight()
    inner = mat('inner', '#C98A4A', .7)
    with group(spot(LANDER, -.02), (0, 0, LANDER_YAW), LANDER_S):
        foil_drum(1.02, .92, 1.50, foil)
        lathe([(.3, .93), (.95, .95)], m=foil, seg=40); lathe([(.001, 1.47), (1.0, 1.49)], m=br, seg=40)
        lathe([(.20, .96), (.19, .86), (.25, .72), (.36, .54), (.43, .42), (.41, .42), (.33, .56), (.20, .76), (.001, .8)], m=steel)
        for z, r in ((.72, .262), (.56, .357)): lathe([(r, z - .018), (r + .018, z), (r, z + .018)], m=br)
        # legs
        for k in range(4):
            a = math.pi / 4 + k * math.pi / 2; c, s = math.cos(a), math.sin(a); P = lambda r, z, o=0: (r * c - o * s, r * s + o * c, z)
            foil_tube(P(.90, 1.36), P(1.24, .62), .075, foil, 12); foil_tube(P(1.22, .66), P(1.27, .55), .10, foil, 3, 10); rod([P(1.20, .70), P(1.49, .10)], .042, br)
            for o in (-.42, .42): foil_tube(P(.86, 1.0, o), P(1.33, .40), .040, foil, 12, 7)
            ball(P(1.33, .41), .075, br); ball(P(1.49, .12), .07, br)
            lathe([(.001, .05), (.10, .07), (.24, .055), (.31, .10), (.33, .10), (.33, .07), (.27, 0), (.001, -.01)], P(1.5, 0), dusty(enamel('#EFE0C4'), .5), 48)
        # deck and safe
        lathe([(.001, 1.50), (1.02, 1.50), (1.05, 1.515), (1.05, 1.555), (1.02, 1.57), (.001, 1.57)], m=cream); lathe([(1.045, 1.52), (1.065, 1.535), (1.045, 1.55)], m=br)
        W, D, H, Z = 1.62, 1.36, 1.56, 2.37
        b = box((W, D, H), (0, 0, Z), .11, teal, seg=6); cut = box((1.28, 1.2, 1.22), (0, -.25, Z), 0); cut.hide_render = cut.hide_viewport = True
        q = b.modifiers.new('cut', 'BOOLEAN'); q.object = cut; q.solver = 'EXACT'
        inside = [((.02, 1.1, 1.22), (-.63, -.05, Z)), ((.02, 1.1, 1.22), (.63, -.05, Z)), ((1.28, .02, 1.22), (0, .33, Z)), ((1.28, 1.1, .02), (0, -.05, Z + .6)), ((1.28, 1.1, .02), (0, -.05, Z - .6)), ((1.26, .8, .03), (0, .0, Z + .02))]
        for s, p in inside: box(s, p, 0, inner)
        for x, c, h in ((-.47, '#FFC21A', .2), (-.25, '#F2644B', .27), (-.02, '#2FB6A8', .17)):
            for zz in (Z + .035, Z - .59): lathe([(.001, 0), (.075, 0), (.08, .02), (.08, h), (.055, h + .04)], (x, -.25, zz), mat('jar' + c, c, .25, coat=1, emit=.2), 24); lathe([(.06, h + .035), (.065, h + .04), (.065, h + .085), (.055, h + .095), (.001, h + .095)], (x, -.25, zz), br, 24)
        l = light('POINT', (.1, -.1, Z + .35), energy=42, color='#FFAE57', size=.12); l = light('POINT', (.1, -.15, Z - .25), energy=26, color='#FFAE57', size=.12)
        y = -D / 2
        for x0, z0, x1, z1 in ((-.66, .63, .66, .63), (-.66, -.63, .66, -.63), (-.66, -.63, -.66, .63), (.66, -.63, .66, .63)): box((abs(x1 - x0) + .06, .05, abs(z1 - z0) + .06), ((x0 + x1) / 2, y - .005, Z + (z0 + z1) / 2), .015, br)
        for sx in (-1, 1):
            for sz in (-1, 1):
                for yy in (-1, 1): box((.20, .20, .20), (sx * (W / 2 - .085), yy * (D / 2 - .085), Z + sz * (H / 2 - .085)), .085, br, seg=6)
        for sx in (-1, 1):                                              # side plates with rivets
            box((.03, D - .46, H - .46), (sx * W / 2, 0, Z), .012, teal)
            for i in range(5):
                for e in (-1, 1): ball((sx * (W / 2 + .004), (i - 2) * .22, Z + e * (H / 2 - .12)), .024, br); ball((sx * (W / 2 + .004), e * (D / 2 - .12), Z + (i - 2) * .25), .024, br)
        t = lathe([(.001, .05), (.2, .05), (.24, .03), (.25, 0)], (-W / 2 - .01, 0, Z), br); t.rotation_euler = (0, -math.pi / 2, 0)
        t = lathe([(.17, .055), (.175, .07), (.19, .07), (.195, .05)], (-W / 2 - .01, 0, Z), cream); t.rotation_euler = (0, -math.pi / 2, 0)
        # door, ajar
        hx = .64
        with group((hx, y - .03, Z), (0, 0, math.radians(24))):
            box((1.24, .10, 1.20), (-.62, -.03, 0), .035, cream, seg=5); box((1.12, .14, 1.08), (-.62, .05, 0), .02, br)
            box((1.0, .05, .96), (-.62, -.085, 0), .024, cream, seg=5)
            rod([(-.62 + sx * .435, -.112, sz * .415) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))], .011, br, cyclic=True)
            for zz in (-.36, 0, .36): turn(lathe([(.001, 0), (.04, 0), (.04, .13), (.03, .16), (.001, .16)], (-1.17, .06, zz), br, 24), 0, -math.pi / 2, 0)
            for zz in (-.42, .42): lathe([(.001, -.13), (.035, -.13), (.05, -.11), (.05, .11), (.035, .13), (.001, .13)], (.035, -.05, zz), br, 32); box((.2, .02, .16), (-.07, -.088, zz), .008, br)
            wheel, dial = (-.62, -.11, -.13), (-.62, -.11, .255)
            turn(lathe([(.001, .07), (.05, .07), (.075, .05), (.08, .02), (.11, .012), (.11, 0)], wheel, br, 48), *OUT)
            for k in range(5):
                a = k / 5 * math.tau + .3; e = (wheel[0] + .225 * math.cos(a), wheel[1] - .06, wheel[2] + .225 * math.sin(a)); rod([(wheel[0], wheel[1] - .05, wheel[2]), e], .016, br); ball((wheel[0] + .25 * math.cos(a), e[1], wheel[2] + .25 * math.sin(a)), .032, coral)
            turn(lathe([(.17 + .016 * math.cos(t), .06 + .016 * math.sin(t)) for t in np.linspace(0, math.tau, 13)], wheel, br), *OUT)
            turn(lathe([(.001, .035), (.105, .035), (.125, .02), (.13, 0)], dial, dark, 48), *OUT); turn(lathe([(.001, .075), (.05, .075), (.06, .065), (.065, .03)], dial, br, 24), *OUT); turn(lathe([(.122, .0), (.122, .03), (.14, .03), (.148, 0)], dial, br, 48), *OUT)
            for k in range(20): a = k / 20 * math.tau; box((.005, .004, .022), (dial[0] + .09 * math.sin(a), dial[1] - .036, dial[2] + .09 * math.cos(a)), 0, cream, (0, a, 0))
        # a drum with a lit window under a brass desk bell
        T = Z + H / 2
        lathe([(.60, T - .01), (.60, T + .03), (.56, T + .05)], m=br); lathe([(.54, T), (.54, T + .36), (.50, T + .40)], m=cream); lathe([(.545, T + .30), (.555, T + .31), (.555, T + .335), (.545, T + .345)], m=coral)
        for a in (-.62, .0, .62, math.pi):
            with group((0, 0, 0), (0, 0, a)): turn(lathe([(.001, .0), (.10, .0)], (0, -.55, T + .175), warm, 32), *OUT); turn(lathe([(.095 + .022 * math.cos(t), .004 + .022 * math.sin(t)) for t in np.linspace(0, math.tau, 13)], (0, -.55, T + .175), br, 40), *OUT)
        lathe([(.62, T + .385), (.64, T + .40), (.62, T + .425)] + [(.57 * math.cos(t), T + .43 + .40 * math.sin(t)) for t in np.linspace(0, 1.48, 18)] + [(.05, T + .83), (.05, T + .87), (.085, T + .88), (.085, T + .91), (.05, T + .935), (.001, T + .94)], m=br)
        # aerials
        rod([(.66, .45, T - .05), (.66, .45, T + .95)], .014, br); ball((.66, .45, T + .98), .05, mat('beacon', '#FF3A1C', .3, emit=1.1)); lathe([(.05, 0), (.05, .07), (.02, .1)], (.66, .45, T - .01), br, 24)
        rod([(-.62, .2, T - .03), (-.62, .2, T + .42)], .026, br); ball((-.62, .2, T + .42), .05, br)
        with group((-.64, .16, T + .48), (math.radians(-52), 0, math.radians(-50))):
            lathe([(r, .55 * r * r) for r in np.linspace(.01, .36, 14)] + [(.375, .078), (.365, .066)] + [(r, .55 * r * r - .018) for r in np.linspace(.35, .01, 10)], m=cream); rod([(0, 0, 0), (0, 0, .25)], .01, br); ball((0, 0, .26), .032, coral)
            for k in range(3): a = k / 3 * math.tau; rod([(.3 * math.cos(a), .3 * math.sin(a), .05), (0, 0, .25)], .006, br)
        # steering jets
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            p = Vector((sx * .80, sy * .56, 1.66)); box((.13, .13, .13), p, .03, cream)
            for d, rot in (((sx, 0, 0), (0, sx * math.pi / 2, 0)), ((0, sy, 0), (-sy * math.pi / 2, 0, 0))): turn(lathe([(.02, 0), (.025, .03), (.05, .1), (.045, .1), (.001, .03)], p + Vector(d) * .06, br, 24), *rot)
        # ladder
        for x in (-.2, .2): rod([(x, -.92, 1.66), (x, -1.03, 1.60), (x * 1.15, -1.50, .0)], .022, br)
        for i in range(7): t = (i + .6) / 7.2; w = .2 * (1 + .15 * t); y0 = -1.03 - .47 * t; rod([(-w, y0, 1.60 - 1.6 * t), (w, y0, 1.60 - 1.6 * t)], .017, br)

def cloth(name, a, b, translucent=.25):
    """Striped canvas: colour from the 'stripe' attribute, light shines through a little."""
    m = mat(name, a, .85, bump=.35, bump_scale=120, sheen=.2); n, l = m.node_tree.nodes, m.node_tree.links; p = n['Principled BSDF']
    t = n.new('ShaderNodeAttribute'); t.attribute_name = 'stripe'; x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs[6].default_value = lin(a); x.inputs[7].default_value = lin(b)
    l.new(t.outputs['Fac'], x.inputs[0]); l.new(x.outputs[2], p.inputs['Base Color']); d = n.new('ShaderNodeBsdfTranslucent'); l.new(x.outputs[2], d.inputs[0])
    s = n.new('ShaderNodeMixShader'); s.inputs[0].default_value = translucent; l.new(p.outputs[0], s.inputs[1]); l.new(d.outputs[0], s.inputs[2]); l.new(s.outputs[0], n['Material Output'].inputs[0]); return m

def fabric(P, stripe, m, thick=.014):
    """P: (rows, cols, 3) points; stripe: one 0/1 per column of faces."""
    h, w = P.shape[:2]; o = mesh(P.reshape(-1, 3), [(i * w + j, i * w + j + 1, i * w + w + j + 1, i * w + w + j) for i in range(h - 1) for j in range(w - 1)], m)
    at_ = o.data.attributes.new('stripe', 'FLOAT', 'FACE'); at_.data.foreach_set('value', np.tile(np.asarray(stripe, np.float32), h - 1)); s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = thick; return o

def deck_chair():
    w, br, c = dusty(wood('#9A6238'), .12), brass(), cloth('sling', '#F7EAD0', '#EE5B42')
    with group(spot(CHAIR, .01), (0, 0, CHAIR_YAW), 1.12):
        def beam(a, b, t=(.055, .038)): a, b = Vector(a), Vector(b); o = box((t[1], t[0], (b - a).length), (a + b) / 2, .012, w); o.rotation_euler = (b - a).to_track_quat('Z', 'Y').to_euler(); return o
        for x in (-.44, .44): beam((x, -.78, -.01), (x, .66, 1.26)); beam((x * .90, -.66, .53), (x * .90, .62, -.01)); beam((x * .97, .44, 1.04), (x * .97, .86, .0), (.04, .028))
        for y, z, k in ((.64, 1.24, .44), (-.64, .52, .44), (.60, .02, .40), (-.74, .03, .44), (.84, .05, .43)): rod([(-k - .03, y, z), (k + .03, y, z)], .021, w)
        for x in (-.47, .47):
            for y, z in ((-.02, .26), (.44, 1.05)): ball((x, y, z), .024, br, (.7, 1, 1))
        t = np.linspace(0, 1, 40); A, B = np.array([.64, 1.265]), np.array([-.64, .545]); C = np.array([.02, .02]); y = (1 - t) ** 2 * A[0] + 2 * t * (1 - t) * C[0] + t * t * B[0]; z = (1 - t) ** 2 * A[1] + 2 * t * (1 - t) * C[1] + t * t * B[1]
        x = np.linspace(-.375, .375, 45); P = np.zeros((40, 45, 3)); P[..., 0] = x * (1 - .05 * np.sin(t * math.pi))[:, None]; P[..., 1] = y[:, None]; P[..., 2] = z[:, None] - .035 * np.sin(t * math.pi)[:, None] * (1 - (x / .375) ** 2) + .004 * fbm(x[None] * 6, t[:, None] * 5, 2, 4)
        fabric(P, [(j // 4) % 2 for j in range(44)], c)
        for (y, z), d in ((A, -.02), (B, -.02)): rod([(-.375, y, z + d), (.375, y, z + d)], .034, mat('hem', '#EE5B42', .85))
        # a small pillow
        u, v = np.meshgrid(np.linspace(-1, 1, 33), np.linspace(-1, 1, 25)); q = .085 * ((1 - u ** 4) * (1 - v ** 4)).clip(0) ** .45 * (1 + .10 * fbm(u * 2.5, v * 2.5, 2, 8)); X = u * .29 * (1 - .07 * (1 - v ** 2)); Y = v * .155 * (1 - .12 * (1 - u ** 2))
        cushion = mat('pillow', '#1E8C98', .8, bump=.25, bump_scale=110, sheen=.3)
        with group((0, .445, 1.165), (math.radians(47), 0, .05)):
            for e in (1, -1): mesh(np.stack([X, Y, e * q], -1).reshape(-1, 3), [(i * 33 + j, i * 33 + j + 1, i * 33 + j + 34, i * 33 + j + 33)[::e] for i in range(24) for j in range(32)], cushion)
            E = [(0, j) for j in range(33)] + [(i, 32) for i in range(1, 25)] + [(24, j) for j in range(31, -1, -1)] + [(i, 0) for i in range(23, 0, -1)]; rod([(X[i, j], Y[i, j], 0) for i, j in E], .009, mat('piping', '#F7EAD0', .7), cyclic=True)

def parasol():
    c, br, w = cloth('shade', '#F7EAD0', '#EE5B42', .35), brass(), mat('pole', '#F3E4C6', .35, coat=.6)
    with group(spot(PARASOL, -.1), (math.radians(5), math.radians(-11), .25)):
        H, R, n, per = 2.75, 1.32, 10, 12; rod([(0, 0, 0), (0, 0, H + .1)], .032, w); lathe([(.034, 1.35), (.048, 1.36), (.048, 1.44), (.034, 1.45)], m=br, seg=32); ball((0, 0, H + .15), .055, br); lathe([(.10, H + .0), (.07, H + .055), (.03, H + .09), (.001, H + .1)], m=br, seg=32)
        r = np.linspace(.03, 1, 30); a = np.linspace(0, math.tau, n * per + 1); g = (a * n / math.tau) % 1; sag = np.sin(g * math.pi)
        rr = r[:, None] * (1 - .045 * sag[None] * r[:, None]); z = H - .60 * r[:, None] ** 1.75 - .05 * sag[None] * np.sin(r[:, None] * math.pi * .9); P = np.stack([rr * R * np.cos(a), rr * R * np.sin(a), z + 0 * rr], -1)
        edge = P[-1]; val = [edge * [1.008, 1.008, 1] - [0, 0, k * (.05 + .10 * 1)] * np.stack([0 * sag, 0 * sag, .45 + .55 * sag], -1) for k in (.33, .66, 1)]; P = np.concatenate([P, np.array(val)])
        fabric(P, [((j // per) % 2) for j in range(n * per)], c, .010)
        for k in range(n): b = k / n * math.tau; rod([(t * R * math.cos(b), t * R * math.sin(b), H - .60 * t ** 1.75 - .018) for t in np.linspace(.05, 1, 12)], .010, br); ball((R * 1.01 * math.cos(b), R * 1.01 * math.sin(b), H - .60), .022, br); rod([(.05 * math.cos(b), .05 * math.sin(b), H - .75), (.55 * R * math.cos(b), .55 * R * math.sin(b), H - .60 * .55 ** 1.75 - .02)], .007, br)

def castle(dust):
    """A sand castle, since it's a beach of sorts."""
    def tower(x, y, z, r, h, teeth=7):
        lathe([(r * 1.12, -.05), (r * 1.06, .1 * h), (r * .96, .8 * h), (r * .93, h * .93), (r, h * .94), (r, h), (.001, h)], (x, y, z), dust, 48)
        for k in range(teeth): a = k / teeth * math.tau; box((r * .30, r * .42, r * .36), (x + r * .83 * math.cos(a), y + r * .83 * math.sin(a), z + h + r * .13), .012, dust, (0, 0, a))
    old = set(bpy.data.meshes)
    with group(spot(CASTLE, .02), (0, 0, .3), 1.0):
        lathe([(.001, .07), (.52, .06), (.66, .02), (.80, -.04)], m=dust, seg=64)
        tower(0, .08, .05, .20, .56); tower(-.33, -.12, .04, .145, .34, 6); tower(.31, -.16, .04, .145, .36, 6); tower(.02, .08, .64, .115, .24, 6)
        box((.46, .09, .22), (0, -.16, .13), .015, dust)
        for k in range(5): box((.05, .09, .05), (-.16 + k * .08, -.16, .26), .008, dust)
        rod([(.02, .08, .86), (.02, .08, 1.26)], .008, brass()); mesh([(.02, .08, 1.25), (.02, .08, 1.08), (.14, .06, 1.15), (.26, .10, 1.165)], [(0, 1, 2), (0, 2, 3)], mat('flag', '#F2644B', .7))
    for me in set(bpy.data.meshes) - old: me.attributes.new('tone', 'FLOAT', 'POINT').data.foreach_set('value', np.full(len(me.vertices), .50, np.float32))
    teal, br = mat('bucket', '#1A8795', .3, coat=.8, vary=.05), brass()
    with group(spot(CASTLE + [.05, -1.05], .11), (math.radians(68), math.radians(12), .9), 1.05):
        lathe([(.001, 0), (.13, 0), (.14, .01), (.185, .30), (.20, .305), (.20, .32), (.178, .32), (.13, .02), (.001, .015)], m=teal, seg=64); lathe([(.165, .19), (.172, .2), (.172, .215), (.168, .225)], m=enamel())
        rod([(.19 * math.cos(t), .05 + .0 * t, .30 + .19 * math.sin(t)) for t in np.linspace(0, math.pi, 20)], .008, br)
    with group(spot(CASTLE + [.74, -.30], -.1), (math.radians(-10), math.radians(12), -.4), 1.0):
        rod([(0, 0, .18), (0, 0, .52)], .02, wood()); ball((0, 0, .54), .034, mat('knob', '#F2644B', .4, coat=.6)); box((.15, .02, .22), (0, 0, .1), .009, mat('spade', '#F2644B', .35, coat=.6))

def rocks(m):
    shapes = []
    for k in range(7):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1); o = bpy.context.object; me = o.data; v = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
        r = 1 + .32 * perlin(v[:, 0] * 1.3 + k * 9, v[:, 1] * 1.3 + v[:, 2] * 1.7, k) + .14 * perlin(v[:, 0] * 3 + v[:, 2] * 2, v[:, 1] * 3 + k, k + 9) + .05 * perlin(v[:, 0] * 8 + v[:, 2] * 5, v[:, 1] * 8 + k, k + 19)
        for _ in range(5): c = rng.normal(size=3); c /= np.linalg.norm(c); r = np.minimum(r, .78 / np.maximum(v @ c, .05))      # a few broken faces
        v *= r[:, None] * [1, .85, .68]; me.vertices.foreach_set('co', v.ravel()); me.attributes.new('tone', 'FLOAT', 'POINT').data.foreach_set('value', np.full(len(v), .32, np.float32)); put(o, m); me.update(); shapes.append(me); bpy.data.objects.remove(o)
    big = [(-.005, .845, .30), (.045, .865, .12), (.985, .79, .34), (.945, .815, .12), (.72, .60, .28), (.745, .607, .14), (.40, .60, .22), (.30, .645, .14), (.16, .97, .13), (.86, .965, .15), (.895, .975, .07), (.60, .575, .4), (.90, .60, .35), (.06, .655, .25)]
    spots = [(*at(x, y), r) for x, y, r in big]; paths = np.array([(x, y) for w in WALKS for x, y, _ in w])
    while len(spots) < 1500:
        x, d = at(rng.uniform(-.05, 1.05), rng.uniform(.53, 1.04)); r = min(.008 * (1 - rng.random()) ** -.62, .09) * (.7 + d / 20)
        if np.hypot(x - PAD[0], d - PAD[1]) > PAD_R + .12 and np.min(np.hypot(paths[:, 0] - x, paths[:, 1] - d)) > .27 + r and perlin(np.array(x / 1.7), np.array(d / 1.7), 77) > rng.uniform(-.7, .5): spots.append((x, d, r))
    z = ground(np.array([s[0] for s in spots]), np.array([s[1] for s in spots]), False)
    for (x, y, r), h in zip(spots, z): o = bpy.data.objects.new('rock', shapes[rng.integers(7)]); bpy.context.collection.objects.link(o); o.location = (x, y, h + r * .22); o.scale = (r, r, r); o.rotation_euler = (rng.normal(0, .25), rng.normal(0, .25), rng.uniform(0, 6.3))

# ---------------------------------------------------------------- pictures
def shoot(path, region=None):
    """Render to a 16-bit PNG and give it back as (h, w, 4) floats, rows from the top."""
    s = bpy.context.scene; r = s.render; r.image_settings.color_depth = '16'; r.filepath = path; t = time.time()
    if region: r.use_border = r.use_crop_to_border = True; r.resolution_percentage = 100; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = region[0], region[2], 1 - region[3], 1 - region[1]
    bpy.ops.render.render(write_still=True); print(f'{os.path.basename(path)} {time.time() - t:.0f}s', flush=True)
    i = bpy.data.images.load(path); i.colorspace_settings.name = 'Non-Color'; i.alpha_mode = 'CHANNEL_PACKED'; w, h = i.size; a = np.zeros(w * h * 4, np.float32); i.pixels.foreach_get(a); os.remove(path); return a.reshape(h, w, 4)[::-1].astype(float)

def planet():
    """The blue planet, rendered on its own so the lens keeps it sharp."""
    px = int(SIZE * PLANET[2] * 2 * 1.02 * 2); s = scene(px, px, 96, True, exposure=.35)
    if not FINAL: s.render.resolution_percentage = 50
    camera((0, -10, 0), (0, 0, 0), ortho=2.04); light('SUN', (0, 0, 0), -(SUN + Vector((0, -.10, .12))), 5.2, '#FFF3E2', .01)
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = lin('#2A4488'); w.node_tree.nodes['Background'].inputs[1].default_value = .16
    m = bpy.data.materials.new('planet'); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']; tc = n.new('ShaderNodeTexCoord').outputs['Object']
    def noise(scale, detail, dist, rough=.55, vec=tc, off=0):
        t = n.new('ShaderNodeTexNoise'); t.noise_dimensions = '4D'; i = t.inputs; i['W'].default_value = off; i['Scale'].default_value = scale; i['Detail'].default_value = detail; i['Distortion'].default_value = dist; i['Roughness'].default_value = rough; l.new(vec, i['Vector']); return t.outputs[0]
    def ramp(src, *stops):
        r = n.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; l.new(src, r.inputs[0])
        while len(e) < len(stops): e.new(.5)
        for q, (p, c) in zip(e, stops): q.position = p; q.color = lin(c)
        return r.outputs[0]
    def mix(f, a, b_):
        x = n.new('ShaderNodeMix'); x.data_type = 'RGBA'
        for s_, v in ((x.inputs[0], f), (x.inputs[6], a), (x.inputs[7], b_)): l.new(v, s_) if hasattr(v, 'links') else setattr(s_, 'default_value', lin(v))
        return x.outputs[2]
    land = noise(1.25, 12, .35, .58, off=3.4); col = ramp(land, (.0, '#0A2F6E'), (.44, '#0F4C93'), (.515, '#1C8DB8'), (.535, '#6CC7C4'), (.545, '#D9BE85'), (.565, '#8FA552'), (.63, '#3F7F4A'), (.74, '#B08F5A'))
    st = n.new('ShaderNodeMapping'); st.inputs['Scale'].default_value = (1, 1, 1.55); st.inputs['Rotation'].default_value = (.3, .35, 0); l.new(tc, st.inputs[0])
    cloud = ramp(noise(1.55, 14, .55, .64, st.outputs[0], 5.2), (.47, '#000000'), (.56, '#8A8A8A'), (.66, '#FFFFFF')); col = mix(cloud, col, '#FFFFFF')
    lw = n.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5; air = ramp(lw.outputs[1], (.25, '#101010'), (.75, '#606060'), (1, '#F4F4F4')); col = mix(air, col, '#7FCBFF')
    l.new(col, b.inputs['Base Color']); b.inputs['Roughness'].default_value = .5; b.inputs['Specular IOR Level'].default_value = .35
    bu = n.new('ShaderNodeBump'); bu.inputs['Distance'].default_value = .02; bu.inputs['Strength'].default_value = .5; l.new(cloud, bu.inputs['Height']); l.new(bu.outputs[0], b.inputs['Normal'])
    o = lathe([(max(1e-4, math.sin(t)), -math.cos(t)) for t in np.linspace(0, math.pi, 181)], m=m, seg=360); o.rotation_euler = (.35, .41, 1.2); return shoot('/tmp/sandbank-test/moon-planet.tmp.png')

def moon():
    s = scene(SIZE, SIZE, int(os.environ.get('SAMPLES', 96)), True); s.cycles.adaptive_threshold = .02; s.cycles.max_bounces = 7; s.render.use_persistent_data = False
    cam = camera((0, 0, EYE), (0, 10, EYE), LENS, fstop=1.6, focus=10.6); cam.data.shift_y = HORIZON - .5
    sky('#0B1030', '#1A1838', '#3A3440', .36)
    light('SUN', (0, 0, 0), -SUN, 6.3, '#FFE6C4', .012)
    planetshine = light('AREA', (6, 30, 26), (0, 10, 0), 1900, '#5F9BFF', 16); planetshine.visible_camera = False
    soft = light('AREA', (-14, 2, 9), (-2, 11, 1), 190, '#8E8BFF', 9); soft.visible_camera = False
    gleam = light('AREA', (-7.5, 3, 10), (-3, 12, 2.5), 700, '#FFD7A0', 7); gleam.visible_camera = gleam.visible_diffuse = False            # only the metal sees this one
    d = dust_material(); terrain(d); rocks(d); landing_pad(); lander(); deck_chair(); parasol(); castle(d)
    os.makedirs('/tmp/sandbank-test', exist_ok=True); return shoot('/tmp/sandbank-test/moon-main.tmp.png', CROP)

def heavens(n):
    """Night sky, painted at the picture's own size so every star stays crisp."""
    y, x = np.mgrid[0:n, 0:n] / n; c = np.zeros((n, n, 3)); rgb = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    k = smooth(0, .5, y)[..., None]; c += rgb('#070813') * (1 - k) + rgb('#15142E') * k
    u = (x - .5) * .80 + (y - .25) * 1.0; v = (x - .5) * -.62 * 1.0 + (y - .25) * .80 + .02                       # along and across the milky way
    u, v = (x - .5) * math.cos(.52) - (y - .26) * math.sin(.52), (x - .5) * math.sin(.52) + (y - .26) * math.cos(.52); v = v + .035 * fbm(u * 4, v * 4, 3, 3)
    band = np.exp(-(v / .105) ** 2); f = .5 + .5 * fbm(x * 6, y * 6, 6, 11, .58); lane = np.exp(-((v + .012) / .03) ** 2) * smooth(.35, .75, .5 + .5 * fbm(x * 9, y * 9, 5, 23, .6)); calm = 1 - .45 * smooth(.25, .12, np.abs(x - .5)) * smooth(.16, .3, y)
    glow = np.clip(band * (.25 + .9 * f) - .75 * lane * band, 0, 2) * calm
    c += glow[..., None] * (rgb('#2C2F66') * .62 + rgb('#8A5F8E') * .30 * smooth(.45, .9, f)[..., None]) + (np.exp(-(v / .04) ** 2) * f * calm)[..., None] * rgb('#C7A98F') * .10
    r = np.random.default_rng(12); S = np.zeros((n, n, 3)); e = n / 2048
    N = 7000; X, Y = r.random(N), r.random(N) * .56; keep = r.random(N) < .35 + .65 * np.exp(-(((X - .5) * math.sin(.52) + (Y - .26) * math.cos(.52)) / .12) ** 2); mag = .16 * (1 - r.random(N)) ** -.62
    tint = np.array([rgb(h) for h in ('#BFD3FF', '#FFFFFF', '#FFE2B8', '#FFC6A0', '#D9E6FF')])[r.integers(0, 5, N)]
    for a, b, q, t in zip(X[keep], Y[keep], np.minimum(mag, 5)[keep], tint[keep]):
        if abs(a - .5) < .2 and b > .22: q *= .5
        sg = (.62 + .30 * q ** .5) * e; w = int(4 * sg + 2); px, py = a * n, b * n; i, j = int(px), int(py)
        if not (w < i < n - w and w < j < n - w): continue
        gy, gx = np.mgrid[j - w:j + w + 1, i - w:i + w + 1] + .5; S[j - w:j + w + 1, i - w:i + w + 1] += (min(q, 1.6) * np.exp(-((gx - px) ** 2 + (gy - py) ** 2) / (2 * sg * sg)) * min(1, (1.0 / max(e, .25)) ** .5))[..., None] * t
    c += S + blur(np.clip(S - .5, 0, 2), 5 * e) * 2.2 * 1.0
    return c

def develop(img, ball_):
    """Sky + planet + scene, then a little lens: bloom, soft middle, vignette, grain."""
    n = SIZE if (FINAL or CROP) else img.shape[0]; c = heavens(n); y, x = np.mgrid[0:n, 0:n] / n; px, py, pr = PLANET
    # planet: first the glow of its air, then the ball itself
    dx, dy = x - px, y - py; r = np.hypot(dx, dy) / pr; lit = np.clip(.45 + .75 * (dx * .88 - dy * .47) / np.maximum(np.hypot(dx, dy), 1e-6), 0, 1.2)
    halo = np.where(r > .97, np.exp(-(r - .985) / .035) * .75 + np.exp(-(r - 1) / .22) * .22, 0) * lit; occl = 1 - .999 * (r < .985); c = c * occl[..., None] + np.clip(halo, 0, 1)[..., None] * np.array([.33, .62, 1.0])
    k = int(round(pr * 2 * 1.02 * n)); b = np.stack([np.asarray(Image.fromarray(ball_[..., i].astype(np.float32), 'F').resize((k, k), Image.LANCZOS)) for i in range(4)], -1).clip(0, 1); j, i = int(round(py * n - k / 2)), int(round(px * n - k / 2))
    a = b[..., 3:]; c[j:j + k, i:i + k] = c[j:j + k, i:i + k] * (1 - a) + b[..., :3] * a
    if CROP: x0, y0 = int(round(CROP[0] * n)), int(round(CROP[1] * n)); sl = np.s_[y0:y0 + img.shape[0], x0:x0 + img.shape[1]]; c, x, y = c[sl], x[sl], y[sl]
    c = c * (1 - img[..., 3:]) + img[..., :3] * img[..., 3:]
    g = img[..., 3:]; c = np.clip(c, 0, 1.2); c += g * .55 * c * (1 - c) * (c - .47)                                  # deeper shadows, brighter lights
    lum = (c @ np.array([.3, .59, .11]))[..., None]; c = c * (1 - g * lum * np.array([-.05, .0, .12])) + g * (1 - lum.clip(0, 1)) ** 3 * np.array([-.004, -.002, .026])      # warm lights, indigo shadows
    # the middle sits behind the vault: softer and quieter
    e = n / 2048; m = smooth(.27, .17, np.abs(x - .5)) * smooth(.20, .27, y) * smooth(.755, .69, y); c += (blur(c, 5 * e) - c) * (m * .85)[..., None]; c += (c.mean((0, 1)) * .5 + .08 - c) * (m * .10)[..., None]
    hot = np.clip(c - .80, 0, 1); c += blur(hot, 9 * e) * .55 + blur(hot, 38 * e) * .45 * np.array([1, .86, .72])
    c *= (1 - .30 * smooth(.42, .78, np.hypot(x - .5, (y - .5) * .95)))[..., None]
    c += np.array([.010, .006, .020]) * (1 - c)                          # blacks never quite black
    c += np.random.default_rng(1).normal(0, .0065, c.shape[:2])[..., None] * (1 if n > 1000 else .5); return Image.fromarray((c.clip(0, 1) * 255 + .5).astype(np.uint8))

if __name__ == '__main__':
    os.makedirs('/tmp/sandbank-test', exist_ok=True); cache = '/tmp/sandbank-test/moon-planet%s.npy' % ('-final' if FINAL else '')
    if (FINAL and 'grade' not in sys.argv) or 'planet' in sys.argv or not os.path.exists(cache): p = planet(); np.save(cache, p)
    else: p = np.load(cache)
    raw = '/tmp/sandbank-test/moon-raw%s.npy' % ('-final' if FINAL else '-crop' if CROP else '')
    if 'grade' in sys.argv: img = np.load(raw).astype(float)
    else: img = moon(); np.save(raw, img.astype(np.float16))
    pic = develop(img, p); out = os.path.join(ROOT, 'assets/worlds/moon.webp') if FINAL else '/tmp/sandbank-test/moon%s.png' % ('-crop' if CROP else '')
    if FINAL: pic.save('/tmp/sandbank-test/moon-final.png'); pic.save(out, quality=90, method=6)
    else: pic.save(out)
    print('WROTE', out, pic.size, flush=True)
