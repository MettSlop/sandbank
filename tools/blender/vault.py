"""The glass vault: one construction, five characters.
  tools/blender/run.sh tools/blender/vault.py beach                 quick look (1/4 size) in /tmp/sandbank-test
  tools/blender/run.sh tools/blender/vault.py beach crop=0,1300,520,500   full-size detail of a part
  FINAL=1 tools/blender/run.sh tools/blender/vault.py all           all frames, glass.webp and frames.json
Everything is laid out in image pixels (x right, y down); h is how far something sticks out towards the camera."""
import json, random
import numpy as np
from kit import *

W, H = 1240, 1800
IN = (50, 58, 1140, 1596)            # the window: 9.5 px per grain, exactly 120:168
IX0, IY0, IX1, IY1 = IN[0], IN[1], IN[0] + IN[2], IN[1] + IN[3]
LEDGE = 8                            # top of the ledge, where the crab sits
MOUTH = (430, 1766, 380, 26)         # where the sand pours out
WORLDS = ['beach', 'harbour', 'desert', 'deepsea', 'moon']
U = 100

def P(x, y, h=0): return ((x - W / 2) / U, -h / U, (H / 2 - y) / U)

# ---------- geometry ----------
def mesh(v, f, m, sharp=40):
    me = bpy.data.meshes.new('m'); me.from_pydata(v, [], f); me.validate(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.set_sharp_from_angle(angle=math.radians(sharp)); o = bpy.data.objects.new('o', me); bpy.context.collection.objects.link(o)
    if m: me.materials.append(m)
    return o

def strip(loops, m, closed=True, cap=False, sharp=40):
    """Skin over a row of equally long point loops (already 3D)."""
    n = len(loops[0]); v = [p for l in loops for p in l]; f = []
    for i in range(len(loops) - 1):
        for k in range(n if closed else n - 1): a, b = i * n + k, i * n + (k + 1) % n; f.append((a, b, b + n, a + n))
    if cap: f.append(tuple(len(v) + k for k in range(n))); v += loops[-1]
    return mesh(v, f, m, sharp)

def fillet(pts, seg=6):
    """Round the corners of an open 2D line. pts = (a, b) or (a, b, radius)."""
    out = []
    for i, p in enumerate(pts):
        r = p[2] if len(p) > 2 else 0
        if not r or i in (0, len(pts) - 1): out.append((p[0], p[1])); continue
        c, a, b = Vector(p[:2]), Vector(pts[i-1][:2]), Vector(pts[i+1][:2]); u, w = (a - c), (b - c); lu, lw = u.length, w.length
        u.normalize(); w.normalize(); an = math.acos(max(-1, min(1, u.dot(w)))); d = min(r / math.tan(an / 2), lu * .5, lw * .5) if an < 3.1 else 0
        for k in range(seg + 1):
            t = k / seg; q = (c + u * d) * (1 - t) ** 2 + c * 2 * t * (1 - t) + (c + w * d) * t * t; out.append((q.x, q.y))
    return out

def rrect(x0, y0, x1, y1, r=0, seg=6):
    if not r: return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    o = []
    for cx, cy, a in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for k in range(seg + 1): t = math.radians(a + 90 * k / seg); o.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return o

def offset(o, d):
    """Move a closed outline outwards (clockwise in image space) by d, with mitred corners."""
    n, out = len(o), []
    for i in range(n):
        a, b, c = Vector(o[i-1]), Vector(o[i]), Vector(o[(i+1) % n]); e, f = (b - a).normalized(), (c - b).normalized()
        n1, n2 = Vector((e.y, -e.x)), Vector((f.y, -f.x)); m = (n1 + n2) / max(.25, 1 + n1.dot(n2)); out.append((b.x + m.x * d, b.y + m.y * d))
    return out

def sweep(outline, prof, m, cap=False, sharp=40):
    """Run a profile [(outwards, h, radius?)] around an outline."""
    return strip([[P(x, y, h) for x, y in offset(outline, d)] for d, h in fillet(prof)], m, True, cap, sharp)

def plate(outline, h0, h1, b, m, sharp=40): return sweep(outline, [(0, h0), (0, h1, b), (-b, h1)], m, True, sharp)
def bar(x0, y0, x1, y1, h0, h1, b, m, r=0): return plate(rrect(x0, y0, x1, y1, r), h0, h1, b, m)

def cornice(prof, m, x0=10, x1=W - 10, r=10, sharp=40):
    """A moulding across the whole width, wrapped round both ends. prof = (y, h, sideways, radius?)."""
    ph = fillet([(p[0], p[1], *p[3:]) for p in prof]); ps = fillet([(p[0], p[2], *p[3:]) for p in prof]); loops = []
    for (y, h), (_, s) in zip(ph, ps):
        a, b = x0 - s, x1 + s; l = [(a, -80)]
        for k in range(7): t = math.radians(90 * k / 6); l.append((a + r - r * math.cos(t), h - r + r * math.sin(t)))
        for k in range(7): t = math.radians(90 * k / 6); l.append((b - r + r * math.sin(t), h - r + r * math.cos(t)))
        loops.append([P(x, y, z) for x, z in l + [(b, -80)]])
    return strip(loops, m, False, False, sharp)

def column(prof, y0, y1, m, sharp=40):
    """Upright moulding on both sides. prof = (distance from the outer edge of the image, h, radius?)."""
    f = fillet(prof)
    for s in (0, 1): strip([[P(W - x if s else x, y, h) for x, h in f] for y in np.linspace(y0, y1, 24)], m, False, False, sharp)

def turn(cx, cy, prof, m, seg=64, mod=None, cap=False, sharp=40):
    """Lathe facing the camera: prof = (radius, h, rounding?). mod(angle, radius, h) -> (radius, h)."""
    L = []
    for r, h in fillet(prof):
        l = []
        for k in range(seg): a = k / seg * math.tau; q = mod(a, r, h) if mod else (r, h); l.append(P(cx + q[0] * math.cos(a), cy + q[0] * math.sin(a), q[1]))
        L.append(l)
    return strip(L, m, True, cap, sharp)

def tube(path, r, m, seg=12, closed=False, squash=None):
    """Round bar along 3D points given as (x, y, h). r is a number or a function of 0..1."""
    p = [Vector(P(*q)) for q in path]; n = len(p); L = []; up = Vector((0, -1, .001)).normalized()
    for i in range(n):
        t = (p[(i+1) % n] - p[i-1]) if closed else (p[min(i+1, n-1)] - p[max(i-1, 0)]); t.normalize()
        a = (up - t * up.dot(t)); a = a.normalized() if a.length > 1e-3 else Vector((1, 0, 0)); b = t.cross(a); R = (r(i / (n - 1)) if callable(r) else r) / U; up = a
        L.append([p[i] + (a * math.cos(k / seg * math.tau) + b * math.sin(k / seg * math.tau)) * R for k in range(seg)])
    if closed: L.append(L[0])
    return strip(L, m, True, False, 60)

def copies(make, spots):
    """Make one small part at 0,0 and repeat it: spots = (x, y, h, turn, scale)."""
    o = make(); base = Vector(P(0, 0, 0)); me = o.data; me.transform(__import__('mathutils').Matrix.Translation(-base))
    for i, (x, y, h, a, s) in enumerate(spots):
        q = o if i == 0 else bpy.data.objects.new('c', me)
        if i: bpy.context.collection.objects.link(q)
        q.location = P(x, y, h); q.rotation_euler = (0, a, 0); q.scale = (s,) * 3

def rivets(spots, r, m, rise=.62):
    copies(lambda: turn(0, 0, [(r * 1.35, -2), (r * 1.3, 1.2, .6), (r, 1.4)] + [(r * math.cos(t), 1.4 + r * rise * math.sin(t)) for t in np.linspace(.1, 1.5, 7)], m, 24, cap=True), [(x, y, h, 0, 1) for x, y, h in spots])

def bolts(spots, r, m, rnd=random.Random(4)):
    """Hexagonal heads on a washer, each turned a little differently."""
    hexa = [(r * math.cos(k * math.pi / 3), r * math.sin(k * math.pi / 3)) for k in range(6)]
    copies(lambda: turn(0, 0, [(r * 1.5, -2), (r * 1.45, r * .22, .8), (r * .9, r * .24)], m, 32), [(x, y, h, 0, 1) for x, y, h in spots])
    copies(lambda: plate(hexa, 0, r * .85, r * .16, m, 30), [(x, y, h, rnd.random() * 6, 1) for x, y, h in spots])

def rope(path, r, m, pitch=2.1, strands=3):
    """Real twisted rope along 3D points (x, y, h)."""
    p = [Vector(q) for q in path]; d = [0]
    for a, b in zip(p, p[1:]): d.append(d[-1] + (b - a).length)
    n = max(8, int(d[-1] / (r * .22))); pts = []; j = 0
    for i in range(n + 1):
        s = d[-1] * i / n
        while j < len(d) - 2 and d[j+1] < s: j += 1
        pts.append((s, p[j].lerp(p[j+1], (s - d[j]) / max(1e-6, d[j+1] - d[j]))))
    for k in range(strands):
        out = []
        for i, (s, c) in enumerate(pts):
            t = (pts[min(i+1, n)][1] - pts[max(i-1, 0)][1]).normalized(); a = Vector((0, 0, 1)); b = t.cross(a).normalized(); a = b.cross(t); w = s / (r * pitch) * 2 + k * math.tau / strands
            out.append(c + (a * math.cos(w) + b * math.sin(w)) * r * .5)
        tube(out, r * .56, m, 10)

def arc(cx, cy, r, a0, a1, h, n=24): return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / n)), h) for k in range(n + 1)]

def clip(o, b):
    """Cut a convex outline to a box (x0, y0, x1, y1)."""
    for ax, lim, sg in ((0, b[0], 1), (1, b[1], 1), (0, b[2], -1), (1, b[3], -1)):
        r = []
        for i in range(len(o)):
            p, q = o[i-1], o[i]; dp, dq = (p[ax] - lim) * sg, (q[ax] - lim) * sg
            if (dp < 0) != (dq < 0): t = dp / (dp - dq); r.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
            if dq >= 0: r.append(q)
        o = r
    return o

def wind(o):
    """Make an outline clockwise, as offset() expects."""
    return o if sum(o[i-1][0] * o[i][1] - o[i][0] * o[i-1][1] for i in range(len(o))) > 0 else o[::-1]

# ---------- materials ----------
def surf(name, color, rough, metal=0, coat=0, vary=.06, vscale=2.5, spots=None, edge=None, cavity=None, bump=(), roughvary=.25, sss=0, spec=.5):
    """Layered material. spots = (colour, amount, scale, rough, metal): patches; edge = (colour, rough, metal, radius px, amount): worn edges;
    cavity = (colour, amount, distance px): dirt in the corners; bump = (kind, scale, strength): noise, hammer, brushX, brushZ, orange."""
    m = bpy.data.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']; i = b.inputs
    tc = n.new('ShaderNodeTexCoord').outputs['Object']
    def noise(scale, detail=6, stretch=None, off=0, rough_=.55):
        mp = n.new('ShaderNodeMapping'); l.new(tc, mp.inputs[0]); mp.inputs['Location'].default_value = (off, off * .7, off * 1.3)
        if stretch: mp.inputs['Scale'].default_value = stretch
        t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = scale; t.inputs['Detail'].default_value = detail; t.inputs['Roughness'].default_value = rough_; l.new(mp.outputs[0], t.inputs['Vector']); return t.outputs[0]
    def rng(x, a, b_, c=0, d=1):
        r = n.new('ShaderNodeMapRange'); r.inputs[1].default_value = a; r.inputs[2].default_value = b_; r.inputs[3].default_value = c; r.inputs[4].default_value = d; l.new(x, r.inputs[0]); return r.outputs[0]
    def mul(a, b_, op='MULTIPLY'):
        q = n.new('ShaderNodeMath'); q.operation = op; l.new(a, q.inputs[0])
        if isinstance(b_, (int, float)): q.inputs[1].default_value = b_
        else: l.new(b_, q.inputs[1])
        return q.outputs[0]
    def mixc(f, a, col):
        q = n.new('ShaderNodeMix'); q.data_type = 'RGBA'; l.new(f, q.inputs[0]); l.new(a, q.inputs[6]); q.inputs[7].default_value = lin(col); return q.outputs[2]
    def mixf(f, a, v):
        q = n.new('ShaderNodeMix'); l.new(f, q.inputs[0]); l.new(a, q.inputs[2]); q.inputs[3].default_value = v; return q.outputs[0]
    hs = n.new('ShaderNodeHueSaturation'); hs.inputs['Color'].default_value = lin(color); l.new(rng(noise(vscale), .3, .7, 1 - vary, 1 + vary), hs.inputs['Value']); col = hs.outputs[0]
    ro = rng(noise(vscale * 2.3, off=3), .3, .7, rough * (1 - roughvary), rough * (1 + roughvary)); v = n.new('ShaderNodeValue'); v.outputs[0].default_value = metal; me = v.outputs[0]
    if spots: f = rng(noise(spots[2], 8, off=7, rough_=.65), .62 - spots[1] * .35, .70 - spots[1] * .35); col = mixc(f, col, spots[0]); ro = mixf(f, ro, spots[3]); me = mixf(f, me, spots[4])
    ao = None
    if cavity:
        q = n.new('ShaderNodeAmbientOcclusion'); q.samples = 4; q.inputs['Distance'].default_value = cavity[2] / U; ao = q.outputs['AO']
        f = mul(mul(rng(ao, .35, .95, 1, 0), rng(noise(vscale * 3, off=11), .25, .6, .55, 1.15)), cavity[1]); col = mixc(f, col, cavity[0]); ro = mixf(f, ro, .75); me = mixf(f, me, 0)
    if edge:
        q = n.new('ShaderNodeBevel'); q.samples = 4; q.inputs['Radius'].default_value = edge[3] / U; g = n.new('ShaderNodeNewGeometry'); d = n.new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'
        l.new(q.outputs[0], d.inputs[0]); l.new(g.outputs['Normal'], d.inputs[1]); f = mul(rng(d.outputs['Value'], .995, .93), rng(noise(9, 8, off=5, rough_=.7), .38, .55)); f = mul(f, edge[4])
        if ao: f = mul(f, rng(ao, .45, .8))
        col = mixc(f, col, edge[0]); ro = mixf(f, ro, edge[1]); me = mixf(f, me, edge[2])
    l.new(col, i['Base Color']); l.new(ro, i['Roughness']); l.new(me, i['Metallic']); i['Coat Weight'].default_value = coat; i['Coat Roughness'].default_value = .04; i['Subsurface Weight'].default_value = sss; i['Subsurface Radius'].default_value = (.06, .03, .02); i['Specular IOR Level'].default_value = spec
    prev = None
    for kind, scale, st in bump:
        if kind == 'hammer':
            t = n.new('ShaderNodeTexVoronoi'); t.feature = 'SMOOTH_F1'; t.inputs['Scale'].default_value = scale; t.inputs['Smoothness'].default_value = .12; t.inputs['Randomness'].default_value = .85; l.new(tc, t.inputs['Vector']); hgt = mul(t.outputs[0], t.outputs[0])
        else: hgt = noise(scale, 2 if kind == 'orange' else 8, {'brushX': (.03, 1, 1), 'brushZ': (1, 1, .03)}.get(kind), off=scale)
        u = n.new('ShaderNodeBump'); u.inputs['Strength'].default_value = st; u.inputs['Distance'].default_value = .03 if kind == 'hammer' else .01; l.new(hgt, u.inputs['Height'])
        if prev: l.new(prev, u.inputs['Normal'])
        prev = u.outputs[0]
    if prev: l.new(prev, i['Normal']); l.new(prev, i['Coat Normal'])
    return m

def glow(color, strength, fade=None, dome=None):
    """Shining material; fade = (y dark, y bright) makes it die away upwards; dome = colour of the rim of a lit lens."""
    m = bpy.data.materials.new('glow'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF'].inputs; b['Base Color'].default_value = (0, 0, 0, 1); b['Emission Color'].default_value = lin(color); b['Emission Strength'].default_value = strength
    if fade:
        n, l = m.node_tree.nodes, m.node_tree.links; g, x, r = n.new('ShaderNodeNewGeometry'), n.new('ShaderNodeSeparateXYZ'), n.new('ShaderNodeMapRange'); r.interpolation_type = 'SMOOTHSTEP'
        r.inputs[1].default_value = P(0, fade[0])[2]; r.inputs[2].default_value = P(0, fade[1])[2]; r.inputs[3].default_value = 0; r.inputs[4].default_value = strength; l.new(g.outputs['Position'], x.inputs[0]); l.new(x.outputs[2], r.inputs[0]); l.new(r.outputs[0], b['Emission Strength'])
    if dome:
        n, l = m.node_tree.nodes, m.node_tree.links; w, r = n.new('ShaderNodeLayerWeight'), n.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position, e[0].color = .05, lin(color); e[1].position, e[1].color = .5, lin(dome)
        l.new(w.outputs['Facing'], r.inputs[0]); l.new(r.outputs[0], b['Emission Color']); b['Roughness'].default_value = .08; b['Coat Weight'].default_value = 1
    return m

# ---------- light ----------
def studio(top, horizon, ground, cards, strength=1, line=6):
    """What the metal reflects: a painted sky with soft light cards. az 0 = behind the camera, + = right; degrees.
    cards = (az, el, width, height, softness, colour, strength)."""
    w, h = 1024, 512; u, v = np.meshgrid((np.arange(w) + .5) / w, (np.arange(h) + .5) / h); ph = -(u - .5) * 2 * np.pi; th = (v - .5) * np.pi
    x, y = np.cos(ph) * np.cos(th), np.sin(ph) * np.cos(th); az = np.degrees(np.arctan2(x, -y)); el = np.degrees(th); S = lambda a, b, t: (lambda q: q * q * (3 - 2 * q))(np.clip((t - a) / (b - a), 0, 1)); HZ = -16
    c = lambda q: np.array(lin(q)[:3])[None, None]; k = (np.clip(el, 0, 90) / 90) ** .55; sky_ = c(horizon) * (1 - k[..., None]) + c(top) * k[..., None]
    gk = np.clip((HZ - el) / 74, 0, 1) ** .5; gr = c(ground) * (1.25 - .9 * gk[..., None]); f = S(HZ - line, HZ + line, el)[..., None]; img = sky_ * f + gr * (1 - f)
    for a, e, cw, ch, so, co, st in cards:
        da = np.abs((az - a + 180) % 360 - 180); de = np.abs(el - e); img += ((1 - S(cw / 2 - so, cw / 2 + so, da)) * (1 - S(ch / 2 - so, ch / 2 + so, de)))[..., None] * c(co) * st
    im = bpy.data.images.new('studio', w, h, float_buffer=True); px = np.ones((h, w, 4), np.float32); px[..., :3] = img; im.colorspace_settings.name = 'Linear Rec.709'; im.pixels.foreach_set(px.ravel()); im.pack()
    wd = bpy.data.worlds.new('w'); bpy.context.scene.world = wd; wd.use_nodes = True; n, l = wd.node_tree.nodes, wd.node_tree.links; t = n.new('ShaderNodeTexEnvironment'); t.image = im
    l.new(t.outputs[0], n['Background'].inputs[0]); n['Background'].inputs[1].default_value = strength

def sun(az, el, energy, color, size=.03):
    a, e = math.radians(az), math.radians(el); return light('SUN', (20 * math.sin(a) * math.cos(e), -20 * math.cos(a) * math.cos(e), 20 * math.sin(e)), (0, 0, 0), energy, color, size)
def lamp(x, y, h, energy, color, size=1): return light('POINT', P(x, y, h), (0, 0, 0), energy, color, size / U)
def card(x, y, h, energy, color, size, tx=620, ty=900): return light('AREA', P(x, y, h), P(tx, ty), energy, color, size / U)

# ---------- the construction they all share ----------
def shell(M, bezel=None, ledge=None, base=None):
    """M: body, trim, bezel, band, dark."""
    win = rrect(IX0, IY0, IX1, IY1)
    dark = M['dark']
    # the line round the glass: a black gasket, a bevel that catches the light, a bead
    sweep(win, [(-1.5, -60), (-1.5, 10), (1.2, 12)], dark)
    sweep(win, bezel or [(.8, 12), (1, 17, 1.5), (6, 22, 4), (11, 15, 2.5), (11.5, 0)], M['bezel'])
    bar(0 + 14, 40, IX0 - 9, 1680, -20, 2, 1, dark); bar(IX1 + 9, 40, W - 14, 1680, -20, 2, 1, dark); bar(20, 16, W - 20, IY0 - 8, -20, 2, 1, dark)
    # ledge the crab sits on
    cornice(ledge or [(LEDGE, 20, 2), (LEDGE, 88, 6, 7), (27, 92, 6, 5), (29, 76, 1)], M['body'])
    cornice([(28, 60, 0), (28.5, 84, 3, 2.5), (35.5, 84, 3, 2.5), (36, 60, -2)], M['band'])
    cornice([(35, 66, -2), (38, 64, -2, 2), (46, 40, -3, 8), (50, 34, -3)], M['body'])
    # base
    cornice([(1665, 40, 0), (1665, 96, 5, 5), (1680, 96, 5, 5), (1681, 60, 0)], M['band'])
    cornice(base or [(1679, 84, 1), (1684, 82, 1, 3), (1690, 66, 0, 5), (1772, 66, 0, 4), (1778, 80, 2)], M['body'])
    cornice([(1776, 60, 1), (1776.5, 92, 5, 4), (1795, 92, 5, 5), (1795, 20, 0)], M['trim'])
    # what the inner edges reflect: the dark inside of the vault (the camera does not see it)
    o = bar(IX0 - 5, IY0 - 5, IX1 + 5, IY1 + 5, -70, -60, 1, mat('in', '#1d1a2b', .15)); o.visible_camera = False

def hatch(M, glowmat=None, y0=1672, slope=26, door=None):
    """The safe's mouth: a heavy surround, two leaves, and the slot the sand pours out of."""
    x0, y, w, h = MOUTH; xm, x1, yb = x0 + w / 2, x0 + w, 1797
    o = [(x0 - 34 - slope, y0), (x1 + 34 + slope, y0), (x1 + 26, yb), (x0 - 26, yb)]
    def soft(q, r): f = fillet([((q[3][0] + q[0][0]) / 2, (q[3][1] + q[0][1]) / 2)] + [(a, b, r) for a, b in q] + [((q[3][0] + q[0][0]) / 2, (q[3][1] + q[0][1]) / 2)], 8); return f[:-1]
    plate(soft(o, 20), 40, 88, 3, M['dark'])
    sweep(soft(offset(o, -3), 18), [(0, 60), (0, 104, 4), (-9, 110, 4), (-10, 92)], M['trim'])
    d = [(x0 - 22 - slope * .8, y0 + 15), (x1 + 22 + slope * .8, y0 + 15), (x1 + 12, y - 5), (x0 - 12, y - 5)]; cut = lambda q, s: [(min(a, xm - 2) if s < 0 else max(a, xm + 2), b) for a, b in q]
    for s in (-1, 1): plate(soft(cut(d, s), 7), 70, 102, 4, door or M['door'])
    # slot
    s = rrect(x0, y, x1, y + h + 2, 9); plate(s, 60, 93.5, .1, glowmat or M['dark']); sweep(s, [(0, 90), (.5, 112, 3), (4, 118, 3), (8, 112, 3), (9, 90)], M['trim'])
    return d

def spokes(cx, cy, r, n, M, m=None, h=112, knobs=False, thick=5, hub=11, plate_r=None):
    """The vault wheel."""
    m = m or M['trim']; R = plate_r or r + 7
    turn(cx, cy, [(R, 90), (R, h - 2, 3), (R - 6, h, 2), (R - 8, h - 5)], M['trim'], 96); turn(cx, cy, [(R - 7, h - 5), (4, h - 5)], M['plate'], 96, cap=True)
    tube([(cx + r * math.cos(k / 72 * math.tau), cy + r * math.sin(k / 72 * math.tau), h + 16) for k in range(72)], thick, m, 14, True)
    for k in range(n):
        a = k / n * math.tau - math.pi / 2; e = r + (11 if knobs else 0); c, s = math.cos(a), math.sin(a)
        tube([(cx + c * q, cy + s * q, h + 17 - 3 * (1 - q / e)) for q in np.linspace(hub * .6, e, 10)], (lambda t: thick * (.62 + .5 * max(0, t - .78) * (4 if knobs else 0))) if knobs else thick * .72, m, 10)
        if knobs: turn(cx + c * e, cy + s * e, [(thick * .9, h + 12), (thick * .9, h + 18, 2), (1, h + 22)], m, 16, cap=True)
    turn(cx, cy, [(hub, h - 4), (hub, h + 20, 3), (hub * .62, h + 24, 2), (hub * .55, h + 21, 1), (1, h + 23)], m, 32, cap=True)

def both(f):
    for s in (-1, 1): f(lambda x: x if s < 0 else W - x, s)

# ---------- five characters ----------
def beach():
    brass_ = surf('brass', '#E6B458', .13, 1, vary=.04, bump=(('orange', 3, .07),), cavity=('#4a2c10', .7, 6))
    satin = surf('satin', '#CF9233', .34, 1, vary=.06, bump=(('brushX', 90, .25),), cavity=('#4a2c10', .7, 8))
    cream = surf('cream', '#F4E3BF', .28, coat=1, vary=.025, bump=(('orange', 7, .12),), cavity=('#9c6f3c', .5, 10)); sea = surf('sea', '#0C5363', .16, coat=1, vary=.12, bump=(('orange', 7, .1),), cavity=('#06262e', .6, 10))
    M = dict(body=cream, trim=brass_, bezel=brass_, band=brass_, dark=mat('dark', '#120d14', .5), door=sea, plate=cream)
    studio('#5f93c4', '#ffe2b0', '#8a6238', [(-62, 30, 46, 60, 8, '#fff0d0', 5), (48, 38, 26, 74, 5, '#ffe7c4', 2.2), (0, 78, 120, 22, 8, '#ffffff', 2.4), (100, 10, 30, 60, 12, '#ffd08a', 1.6), (0, 42, 150, 15, 3, '#fff3dc', 3.2)], .9)
    sun(-42, 40, 3.2, '#ffdca6'); card(-300, 300, 900, 900, '#ffe9c6', 500, 200, 500); card(1500, 1500, 700, 300, '#ffc98a', 420, 900, 1500)
    shell(M)
    column([(6, 0), (6.5, 40, 3), (12, 46, 3), (13, 34)], 44, 1672, brass_); column([(12, 34), (14, 40, 3), (24, 50, 9), (34, 40, 3), (36, 34)], 44, 1672, cream); column([(35, 30), (35.5, 42, 2), (39, 42, 2), (39.5, 20)], 44, 1672, brass_)
    for y, g in ((52, 3), (1648, 3), (471, 2), (867, 3), (1263, 2)):                      # stepped deco bands
        for k in range(g):
            q = y + (k - (g - 1) / 2) * 11 if 100 < y < 1600 else y + (k * 11 if y < 100 else -k * 11)
            column([(5, 20), (5, 47, 3), (14, 55, 6), (24, 58, 6), (34, 54, 6), (41, 42, 3), (41, 20)], q - 3.6, q + 3.6, brass_)
    fan = (0, 2.7, 5.4, 8.1, 11.6, 16.5, 24)                                                 # sunrise: rays out of the hatch, enamel between brass
    def rise(X, s):
        box_ = (24, 1696, 344, 1768)
        for k, (a, b) in enumerate(zip(fan, fan[1:])):
            e = lambda q, r: (620 - r * math.cos(math.radians(q)), 1770 - r * math.sin(math.radians(q)))
            if k % 2 == 0: o = clip([e(a, 200), e(a, 700), e(b, 700), e(b, 200)], box_); plate(wind([(X(x), y) for x, y in o]), 60, 69, 1.5, sea)
        for a in fan[1:-1]:
            o = clip([(620 - 200 * math.cos(math.radians(a)) + d * math.sin(math.radians(a)), 1770 - 200 * math.sin(math.radians(a)) + d) if f else (620 - 700 * math.cos(math.radians(a)), 1770 - 700 * math.sin(math.radians(a)) + d * 1.6) for f, d in ((1, 1.3), (1, -1.3), (0, -1.3), (0, 1.3))], box_)
            plate(wind([(X(x), y) for x, y in o]), 60, 73, 1.2, brass_)
        sweep(wind(rrect(min(X(20), X(344)), 1692, max(X(20), X(344)), 1772, 5)), [(-4, 62), (-3.5, 75, 2), (0, 75, 2), (.5, 60)], brass_)
    both(rise)
    door = hatch(M); spokes(620, 1722, 32, 5, M, plate_r=41)
    for a in range(-180, 1, 12):                                                            # and across the leaves
        c, q = math.cos(math.radians(a)), math.sin(math.radians(a)); far = min((1722 - 1695) / -q if q < -.01 else 1e9, 190); far = min(far, 196 - abs(q) * 60)
        if far > 58: tube([(620 + r * c, 1722 + r * q, 102.5) for r in np.linspace(50, far, 8)], lambda t: 1.1 + 1.5 * t, brass_, 8)
    for a in range(12, 180, 12):
        c, q = math.cos(math.radians(a)), math.sin(math.radians(a)); far = min((1753 - 1722) / q, 176)
        if far > 58: tube([(620 + r * c, 1722 + r * q, 102.5) for r in np.linspace(50, far, 8)], lambda t: 1.1 + 1.5 * t, brass_, 8)

def harbour():
    navy = surf('navy', '#0E3574', .3, coat=.35, spec=.3, vary=.12, bump=(('orange', 4, .25), ('noise', 30, .05)), cavity=('#070d1e', .7, 10), edge=('#8fa0b8', .35, .6, 2.5, .55))
    brass_ = surf('brass', '#F0C44E', .16, 1, vary=.05, bump=(('orange', 4, .12),), cavity=('#3a2415', .8, 8)); white = surf('white', '#EDE4DC', .35, coat=.7, vary=.05, bump=(('orange', 5, .2),), cavity=('#5b4a52', .6, 9), edge=('#3c4f7a', .4, 0, 2, .5))
    hemp = surf('hemp', '#DDB469', .85, vary=.25, vscale=8, bump=(('noise', 90, .6), ('brushZ', 160, .7)), cavity=('#4d2f18', .9, 9), spec=.25); M = dict(body=navy, trim=brass_, bezel=brass_, band=white, dark=mat('dark', '#0b0a14', .5), door=navy, plate=white)
    studio('#4a4a8c', '#ffae8c', '#231d3c', [(58, 16, 50, 44, 8, '#ffb08e', 4.4), (-54, 34, 30, 70, 6, '#c9b4ff', 1.9), (0, 76, 120, 22, 8, '#ffc6cf', 1.8), (-100, 5, 30, 40, 10, '#8aa0ff', 1.4), (0, 40, 140, 12, 3, '#ffeec4', 2.8), (0, 0, 80, 24, 8, '#ffc970', .7)], .95)
    sun(46, 34, 2.6, '#ffd2a4', .05); card(1540, 300, 900, 700, '#ffb9a0', 500, 1000, 500); card(-300, 1200, 700, 420, '#a9a4ff', 420, 200, 1400)
    shell(M)
    column([(5, 0), (5.5, 36, 3), (10, 40, 3), (12, 22, 2), (34, 22, 2), (36, 40, 3), (40, 36, 2), (40, 10)], 44, 1672, navy)
    both(lambda X, s: rope([(X(23), y, 32) for y in range(40, 1680, 20)], 11.5, hemp))
    for y in (70, 462, 855, 1248, 1638):
        both(lambda X, s: bar(min(X(4), X(42)), y - 15, max(X(4), X(42)), y + 15, 10, 47, 4, brass_, 4)); rivets([(x, y + d, 47) for x in (23, W - 23) for d in (-7.5, 7.5)], 3.2, brass_)
    rivets([(x, 17, 91) for x in np.linspace(34, W - 34, 24)], 3.6, navy); rivets([(x, 1785.5, 92) for x in list(np.linspace(28, 352, 9)) + list(np.linspace(W - 352, W - 28, 9))], 3.8, brass_)
    hatch(M, slope=10); spokes(620, 1723, 30, 8, M, surf('teak', '#7A4220', .35, coat=.8, vary=.3, vscale=6, bump=(('brushX', 60, .2),), cavity=('#20100a', .8, 8)), knobs=True, thick=5, plate_r=46)
    both(lambda X, s: rivets([(X(x), y, 102) for x in (446, 482, 518, 554) for y in (1697, 1752)], 3.4, brass_))
    warm = glow('#ffc24e', 2.3, dome='#b84000')
    def port(X, s):                                                                         # lit portholes and a swag of rope
        for x in (118, 282):
            turn(X(x), 1738, [(31, 50), (31, 82, 4), (26, 88, 4), (21, 84, 3), (20, 66)], brass_, 72); turn(X(x), 1738, [(21 * math.sin(t), 62 + 17 * math.cos(t)) for t in np.linspace(1.5, .05, 12)], warm, 48, cap=True); lamp(X(x), 1738, 104, 1, '#ffae40', 12)
            rivets([(X(x) + 26.8 * math.cos(a), 1738 + 26.8 * math.sin(a), 86.5) for a in np.arange(6) * math.tau / 6 + .5], 2.3, brass_); tube([(X(x), 1718, 84), (X(x), 1758, 84)], 1.8, brass_, 8); tube([(X(x) - 20, 1738, 84), (X(x) + 20, 1738, 84)], 1.8, brass_, 8)
        for a, b in ((36, 200), (200, 364)): rope([(X(a + (b - a) * t), 1696 + 7 * math.sin(t * math.pi), 82) for t in np.linspace(0, 1, 24)], 5.6, hemp)
        for x in (36, 200, 364): turn(X(x), 1696, [(10, 60), (10, 90, 3), (4, 97, 3), (1, 97)], brass_, 32, cap=True)
    both(port)

def desert():
    clay = surf('clay', '#A3431F', .8, vary=.16, vscale=4, bump=(('noise', 14, .25), ('noise', 110, .35)), cavity=('#5a2413', .85, 14), edge=('#DE9A6C', .8, 0, 3.5, .8), spec=.3); pale = surf('pale', '#DDA878', .8, vary=.12, vscale=5, bump=(('noise', 90, .35),), cavity=('#7a3a1e', .9, 12), edge=('#f5d0a4', .8, 0, 3, .6), spec=.3)
    ham = surf('hammered', '#EBAE48', .17, 1, vary=.07, bump=(('hammer', 7, .6), ('noise', 60, .04)), cavity=('#3c1d0c', .85, 9)); fine = surf('fine', '#EBAE48', .17, 1, vary=.07, bump=(('hammer', 11, .4),), cavity=('#3c1d0c', .85, 9))
    teal = surf('tile', '#034955', .08, coat=1, vary=.28, vscale=7, bump=(('orange', 8, .3),), cavity=('#04282c', .7, 9)); M = dict(body=clay, trim=ham, bezel=fine, band=ham, dark=mat('dark', '#1a0c0a', .6), door=ham, plate=teal)
    studio('#5b8fd0', '#ffe9c4', '#b5622c', [(-50, 48, 40, 50, 5, '#fff6e2', 8), (55, 20, 30, 50, 8, '#ffb469', 2.2), (0, 80, 120, 18, 6, '#ffffff', 2.4), (100, 0, 40, 60, 12, '#ff9a4a', 1.5), (0, 44, 150, 14, 3, '#fff0d8', 3), (-16, 16, 18, 14, 3, '#fff3dc', 3.5), (22, -4, 20, 16, 5, '#7a3410', -.55)], .85)
    sun(-36, 50, 5, '#ffe6bd', .012); card(1540, 1300, 800, 500, '#ff9c50', 450, 1000, 1400); card(-260, 300, 900, 500, '#fff2d8', 400, 200, 500)
    shell(M)
    column([(5, 0), (5.5, 38, 4), (11, 44, 4), (14, 30, 2), (33, 30, 2), (36, 42, 3), (40, 38, 3), (40, 10)], 44, 1672, clay)
    tri = lambda: plate([(-9, -8.5), (9, 0), (-9, 8.5)], -6, 12, 2, pale)                   # carved teeth down the pillars
    ys = [y for y in np.arange(112, 1620, 21.4) if all(abs(y - q) > 32 for q in (465, 861, 1257))]
    copies(tri, [(x, y, 30, 0 if x < 600 else math.pi, 1) for y in ys for x in (23.5, W - 23.5)])
    for y in (72, 465, 861, 1257, 1634):
        both(lambda X, s: bar(min(X(3.5), X(42)), y - 20, max(X(3.5), X(42)), y + 20, 10, 48, 5, ham, 5)); both(lambda X, s: plate([(X(23) + 10 * math.cos(a), y + 13 * math.sin(a)) for a in np.arange(4) * math.pi / 2], 44, 54, 2.5, teal)); both(lambda X, s: sweep([(X(23) + 10 * math.cos(a), y + 13 * math.sin(a)) for a in np.arange(4) * math.pi / 2], [(0, 44), (.5, 54, 1.5), (3, 54, 1.5), (3.5, 44)], fine))
    hatch(M, slope=40)
    R = 41; star = []
    for k in range(16): a = k / 16 * math.tau - math.pi / 2; r = R if k % 2 == 0 else R * .765; star.append((620 + r * math.cos(a), 1722 + r * math.sin(a)))
    plate(star, 95, 112, 3, teal, 25); sweep(star, [(-4, 105), (-3.5, 118, 2), (1, 118, 2), (1.5, 95)], fine, sharp=25); turn(620, 1722, [(25, 105), (25, 122, 3), (19, 125, 3), (17, 117, 2), (10, 117, 2), (8, 130, 5), (1, 133)], fine, 48, cap=True)
    for k in range(8): a = k / 8 * math.tau; turn(620 + 31 * math.cos(a + .39), 1722 + 31 * math.sin(a + .39), [(3, 105), (3, 116, 2), (1, 117)], fine, 12, cap=True)
    turns = [x for x in np.linspace(40, W - 40, 30)]; copies(lambda: plate([(6.5 * math.cos(a), 6.5 * math.sin(a)) for a in np.arange(4) * math.pi / 2], -2, 5, 2, fine), [(x, 17.5, 91, 0, 1) for x in turns])   # brass lozenges along the ledge
    def arcade(X, s):                                                                       # pointed arches with glazed tile behind
        for i in range(5):
            x, w, y1, y0 = 58 + i * 69, 24, 1768, 1722; o = [(x - w, y1)] + [(x - w, y0)]
            for t in np.linspace(0, 1, 9)[1:]: a = math.pi + t * math.acos(.25) ; o.append((x - w + 2 * w * (2/3) * (1 + math.cos(a)) * 1, y0 + 2 * w * (2/3) * math.sin(a)))
            k = (x - o[-1][0]); left = [(px + k * ((y1 - py) / (y1 - o[-1][1])) ** 2, py) for px, py in o]; out = left + [(2 * x - px, py) for px, py in left[::-1][1:]]
            out = [(X(a), b) for a, b in out]; A = sum(out[j-1][0] * out[j][1] - out[j][0] * out[j-1][1] for j in range(len(out))); out = out if A > 0 else out[::-1]
            plate(out, 60, 67.5, .2, teal); sweep(out, [(-1, 62), (-.5, 80, 2.5), (5, 80, 3), (7, 64)], pale)
        copies(lambda: plate([((9.5 if k % 2 == 0 else 5.2) * math.cos(k * math.pi / 8), (9.5 if k % 2 == 0 else 5.2) * math.sin(k * math.pi / 8)) for k in range(16)], -2, 5, 1.4, fine, 25), [(X(58 + i * 69), 1738, 67.5, 0, 1) for i in range(5)])
        for i in range(6): x = 23.5 + i * 69; turn(X(x), 1704, [(5, 60), (5, 76, 3), (1, 79)], fine, 20, cap=True)
    both(arcade)

def barnacle(x, y, h, r, tilt, m, inner, rnd):
    n = rnd.choice((9, 11, 13)); ph = rnd.random() * 6; f = lambda a, q, z: (q * (1 + .1 * abs(math.sin(n * a / 2 + ph)) - .05 + .05 * math.sin(2 * a + ph)), z)
    a = turn(0, 0, [(r, -3), (r * .96, r * .12, r * .1), (r * .72, r * .55), (r * .5, r * .95, r * .08), (r * .4, r * .93, r * .05), (r * .36, r * .55)], m, 48, f, sharp=70); b = turn(0, 0, [(r * .4, r * .58), (1, r * .5)], inner, 24, cap=True)
    c = [plate([(-r * .3, r * .03 * s), (-r * .06, r * .2 * s), (r * .28, r * .03 * s)][::s], r * .5, r * .72, r * .03, m) for s in (1, -1)]
    for o in [a, b] + c:
        o.data.transform(__import__('mathutils').Matrix.Translation(-Vector(P(0, 0, 0)))); o.location = P(x, y, h); o.rotation_euler = (tilt[1], rnd.random() * 6, tilt[0])

def deepsea():
    cop = surf('copper', '#F08A5A', .22, 1, vary=.1, vscale=3, spots=('#2F8878', .24, 1.7, .7, .05), cavity=('#1F7468', 1, 14), edge=('#FFB48A', .16, 1, 3, .95), bump=(('orange', 3, .2), ('noise', 40, .1)))
    pat = surf('patina', '#1F7065', .55, .25, vary=.25, vscale=4, spots=('#63B09C', .3, 3, .8, 0), cavity=('#0b3a3a', .85, 12), edge=('#FF9F6E', .2, 1, 3.5, 1), bump=(('noise', 24, .35), ('noise', 90, .2))); pol = surf('polished', '#F59262', .17, 1, vary=.06, spots=('#2F8878', .08, 3, .7, .05), cavity=('#1F7468', 1, 7), bump=(('orange', 4, .3),))
    shellm = surf('barnacle', '#D9D2BE', .75, vary=.2, vscale=9, bump=(('noise', 60, .5),), cavity=('#5d6a5c', .8, 9), spec=.3); dk = mat('dark', '#05131a', .5); M = dict(body=pat, trim=cop, bezel=pol, band=cop, dark=dk, door=pat, plate=pat)
    studio('#9ff5ee', '#1f8f9c', '#04202c', [(-20, 72, 90, 34, 10, '#d8fff6', 4.5), (-62, 30, 20, 70, 5, '#8ff2ec', 2.4), (-34, 36, 7, 70, 3, '#c8fff6', 2.6), (50, 28, 24, 60, 8, '#4fc7d8', 1.8), (100, -10, 40, 50, 12, '#ff9a5a', 1.2), (0, 40, 150, 12, 3, '#e6fff6', 2.6), (0, 0, 80, 22, 8, '#ffc09a', .55)], .95, 14)
    sun(-20, 58, 2.4, '#bffcf0', .12); card(200, -400, 700, 900, '#b8fff2', 500, 400, 400); card(1500, 1500, 700, 380, '#ffb07a', 300, 1000, 1600)
    shell(M)
    column([(5, 0), (5, 22, 3), (10, 26, 2), (12, 24, 1), (16, 40, 7), (23, 47, 8), (31, 40, 7), (35, 24, 1), (37, 28, 2), (40, 24, 2), (40, 0)], 44, 1672, cop)
    for y in (76, 470, 866, 1262, 1634):
        for d in (-15, 15): column([(3.5, 0), (3.5, 46, 4), (13, 54, 6), (23, 57, 6), (34, 54, 6), (42, 46, 4), (42, 0)], y + d - 5.5, y + d + 5.5, cop)
        column([(5, 0), (5, 42, 4), (23, 50, 8), (41, 42, 4), (41, 0)], y - 12, y + 12, pat); bolts([(x, y, 49) for x in (23, W - 23)], 6.4, pol)
    bolts([(x, 17.5, 91) for x in np.linspace(40, W - 40, 13)], 5.4, pol); hatch(M, slope=18)
    turn(620, 1722, [(44.5, 90), (44.5, 112, 4), (39, 117, 3), (36, 108)], pol, 96); spokes(620, 1722, 27, 6, M, pol, h=113, thick=5.4, plate_r=39, hub=10)
    both(lambda X, s: bolts([(X(x), y, 102) for x in (424, 482, 540) for y in (1724,)], 7, pol))
    def side(X, s):
        sweep(rrect(min(X(30), X(366)), 1696, max(X(30), X(366)), 1768, 16), [(-1, 62), (-.5, 76, 3), (7, 76, 3), (8, 62)], cop); bolts([(X(x), y, 66) for x in (50, 345) for y in (1711, 1753)], 5.5, pol)
        cx = X(198); turn(cx, 1732, [(40, 60), (40, 84, 5), (31, 92, 5), (27, 86, 3), (26, 74)], cop, 96); turn(cx, 1732, [(27 * math.sin(t), 66 + 18 * math.cos(t)) for t in np.linspace(1.5, .05, 12)], glow('#8ffff0', 1.5, dome='#0c8f8c'), 64, cap=True)
        for d in (-9, 9): tube([(cx + d, 1708, 89), (cx + d, 1756, 89)], 2.6, cop, 10)
        rivets([(cx + 35.5 * math.cos(a), 1732 + 35.5 * math.sin(a), 88) for a in np.arange(8) * math.tau / 8 + .39], 2.6, pol)
        for d in (-1, 1): bolts([(cx + d * 78, 1732, 66)], 9, pol)
    both(side)
    r = random.Random(11)
    for x, y, h, q in ((26, 1758, 74, 19), (52, 1778, 92, 14), (20, 1726, 68, 13), (48, 1744, 68, 9), (74, 1784, 92, 8), (1210, 1676, 96, 13), (1191, 1684, 90, 9), (1218, 1652, 52, 9), (1207, 26, 90, 11), (1224, 40, 78, 8), (1188, 32, 86, 7), (22, 1180, 46, 9), (29, 1198, 44, 6), (1166, 1786, 92, 11), (1188, 1781, 92, 7)):
        barnacle(x, y, h, q, ((x - 620) / 620 * .25 * (1 if x > 900 or x < 300 else 0), -.1), shellm, dk, r)

def moon():
    cer = surf('ceramic', '#E9EAEE', .22, coat=1, vary=.02, bump=(('orange', 3, .06),), cavity=('#5b6072', .55, 8)); ti = surf('titanium', '#9FA1AD', .2, 1, vary=.03, roughvary=.1, bump=(('brushX', 110, .12),), cavity=('#15161d', .8, 8)); tz = surf('titaniumZ', '#9FA1AD', .2, 1, vary=.03, roughvary=.1, bump=(('brushZ', 110, .12),), cavity=('#15161d', .8, 8)); blue = surf('anodised', '#5A6FC0', .24, 1, vary=.2, vscale=1.2, bump=(('brushX', 110, .2),), cavity=('#0b0d1c', .8, 8))
    org = surf('orange', '#F0662A', .3, coat=.8, cavity=('#5a1c08', .6, 7)); dk = mat('dark', '#0a0b12', .45); M = dict(body=cer, trim=ti, bezel=ti, band=tz, dark=dk, door=cer, plate=dk)
    studio('#05060c', '#0a0c18', '#5a5c66', [(-52, 36, 34, 60, 3, '#ffffff', 7), (54, 26, 34, 40, 4, '#4a7dff', 2.6), (0, 74, 110, 16, 4, '#dfe8ff', 2.6), (100, 20, 30, 60, 8, '#8fb0ff', 1.6), (-100, 10, 20, 60, 5, '#ffffff', 2), (0, 44, 150, 12, 1.5, '#ffffff', 3.4), (0, 2, 70, 26, 8, '#b4c0e0', .9)], .9, 3)
    sun(-44, 42, 4.6, '#fffaf0', .006); card(1540, 400, 800, 480, '#5d8cff', 450, 1000, 600); card(-240, 400, 900, 380, '#ffffff', 300, 200, 600)
    shell(M)
    column([(5, 0), (5, 30, 3), (9, 34, 2), (11, 20, 1), (36, 20, 1), (37, 32, 2), (40, 30, 2), (40, 0)], 44, 1672, tz)
    cuts = [44, 258, 472, 686, 900, 1114, 1328, 1542, 1676]
    for a, b in zip(cuts, cuts[1:]): both(lambda X, s: plate(rrect(min(X(10), X(36.5)), a + 2.5, max(X(10), X(36.5)), b - 2.5, 6), 16, 43, 6, cer))
    for y in cuts[1:-1]:
        both(lambda X, s: bar(min(X(3.5), X(41)), y - 11, max(X(3.5), X(41)), y + 11, 10, 47, 3, ti, 4)); bolts([(x, y, 46) for x in (22.5, W - 22.5)], 4.6, ti)
    for y in (58, 1652): both(lambda X, s: bar(min(X(3.5), X(42)), y - 9, max(X(3.5), X(42)), y + 9, 10, 48, 3, ti, 4)); rivets([(X(x), y, 48) for X in (lambda x: x, lambda x: W - x) for x in (13, 32)], 2.6, ti)
    rivets([(x, 17, 91) for x in np.linspace(70, W - 70, 9)], 3, ti, .3)
    hatch(M, glow('#ff5a14', .75, (1768, 1797)), slope=14)
    turn(620, 1722, [(46, 90), (46, 114, 3), (38, 118, 3), (36, 108)], ti, 96); turn(620, 1722, [(37, 108), (1, 108)], dk, 64, cap=True)
    both(lambda X, s: [bar(min(X(a), X(a + 2.5)), 1689, max(X(a), X(a + 2.5)), 1758, 90, 102.4, .1, dk) for a in (492, 548)]); bolts([(x, y, 102) for x in (436, W - 436) for y in (1701, 1749)] + [(x, 1725, 102) for x in (520, W - 520)], 4.4, ti)
    for k in range(3):                                                                      # three-armed airlock handle
        a = k / 3 * math.tau - math.pi / 2; c, q = math.cos(a), math.sin(a); o = [(-5, -4.5), (31, -6.5), (35, 0), (31, 6.5), (-5, 4.5)]; plate([(620 + x * c - y * q, 1722 + x * q + y * c) for x, y in o], 108, 124, 3, cer)
    turn(620, 1722, [(13, 108), (13, 128, 3), (8, 131, 2), (7, 127), (1, 127)], org, 48, cap=True)
    def side(X, s):
        for a, b in ((20, 132), (138, 250), (256, 374)): plate(rrect(min(X(a), X(b)), 1694, max(X(a), X(b)), 1770, 9), 60, 78, 4, cer)
        for k in range(4): sweep(rrect(min(X(160), X(228)), 1707 + k * 14, max(X(160), X(228)), 1714 + k * 14, 3.4), [(-3, 76), (-1, 76), (0, 81, 1.5), (2.5, 81, 1.5), (3, 76)], ti); bar(min(X(160), X(228)), 1707 + k * 14, max(X(160), X(228)), 1714 + k * 14, 70, 78.6, .1, dk, 3.4)
        bolts([(X(x), y, 78) for x in (32, 120, 268, 362) for y in (1706, 1758)], 4.2, ti)
        turn(X(76), 1732, [(25, 74), (25, 86, 3), (19, 89, 3), (17, 80)], ti, 72); turn(X(76), 1732, [(18 * math.sin(t), 74 + 12 * math.cos(t)) for t in np.linspace(1.5, .05, 12)], glow('#7db2ff', 1.5, dome='#0e35b8') if s < 0 else glow('#ff9a50', 1.5, dome='#c42c04'), 48, cap=True)
        bar(min(X(286), X(344)), 1727, max(X(286), X(344)), 1737, 74, 82, 2, blue, 4)
        for k in range(4): x = X(284) + s * -k * 0; plate([(X(290 + k * 15), 1749), (X(298 + k * 15), 1749), (X(292 + k * 15), 1760), (X(284 + k * 15), 1760)][::-s], 76, 80, 1, org)
    both(side)

# ---------- pictures ----------
# a breath of light around every lamp: (x, y, reach, colour, strength)
HALO = {'harbour': [(x, 1738, 46, '#ff9a3c', .5) for x in (118, 282, W - 118, W - 282)], 'deepsea': [(x, 1732, 50, '#4fe8dc', .34) for x in (198, W - 198)],
        'moon': [(76, 1732, 40, '#4a86ff', .36), (W - 76, 1732, 40, '#ff6a2a', .36), (620, 1786, 60, '#ff6a20', .2)]}

def clean(path, out, halo=()):
    """Exact edges: nothing at all inside the window, fully solid right up to it."""
    a = np.asarray(Image.open(path).convert('RGBA')).copy(); k = a.shape[1] / W; x0, y0, x1, y1 = [round(v * k) for v in (IX0, IY0, IX1, IY1)]
    a = shine(a, halo, k)
    if a.shape[:2] == (H, W): ring = a[y0-3:y1+3, x0-3:x1+3, 3]; ring[:] = np.where(ring > 0, 255, 0)
    a[y0:y1, x0:x1] = 0; Image.fromarray(a).save(out, **({'quality': 92, 'method': 6, 'alpha_quality': 100} if out.endswith('.webp') else {})); print('SAVED', out, flush=True)

def shine(a, halo, k, at=(0, 0)):
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]; c = a[..., :3].astype(float) / 255
    for x, y, r, co, st in halo:
        g = st * np.exp(-(((xx / k + at[0] - x) ** 2 + (yy / k + at[1] - y) ** 2) / r ** 2) ** .75)[..., None]; c = 1 - (1 - c) * (1 - g * np.array([int(co[i:i+2], 16) / 255 for i in (1, 3, 5)]))
    a[..., :3] = (np.clip(c, 0, 1) * 255 + .5).astype(np.uint8); return a

def shoot(name, out, crop=None):
    s = bpy.context.scene; r = s.render; camera(P(620, 900, 2000), P(620, 900), ortho=H / U); tmp = f'/tmp/sandbank-test/{name}.raw.png'; os.makedirs('/tmp/sandbank-test', exist_ok=True)
    if crop: x, y, w, h = crop; r.resolution_percentage = 100; r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x = x / W, (x + w) / W; r.border_min_y, r.border_max_y = 1 - (y + h) / H, 1 - y / H
    r.filepath = tmp; t = time.time(); bpy.ops.render.render(write_still=True); print(f'RENDERED {name} in {time.time() - t:.0f}s', flush=True)
    if crop: Image.fromarray(shine(np.asarray(Image.open(tmp).convert('RGBA')).copy(), HALO.get(name, ()), 1, crop[:2])).save(out)
    else: clean(tmp, out, HALO.get(name, ())); os.remove(tmp)

def glass_():
    """Only what the pane reflects, as white with alpha: a tall window, a soft strip, and light in the ground edge."""
    s = scene(W, H, 32, True, look='None'); s.view_settings.view_transform = 'Standard'; m = mat('pane', '#ffffff', .035, 1); n = 48; L = []
    for i in range(n + 1):                                                                  # very slightly domed, so reflections bend
        v = i / n * 2 - 1; L.append([P(620 + u * 556, 856 + v * 784, 60 * (1 - u * u) * .9 + 90 * (1 - v * v)) for u in np.linspace(-1, 1, n + 1)])
    strip(L, m, False); sweep(rrect(IX0, IY0, IX1, IY1), [(-14, 2), (-12, 1), (-7, -1, 2), (-2, -8, 2), (0, -16)], m)
    panes = [(-25 + 8.6 * i, 11 + 13.5 * j, 7.4, 12, .45, '#ffffff', .05 + .035 * j) for i in range(2) for j in range(3)]
    studio('#000000', '#000000', '#000000', panes + [(17, 8, 2.2, 70, .7, '#ffffff', .10), (21, 8, .9, 70, .5, '#ffffff', .07), (-75, 30, 50, 70, 8, '#fff6e4', 1.1), (60, 20, 24, 60, 6, '#ffffff', .6), (0, 75, 160, 30, 6, '#ffffff', 1.0), (0, -60, 120, 20, 8, '#ffffff', .3)])
    camera(P(620, 900, 2000), P(620, 900), ortho=H / U); tmp = '/tmp/sandbank-test/glass.raw.png'; s.render.filepath = tmp; bpy.ops.render.render(write_still=True)
    a = np.asarray(Image.open(tmp).convert('RGBA')).astype(float) / 255; k = a.shape[1] / W; l = a[..., :3].max(-1) ** 2.2 * a[..., 3]; o = np.ones(a.shape); o[..., :3] = np.where(l[..., None] > .004, a[..., :3] / np.maximum(a[..., :3].max(-1, keepdims=True), 1e-4), 1); o[..., 3] = np.clip(l * 1.4, 0, .6)
    x0, y0, x1, y1 = [round(v * k) for v in (IX0, IY0, IX1, IY1)]; q = np.zeros_like(o); q[y0:y1, x0:x1] = o[y0:y1, x0:x1]; out = os.path.join(ROOT, 'assets/vault/glass.webp') if FINAL else '/tmp/sandbank-test/vault-glass.png'
    Image.fromarray((q * 255 + .5).astype(np.uint8)).save(out, **({'quality': 88, 'method': 6} if FINAL else {})); print('SAVED', out, flush=True)

def main():
    arg = sys.argv[1:]; crop = next((tuple(map(int, a[5:].split(','))) for a in arg if a.startswith('crop=')), None); which = [a for a in arg if '=' not in a] or ['all']
    for w in (WORLDS if 'all' in which else [w for w in which if w in WORLDS]):
        s = scene(W, H, 64, True); globals()[w]()
        if crop and not FINAL: s.cycles.samples = 12
        shoot(w, f'/tmp/sandbank-test/vault-{w}-{crop[0]}-{crop[1]}.png' if crop else os.path.join(ROOT, f'assets/vault/frame-{w}.webp') if FINAL else f'/tmp/sandbank-test/vault-{w}.png', crop)
    if 'all' in which or 'glass' in which: glass_()
    if FINAL and not crop: json.dump({'size': [W, H], 'inside': list(IN), 'ledge': LEDGE, 'hatch': list(MOUTH)}, open(os.path.join(ROOT, 'assets/vault/frames.json'), 'w'))

if __name__ == '__main__': main()
