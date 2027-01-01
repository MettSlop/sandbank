"""The small precious things: vault treasures, tool and map icons, the logo, the app icon.
tools/blender/run.sh tools/blender/things.py [name ...]     no name = everything
Screen plane is XY, +Z looks at you. display.ttf is assets/font/display.woff2 unpacked (Blender can't read woff2)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import numpy as np, random
from PIL import ImageFilter, ImageDraw, ImageChops
FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'display.ttf')
BRASS, CREAM, INK, SEA, CORAL = '#C9973F', '#FFF3DC', '#2B2138', '#1E7F8C', '#F2644B'
SANDS = {'coral': ['#c23a2b', '#f2644b', '#ff9a7c'], 'sun': ['#c98a12', '#ffc63a', '#ffe58a'], 'sea': ['#12788a', '#27b5c4', '#8be6ea'],
         'violet': ['#5a3aa6', '#8d63e0', '#c3a4ff'], 'green': ['#3d8a2e', '#74c84a', '#bdf08a'], 'white': ['#c9bda6', '#f5ecd8', '#ffffff']}

# ---------------------------------------------------------------- studio
def studio(strength=1.0):
    """A painted beach studio for metal to mirror: warm softbox top left, cool strip right, sea line, sand below."""
    W, H = 1024, 512; u, v = np.meshgrid((np.arange(W) + .5) / W, (np.arange(H) + .5) / H)
    p = -(u - .5) * 2 * np.pi; z = np.sin((v - .5) * np.pi); r = np.cos((v - .5) * np.pi); x, y = r * np.cos(p), r * np.sin(p)
    c = lambda h: np.array(lin(h)[:3]); S = lambda a, b, t: (lambda k: k * k * (3 - 2 * k))(np.clip((t - a) / (b - a), 0, 1))[..., None]
    def box(d, w, h, soft=.12):
        d = np.array(d, float); d /= np.linalg.norm(d); rt = np.cross([0, 1, 0], d); rt /= np.linalg.norm(rt); up = np.cross(d, rt)
        f = x * d[0] + y * d[1] + z * d[2]; f2 = np.maximum(f, 1e-3)
        a, b = (x * rt[0] + y * rt[1] + z * rt[2]) / f2, (x * up[0] + y * up[1] + z * up[2]) / f2
        return S(w + soft, w - soft, np.abs(a)) * S(h + soft, h - soft, np.abs(b)) * (f > 0)[..., None]
    img = c('#ffdca8') * .75 + (c('#5aa6c4') * .55 - c('#ffdca8') * .75) * S(.0, .8, y)
    img = img + (c('#d8ab6a') * .6 - img) * S(.02, -.05, y); img = img + (c('#54403a') * .3 - img) * S(-.3, -.95, y)
    img = img + (c('#4a2a1c') * .22 - img) * S(.10, .04, y) * S(-.06, .0, y)
    img = img + box((-.55, .75, .55), .55, .42) * c('#fff0d2') * 9 + box((.95, .12, .25), .16, .8) * c('#e2f4ff') * 5
    img = img + box((.1, .9, -.5), .9, .25) * c('#ffe6c0') * 4 + box((-.9, -.25, .1), .14, .5) * c('#ffe2b0') * 2.0
    img = img + box((.2, -.62, .7), .9, .2, .25) * c('#ffd9a0') * 1.5 + box((-.1, .22, 1), 1.1, .16, .2) * c('#fff0d8') * .9
    px = np.ones((H, W, 4), np.float32); px[..., :3] = img
    im = bpy.data.images.new('studio', W, H, float_buffer=True); im.colorspace_settings.name = 'Linear Rec.709'; im.pixels.foreach_set(px.ravel()); im.update(); im.pack()
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; n, l = w.node_tree.nodes, w.node_tree.links
    t = n.new('ShaderNodeTexEnvironment'); t.image = im; l.new(t.outputs[0], n['Background'].inputs[0]); n['Background'].inputs[1].default_value = strength

def stage(w, h, view, samples=96, env=.85, sun=2.3, cam=(0, 0, 20), exposure=0):
    """Scene with a straight-on camera that sees `view` units across the longer side."""
    s = scene(w, h, samples, True, exposure=exposure); s.view_settings.view_transform = 'Khronos PBR Neutral'; s.view_settings.look = 'None'   # keeps enamel and sand as bright as they are
    s.render.resolution_percentage = 100 if FINAL else 50
    camera(cam, (0, 0, 0), ortho=view); studio(env)
    light('SUN', (-5, 8, 9), energy=sun, color='#ffe2b0', size=math.radians(6)); light('AREA', (7, -2, 6), energy=70, color='#bfe6f2', size=4)
    return s

def bounds():
    """Screen box (low corner, high corner) of everything that renders."""
    dg = bpy.context.evaluated_depsgraph_get(); lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    for o in bpy.context.scene.objects:
        if o.type != 'MESH' or o.hide_render: continue
        e = o.evaluated_get(dg); me = e.data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v)
        if len(v): w = v.reshape(-1, 3) @ np.array(e.matrix_world.to_3x3()).T + np.array(e.matrix_world.translation); lo, hi = np.minimum(lo, w.min(0)), np.maximum(hi, w.max(0))
    return lo[:2], hi[:2]

def frame():
    """Aim the camera so the object just fills the picture."""
    lo, hi = bounds(); s = bpy.context.scene; (w, h), (W, H) = hi - lo, (s.render.resolution_x, s.render.resolution_y); c = s.camera; c.location.x, c.location.y = (lo + hi) / 2; c.data.ortho_scale = 1.03 * (max(w, h * W / H) if W >= H else max(h, w * H / W))

def shot(path, size, pad=2, halo=.5, crop=True, stretch=.06, post=None):
    """Render, crop to what's there, fit into size, put a thin soft dark edge behind it so it stands out on any sand."""
    s = bpy.context.scene; out = os.path.join(ROOT, path) if FINAL else '/tmp/sandbank-test/things/' + os.path.basename(path).rsplit('.', 1)[0] + '.png'
    os.makedirs(os.path.dirname(out), exist_ok=True); tmp = f'/tmp/sandbank-test/things/{os.path.basename(path)}.{os.getpid()}.png'; os.makedirs(os.path.dirname(tmp), exist_ok=True)
    s.render.filepath = tmp; t = time.time(); crop and frame(); bpy.ops.render.render(write_still=True); im = Image.open(tmp).convert('RGBA'); os.remove(tmp)
    if crop:
        im = im.crop(im.getchannel('A').point(lambda a: 255 if a > 24 else 0).getbbox()); size = (size[0], size[1] or round((size[0] - 2 * pad) * im.height / im.width) + 2 * pad); W, H = size[0] - 2 * pad, size[1] - 2 * pad
        kx, ky = W / im.width, H / im.height; k = min(kx, ky); print(f'  {os.path.basename(path)}: fills {k/kx:.2f} x {k/ky:.2f}')
        im = im.resize((round(im.width * min(kx, k * (1 + stretch))), round(im.height * min(ky, k * (1 + stretch)))), Image.LANCZOS)
        c = Image.new('RGBA', size); c.paste(im, ((size[0] - im.width) // 2, (size[1] - im.height) // 2)); im = c
    elif im.size != tuple(size): im = im.resize(size, Image.LANCZOS)
    if post: im = post(im)
    if halo:
        a = im.getchannel('A'); g = ImageChops.lighter(a, a.filter(ImageFilter.GaussianBlur(pad * .9)).point(lambda v: min(255, int(v * 1.9 * halo))))
        b = Image.new('RGBA', im.size, (26, 16, 30, 0)); b.putalpha(g); im = Image.alpha_composite(b, im)
    im.save(out, **({'quality': 92, 'method': 6} if out.endswith('.webp') else {})); print(f'RENDERED {out} {im.size} in {time.time() - t:.0f}s', flush=True)

# ---------------------------------------------------------------- materials
def gold(rough=.4): return mat('gold', '#F4C254', max(rough, .4), 1, bump=.06, bump_scale=9, vary=.05)          # satin, never a mirror
def soft(name, c, rough=.6):
    """Matte paint or plastic: the house style for everything near the picture."""
    m = mat(name, c, rough, bump=.05, bump_scale=30); m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .25; return m
def enamel(c=CREAM): return soft('enamel' + c, c, .5)
def grains(name, tones, scale=60):
    """Real sand: every grain its own shade and its own little bump."""
    m = bpy.data.materials.new('grains-' + name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']; b.inputs['Roughness'].default_value = .75
    tc, v, rp, u, sx = n.new('ShaderNodeTexCoord'), n.new('ShaderNodeTexVoronoi'), n.new('ShaderNodeValToRGB'), n.new('ShaderNodeBump'), n.new('ShaderNodeSeparateColor')
    v.inputs['Scale'].default_value = scale; l.new(tc.outputs['Object'], v.inputs['Vector']); l.new(v.outputs['Color'], sx.inputs[0]); l.new(sx.outputs[0], rp.inputs[0])
    e = rp.color_ramp.elements; e[0].position, e[0].color = .0, lin(tones[0]); e[1].position, e[1].color = 1, lin(tones[2]); x = e.new(.4); x.color = lin(tones[1]); x = e.new(.75); x.color = lin(tones[1])
    l.new(rp.outputs[0], b.inputs['Base Color']); u.invert = True; u.inputs['Strength'].default_value = .7; u.inputs['Distance'].default_value = 1.2 / scale; l.new(v.outputs['Distance'], u.inputs['Height']); l.new(u.outputs[0], b.inputs['Normal'])
    b.inputs['Emission Color'].default_value = lin(tones[1]); b.inputs['Emission Strength'].default_value = .06
    return m

# ---------------------------------------------------------------- shapes
def shape(outlines, depth, bevel, m, z=0, seg=5, smooth=False, rim=False, inset=0):
    """Extrude closed 2D outlines (holes are outlines inside). The bevel stays inside the outline. rim = only the wall."""
    cu = bpy.data.curves.new('shape', 'CURVE'); cu.dimensions = '2D'; cu.fill_mode = 'NONE' if rim else 'BOTH'; cu.extrude = max(depth / 2 - bevel, 0); cu.bevel_depth = bevel; cu.bevel_resolution = seg; cu.offset = 0 if rim else -bevel - inset
    for pts in outlines:
        sp = cu.splines.new('BEZIER' if smooth else 'POLY'); P = sp.bezier_points if smooth else sp.points; P.add(len(pts) - 1)
        for q, (x, y) in zip(P, pts):
            q.co = (x, y, 0) if smooth else (x, y, 0, 1)
            if smooth: q.handle_left_type = q.handle_right_type = 'AUTO'
        sp.use_cyclic_u = True; sp.resolution_u = 16
    return mesh(cu, m, (0, 0, z))

def mesh(cu, m, loc=(0, 0, 0), angle=40):
    o = bpy.data.objects.new('o', cu); bpy.context.collection.objects.link(o); o.location = loc; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.convert(target='MESH'); o = bpy.context.object; o.data.materials.clear()
    if m: o.data.materials.append(m)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle)); return o

def rod(pts, r, m, z=None, taper=None):
    """Round tube through points, optional radius per point."""
    cu = bpy.data.curves.new('rod', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 8; cu.use_fill_caps = True; sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1); sp.resolution_u = 16
    for i, (q, p) in enumerate(zip(sp.bezier_points, pts)):
        q.co = p if len(p) == 3 else (*p, 0); q.handle_left_type = q.handle_right_type = 'AUTO'; q.radius = taper[i] if taper else 1
    return mesh(cu, m, (0, 0, z or 0), 60)

def ball(r, loc, m, scale=(1, 1, 1), rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=r, location=loc, rotation=rot); o = bpy.context.object; o.scale = scale; return put(o, m)

def blob(parts, m, voxel=.03, smooth=8):
    """Melt parts into one organic body."""
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); o = bpy.context.object; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    a = o.modifiers.new('r', 'REMESH'); a.mode = 'VOXEL'; a.voxel_size = voxel; a.use_smooth_shade = True; b = o.modifiers.new('s', 'SMOOTH'); b.factor = .5; b.iterations = smooth; return put(o, m)

def group(objs, rot=(0, 0, 0), loc=(0, 0, 0), scale=1):
    e = bpy.data.objects.new('g', None); bpy.context.collection.objects.link(e)
    for o in objs:
        if o.parent is None: o.parent = e
    e.rotation_euler = [math.radians(a) for a in rot]; e.location = loc; e.scale = (scale,) * 3; bpy.context.view_layer.update(); return e

def arc(r, a, b, n=40, cx=0, cy=0): return [(cx + r * math.cos(math.radians(a + (b - a) * i / n)), cy + r * math.sin(math.radians(a + (b - a) * i / n))) for i in range(n + 1)]
def circle(r, cx=0, cy=0, n=96): return arc(r, 0, 360 * (n - 1) / n, n - 1, cx, cy)

def crab(m, z, k=1.0, cx=0, cy=0, up=1.0):
    """Pinch as a coin stamp: bold enough to read at 40 px."""
    P = lambda *a: [(cx + x * k, cy + y * k, z) for x, y in a]; o = [ball(1, (cx, cy - .1 * k, z), m, (.46 * k, .32 * k, .2 * up))]
    for s in (-1, 1):
        o += [rod(P((s * .3, -.08), (s * .58, .02), (s * .62, .22)), .075 * k, m)]
        o += [shape([[(cx + s * (.60 + x) * k, cy + (.44 + y) * k) for x, y in [(-.05, -.25), (.12, -.2), (.22, -.02), (.2, .2), (.06, .34), (.06, .08), (-.06, .06), (-.14, .28), (-.22, .1), (-.18, -.14)]]], .24 * up, .07 * k, m, z, smooth=True)]
        o += [rod(P((s * .36, y0), (s * .6, y0 - .03), (s * .74, y1)), .05 * k, m) for y0, y1 in ((-.16, -.3), (-.24, -.46), (-.32, -.6))]
        o += [rod(P((s * .14, .12), (s * .16, .3)), .045 * k, m), ball(.095 * k, (cx + s * .165 * k, cy + .36 * k, z + .03), m)]
    return o

# ---------------------------------------------------------------- treasures
def coin_parts():
    g = gold(.18); return [lathe([(0, -.14), (.9, -.14), (.985, -.1), (1, -.04), (1, .06), (.975, .125), (.93, .145), (.87, .145), (.83, .12), (.81, .05), (.79, .035)], m=g, seg=160), lathe([(.795, .036), (.5, .015), (0, .0)], m=mat('field', '#B5650F', .5, 1, bump=.15, bump_scale=40), seg=160)] + crab(g, .03, 1.02, 0, .0, .62)

def coin():
    stage(448, 448, 2.3); o = coin_parts()
    group(o, (-13, 9, 0)); shot('assets/vault/coin.webp', (192, 192), 4)

def pearl():
    stage(448, 448, 2.15, env=1); m = mat('pearl', '#F7E6E2', .36, 0, coat=.25, sss=.2); n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']
    lw, rp = n.new('ShaderNodeLayerWeight'), n.new('ShaderNodeValToRGB'); lw.inputs[0].default_value = .5; l.new(lw.outputs[1], rp.inputs[0]); e = rp.color_ramp.elements
    e[0].position, e[0].color = 0, lin('#fff6ec'); e[1].position, e[1].color = 1, lin('#6f5fc0')
    for p, c in ((.16, '#ffe3dc'), (.32, '#ffb3cf'), (.5, '#c9a6f2'), (.68, '#86c9f0'), (.84, '#7fe3cf')): e.new(p).color = lin(c)
    l.new(rp.outputs[0], b.inputs['Base Color']); ball(1, (0, 0, 0), m); shot('assets/vault/pearl.webp', (192, 192), 4)

def frustum(bw, bh, tw, th, d, bevel, m):
    v = [(s * bw / 2, t * bh / 2, 0) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [(s * tw / 2, t * th / 2, d) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    me = bpy.data.meshes.new('f'); me.from_pydata(v, [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]); o = bpy.data.objects.new('f', me); bpy.context.collection.objects.link(o)
    b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 6; b.harden_normals = True; return put(o, m)

def bar():
    stage(640, 400, 2.9); g = gold(.2); b = frustum(2.6, 1.3, 2.28, .8, 1.06, .08, g); b.rotation_euler = (math.radians(-90), 0, 0)   # lies on its wide side, top is +Y
    o = [b]; fz = .5; tilt = math.atan2(.25, 1.06)
    s = [shape([[(x * 1.0, y) for x, y in arc(.38, 90, 270, 24, -.56) + arc(.38, -90, 90, 24, .56)], [(x, y) for x, y in arc(.33, 90, 270, 24, -.56) + arc(.33, -90, 90, 24, .56)]], .1, .02, g), shape([arc(.38, 90, 270, 24, -.56) + arc(.38, -90, 90, 24, .56)], .05, .01, mat('field', '#B5650F', .42, 1, bump=.15, bump_scale=30))] + crab(g, .02, .6, 0, .02, .5)
    group(s, (-math.degrees(tilt), 0, 0), (0, .52, .535)); group(o + [s[0].parent], (27, 0, 0)); shot('assets/vault/bar.webp', (312, 168), 4)

def key():
    stage(400, 640, 2.75); g = gold(.2); en = enamel('#2A8C98')
    bow = [(.68 * math.sin(a) * (1 + .0 * math.cos(3 * a)), .62 * math.cos(a)) for a in [i / 120 * math.tau for i in range(120)]]
    o = [shape([bow, circle(.25, 0, .02)], .34, .09, g), shape([circle(.52), circle(.34, 0, .01)], .36, .02, en)]
    for p in o: p.location.y = .68
    sh = lathe([(0, 0), (.15, 0), (.15, 1.5), (.24, 1.52), (.24, 1.64), (.17, 1.66), (.17, 1.74), (.26, 1.76), (.26, 1.9), (0, 1.9)], m=g); sh.scale = (1, 1, .76); sh.rotation_euler = (math.radians(-90), 0, 0); sh.location = (0, -1.3, 0); mod = sh.modifiers.new('b', 'BEVEL'); mod.width = .025; mod.segments = 3; o.append(sh)
    o.append(shape([[(.1, -.42), (.62, -.42), (.62, -.66), (.42, -.66), (.42, -.8), (.62, -.8), (.62, -1.16), (.1, -1.16)]], .2, .045, g)); o.append(shape([[(-.1, -.56), (-.56, -.56), (-.56, -.82), (-.38, -.82), (-.38, -.94), (-.56, -.94), (-.56, -1.16), (-.1, -1.16)]], .2, .045, g))
    group(o, (-10, 14, 0)); shot('assets/vault/key.webp', (168, 312), 4)

def shell():
    stage(520, 480, 2.5); N, M, ribs = 440, 90, 11; v, f, col = [], [], []
    for j in range(M + 1):
        s = j / M
        for i in range(N + 1):
            t = i / N * 2 - 1; a = math.radians(90 - t * 128); w = .5 + .5 * math.cos(t * ribs * math.pi)            # w: 1 on a rib
            R = 1 + .045 * w * (1 - .5 * abs(t)); px, py = 1.1 * R * math.cos(a), .1 + .95 * R * math.sin(a); hx, hy = .1 * t, -.92
            q = s ** .9; x, y = hx + (px - hx) * q, hy + (py - hy) * q - .1 * math.sin(math.pi * s) * abs(t) * (1 if abs(t) > .3 else abs(t) / .3)
            z = .62 * math.sin(math.pi * (.06 + .88 * s ** .75)) * (1 - .55 * t * t) + .075 * (w - .5) * min(1, s * 3) * (1 - .4 * abs(t))
            v.append((x, y, z)); col.append((s, w, t))
    for j in range(M):
        for i in range(N): a = j * (N + 1) + i; f.append((a, a + N + 1, a + N + 2, a + 1))
    me = bpy.data.meshes.new('shell'); me.from_pydata(v, [], f); at = me.color_attributes.new('c', 'FLOAT_COLOR', 'POINT'); L = lambda h: np.array(lin(h))
    cs = []
    for s, w, t in col:
        k = L('#ffe3bd') * (1 - s) + L('#ff7a63') * s; band = .5 + .5 * math.sin(s * 26 + .6 * math.sin(t * 9)); k = k * (1 - .35 * band * s) + L('#e0455a') * .35 * band * s
        k = k * (1 - .5 * w) + L('#ffe9d2') * .5 * w; k = k * (.55 + .45 * min(1, w * 1.6 + .1)); k[3] = 1; cs.append(k)
    at.data.foreach_set('color', np.array(cs, np.float32).ravel()); o = bpy.data.objects.new('shell', me); bpy.context.collection.objects.link(o)
    m = mat('shell', '#ffffff', .6, sss=.08, bump=.1, bump_scale=18); a = m.node_tree.nodes.new('ShaderNodeVertexColor'); a.layer_name = 'c'; m.node_tree.links.new(a.outputs[0], m.node_tree.nodes['Principled BSDF'].inputs['Base Color']); put(o, m)
    k = o.modifiers.new('t', 'SOLIDIFY'); k.thickness = .05; k.offset = -1
    h = shape([[(-.5, -.66), (-.44, -1.0), (-.2, -1.06), (.2, -1.06), (.44, -1.0), (.5, -.66), (0, -.5)]], .22, .07, mat('hinge', '#ffb59a', .6, vary=.1), .06)
    group([o, h], (-8, 8, 0)); shot('assets/vault/shell.webp', (264, 240), 4)

def gem():
    stage(520, 480, 2.35, env=1.25); rng = random.Random(4); A, B = 1.1, .99; n = 8; off = math.pi / 8
    sq = lambda a, r, z: (A * r * math.copysign(abs(math.cos(a)) ** .84, math.cos(a)), B * r * math.copysign(abs(math.sin(a)) ** .84, math.sin(a)), z)
    T = [sq(off + i * math.tau / n, .56, .42) for i in range(n)]; K = [sq(i * math.tau / n, .80, .27) for i in range(n)]; G = [sq(off / 2 * 0 + i * math.tau / 16, 1, .04) for i in range(16)]; G2 = [(x, y, -.06) for x, y, _ in G]
    P = [sq(off + i * math.tau / n, .5, -.5) for i in range(n)]; v = T + K + G + G2 + P + [(0, 0, -.95)]; t, k, g, g2, p, c = 0, n, 2 * n, 2 * n + 16, 2 * n + 32, 3 * n + 32; f = [tuple(range(n))]
    for i in range(n):
        j = (i + 1) % n; f += [(t + i, k + j, t + j), (k + j, t + i, g + (2 * i + 1)), (t + j, k + j, g + (2 * j + 1)), (k + j, g + 2 * i + 1, g + (2 * i + 2) % 16), (k + j, g + (2 * i + 2) % 16, g + (2 * i + 3) % 16)]
        f += [(p + i, g2 + (2 * i) % 16, g2 + 2 * i + 1), (p + i, g2 + 2 * i + 1, g2 + (2 * i + 2) % 16), (p + i, g2 + (2 * i + 2) % 16, p + j), (p + i, p + j, c)]
    f += [(g + i, g2 + i, g2 + (i + 1) % 16, g + (i + 1) % 16) for i in range(16)]
    me = bpy.data.meshes.new('gem'); me.from_pydata(v, [], f); o = bpy.data.objects.new('gem', me); bpy.context.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT')
    m = mat('gem', '#ff2f86', .0, trans=1, ior=1.6); nt = m.node_tree; L = nt.links; b = nt.nodes['Principled BSDF']; out = nt.nodes['Material Output']
    at = me.attributes.new('tone', 'FLOAT_COLOR', 'FACE'); cs = []          # every facet its own clean shade over the real refraction, so it still reads at 50 px
    for q in me.polygons:
        d = q.normal.dot(Vector((-.45, .7, .55)).normalized()); h = .5 + .5 * d + rng.uniform(-.16, .16) - (.16 if q.normal.z > .97 else 0); h = max(0, min(1, h)); a, c_ = np.array(lin('#6a0644')), np.array(lin('#ff9cca')); mid = np.array(lin('#e6156e'))
        cs.append(a + (mid - a) * h * 2 if h < .5 else mid + (c_ - mid) * (h - .5) * 2)
    at.data.foreach_set('color', np.array(cs, np.float32).ravel()); an = nt.nodes.new('ShaderNodeAttribute'); an.attribute_name = 'tone'
    sk = nt.nodes.new('ShaderNodeBsdfPrincipled'); L.new(an.outputs['Color'], sk.inputs['Base Color']); L.new(an.outputs['Color'], sk.inputs['Emission Color']); sk.inputs['Emission Strength'].default_value = .25; sk.inputs['Roughness'].default_value = .4
    mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = .6; L.new(b.outputs[0], mx.inputs[1]); L.new(sk.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0])
    put(o, m, False); o.data.materials.append(mat('edge', '#ffb3d4', .5, emit=.1)); k = o.modifiers.new('b', 'BEVEL'); k.width = .011; k.segments = 1; k.material = 1; k.limit_method = 'ANGLE'; k.angle_limit = .1
    group([o], (-12, 10, 0)); shot('assets/vault/gem.webp', (240, 216), 4)

# ---------------------------------------------------------------- icons
def fillet(poly, r, d=0, n=8):
    """Move a straight-edged outline inwards by d, then round its corners."""
    P = [Vector(p) for p in poly]; N = len(P)
    if sum(P[i].x * P[(i + 1) % N].y - P[(i + 1) % N].x * P[i].y for i in range(N)) < 0: P.reverse()
    def nrm(a, b): e = (b - a).normalized(); return Vector((-e.y, e.x))
    Q = []
    for i in range(N):
        a, b = nrm(P[i - 1], P[i]), nrm(P[i], P[(i + 1) % N]); Q.append(P[i] + (a + b) * (d / max(1 + a.dot(b), .15)))
    out = []
    for i in range(N):
        a, b, c = Q[i - 1], Q[i], Q[(i + 1) % N]; u, w = (a - b), (c - b); lu, lw = u.length, w.length; u.normalize(); w.normalize(); ang = math.acos(max(-1, min(1, u.dot(w))))
        if ang > math.radians(160): out.append(tuple(b)); continue
        cross = (b - a).x * (c - b).y - (b - a).y * (c - b).x; rr = max(r - d, .012) if cross > 0 else r + d; t = min(rr / math.tan(ang / 2), lu * .48, lw * .48); rr = t * math.tan(ang / 2)
        p0, p1 = b + u * t, b + w * t; ce = b + (u + w).normalized() * (rr / math.sin(ang / 2)); a0 = math.atan2(p0.y - ce.y, p0.x - ce.x); da = (math.atan2(p1.y - ce.y, p1.x - ce.x) - a0 + math.pi) % math.tau - math.pi
        out += [(ce.x + rr * math.cos(a0 + da * k / n), ce.y + rr * math.sin(a0 + da * k / n)) for k in range(n + 1)]
    return out

def badge(poly, r, edge, depth, m, rim=None, z=0):
    """Enamel set into a brass edge."""
    return [shape([fillet(poly, r)], depth, .05, rim or gold(), z), shape([fillet(poly, r, edge)], depth, .045, m, z + .05)]

def arrow(r, w, a0, a1, head=.34, hw=2.0, both=False):
    """Curved arrow along a circle from angle a0 to a1 (degrees); head = its length in radians."""
    s = 1 if a1 > a0 else -1; h = math.degrees(head) * s; n = 26; b0 = a0 + (h if both else 0); b1 = a1 - h; q = lambda R, a: (R * math.cos(math.radians(a)), R * math.sin(math.radians(a)))
    p = [q(r + w / 2, b0 + (b1 - b0) * i / n) for i in range(n + 1)] + [q(r + w * hw / 2, b1), q(r - w * .06, a1), q(r - w * hw / 2, b1)] + [q(r - w / 2, b1 + (b0 - b1) * i / n) for i in range(n + 1)]
    return p + ([q(r - w * hw / 2, b0), q(r - w * .06, a0), q(r + w * hw / 2, b0)] if both else [])

def starpts(R=1, k=.52, n=5): return [((R if i % 2 == 0 else R * k) * math.sin(i * math.pi / n), (R if i % 2 == 0 else R * k) * math.cos(i * math.pi / n)) for i in range(2 * n)]
def facet(outline, top, rim, m, c=(0, 0)):
    """A cut-stone cap: straight facets from the outline up to one point."""
    n = len(outline); v = [(*p, 0) for p in outline] + [(*p, rim) for p in outline] + [(*c, top)]; f = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [(n + i, n + (i + 1) % n, 2 * n) for i in range(n)]
    me = bpy.data.meshes.new('facet'); me.from_pydata(v, [], f); o = bpy.data.objects.new('facet', me); bpy.context.collection.objects.link(o); put(o, m); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(16)); return o

def tool_pinch():
    """Pinch's own claw (from crab.py), cuff and all, with a lump of sand in it."""
    import crab as C; from types import SimpleNamespace
    stage(512, 512, 2.6, exposure=-.4); sk = C.skin(rough=.55); sk.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 0; ((pv, pf, pc), (dv, df, dc)), hinge = C.claw_parts(); o = [C.mesh('palm', pv, pf, pc, sk), C.mesh('finger', dv, df, dc, sk)]; o[1].matrix_world = C.M(hinge, (0, -.55, 0))
    for c, z in zip(C.Pinch.cuff(SimpleNamespace(cloth=mat('linen', '#FFF6E6', .75, sheen=.3), brass=soft('button', SEA))), (-.2, -.1)):
        c.location = (0, 0, z) if z < -.15 else (.03, -.19, z); c.scale = (1.15,) * 3; c.rotation_euler = (0, 0, 0) if z < -.15 else (math.pi / 2, 0, 0); o.append(c)
    e = group(o, (-90, 0, 0), scale=1.35); gr = grains('sun', SANDS['sun'], 15); gr.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = .35; b = ball(.3, (-.08, 1.62, .05), gr, (1, .95, .9)); group([e, b], (-8, 12, -10)); shot('assets/ui/tool-pinch.webp', (320, 320), 6)

def strata(cols, scale=40, wave=.05, freq=3.0, slope=0, mix=.06, glow=.2):
    """Layers of coloured sand by height (object Y). cols = [(y up to, tones), ...] from the floor up; grains mingle where two layers meet."""
    m = grains('strata', SANDS['white'], scale); n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']; v = next(x for x in n if x.type == 'TEX_VORONOI'); tc = next(x for x in n if x.type == 'TEX_COORD'); sc = next(x for x in n if x.type == 'SEPARATE_COLOR')
    sp = n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Object'], sp.inputs[0])
    def op(kind, a, c): q = n.new('ShaderNodeMath'); q.operation = kind; [l.new(x, q.inputs[i]) if hasattr(x, 'links') else setattr(q.inputs[i], 'default_value', x) for i, x in enumerate((a, c))]; return q.outputs[0]
    y = op('ADD', sp.outputs[1], op('MULTIPLY', op('SINE', op('MULTIPLY', sp.outputs[0], freq), 0), wave)); y = op('ADD', y, op('MULTIPLY', sp.outputs[0], slope)); y = op('ADD', y, op('MULTIPLY', op('SUBTRACT', sc.outputs[1], .5), mix))
    lo, hi = cols[0][0] - 3, cols[-1][0] + 1; t = op('DIVIDE', op('SUBTRACT', y, lo), hi - lo); R = []
    for k in range(3):                                                              # dark, main and light version of the same layers
        rp = n.new('ShaderNodeValToRGB'); rp.color_ramp.interpolation = 'CONSTANT'; e = rp.color_ramp.elements; pos = 0
        for i, (top, tones) in enumerate(cols):
            q = e[i] if i < 2 else e.new(pos); q.position = pos; q.color = lin(tones[k]); pos = (top - lo) / (hi - lo)
        if len(cols) == 1: e[1].position = 1; e[1].color = e[0].color
        l.new(t, rp.inputs[0]); R.append(rp.outputs[0])
    def mixc(f, a, c): q = n.new('ShaderNodeMix'); q.data_type = 'RGBA'; l.new(f, q.inputs[0]); l.new(a, q.inputs[6]); l.new(c, q.inputs[7]); return q.outputs[2]
    def rng(a, c): q = n.new('ShaderNodeMapRange'); q.inputs[1].default_value = a; q.inputs[2].default_value = c; l.new(sc.outputs[0], q.inputs[0]); return q.outputs[0]
    col = mixc(rng(.7, 1), mixc(rng(.25, .0), R[1], R[0]), R[2]); l.new(col, b.inputs['Base Color']); l.new(col, b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = glow; return m

def pane(outline, z, depth=.05, bevel=.03, m=None):
    """Thin glass that only adds reflections (never darkens what is behind it)."""
    g = bpy.data.materials.new('pane'); g.use_nodes = True; n, l = g.node_tree.nodes, g.node_tree.links; t, r, f, x = n.new('ShaderNodeBsdfTransparent'), n.new('ShaderNodeBsdfGlossy'), n.new('ShaderNodeFresnel'), n.new('ShaderNodeMixShader')
    r.inputs['Roughness'].default_value = .03; f.inputs[0].default_value = 1.22; l.new(f.outputs[0], x.inputs[0]); l.new(t.outputs[0], x.inputs[1]); l.new(r.outputs[0], x.inputs[2]); l.new(x.outputs[0], n['Material Output'].inputs[0])
    return shape([outline], depth, bevel, g, z) if outline else g

def tool_tilt():
    """The vault, leaning: a plain cream frame, the sand in it stays level."""
    stage(512, 512, 3.1, env=.7, sun=1.9); a = 20; sq = lambda k: [(-k, -k), (k, -k), (k, k), (-k, k)]; ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    o = [shape([fillet(sq(.95), .3), fillet(sq(.68), .12)], .5, .11, soft('frame', CREAM), seg=8), shape([fillet(sq(.8), .1)], .08, .02, mat('dark', '#4a3f6b', .8, emit=.15), -.2)]
    lv = lambda x, h: max(-.72, min(.72, h + x * sa / ca)); top = [(x / 20 * .72, lv(x / 20 * .72, .14) + .035 * math.sin(x * .45 + 1)) for x in range(-20, 21)]; sd = shape([[(-.72, -.72), (.72, -.72)] + top[::-1]], .34, .03, None, .06)
    put(sd, strata([(-.40, SANDS['sea']), (-.06, SANDS['coral']), (2, SANDS['sun'])], 15, .03, 4, -sa / ca, .05, .4), False); group(o + [sd], (-10, 8, -a), (0, .28, 0))
    group([shape([fillet(arrow(1.44, .27, 220, 320, .36, 2.5, True), .07)], .26, .09, soft('arrow', '#2A8C98'), seg=8)], (-10, 8, 0), (0, .3, .1)); shot('assets/ui/tool-tilt.webp', (320, 320), 6, .35)

def tool_swap():
    """Two arrows round a little bucket."""
    stage(512, 512, 2.75, env=.7, sun=1.9); ar = soft('arrow', '#2A8C98'); group([shape([fillet(arrow(.98, .27, a, b, .5, 2.5), .07)], .28, .1, ar, seg=8) for a, b in ((196, 22), (16, -158))], (-10, 8, 0))
    co, cr = soft('coral', '#F2593F'), soft('cream', CREAM); body = turn_([(1e-3, 0), (.60, 0), (.68, .03), (.71, .1), (.92, 1.3), (.84, 1.3), (.66, .2), (1e-3, .2)], co); rim = turn_([(.93 + .12 * math.cos(a), 1.33 + .12 * math.sin(a)) for a in [i / 20 * math.tau for i in range(20)] + [0]], co, 60)
    bail = rod([(1.07 * math.cos(a), .66 * math.sin(a), 1.3 + .84 * math.sin(a)) for a in [math.pi * i / 20 for i in range(21)]], .085, cr); e = group([body, rim, bail], (-90 + 20, 0, 0), (0, -.44, 0), .47); shot('assets/ui/tool-swap.webp', (320, 320), 6, .35)

def star(on):
    stage(448, 448, 2.3); g = gold(.22) if on else mat('dull', '#a78a63', .38, 1, bump=.1, vary=.1); P = starpts(1, .55)
    o = [shape([fillet(P, .17), fillet(P, .17, .1)], .34, .05, g)] if not on else [shape([fillet(P, .17)], .3, .06, g)]
    if on: o.append(facet(fillet(P, .17, .09, 6), .46, .02, mat('gold-star', '#FFBE32', .26, 1, bump=.04, bump_scale=9), (0, 0))); o[-1].location.z = .13
    else: o.append(shape([fillet(P, .17, .07)], .1, .02, mat('well', '#3a2f52', .45, coat=.6), -.06))
    group(o, (-12, 10, 0)); shot(f'assets/ui/star-{"on" if on else "off"}.webp', (256, 256), 5)

def medal(kind):
    stage(512, 512, 2.3); g = gold(.2) if kind != 'locked' else mat('pewter', '#8d86a0', .36, 1, bump=.1, vary=.1)
    if kind == 'done':                                                         # a stamped wax-seal rosette, all gold
        q = [(r * math.cos(a), r * math.sin(a)) for a in [i / 240 * math.tau for i in range(240)] for r in [.965 + .035 * math.cos(a * 16)]]; o = [shape([q], .26, .08, g)]
        o += [lathe([(.62, .1), (.64, .16), (.68, .18), (.72, .16), (.74, .1)], m=g), lathe([(.73, .13), (.77, .145), (.81, .13)], m=enamel(SEA)), lathe([(.80, .1), (.825, .165), (.85, .1)], m=g), lathe([(0, .16), (.3, .155), (.5, .145), (.64, .125)], m=mat('satin', '#FFC94D', .42, 1, bump=.05, bump_scale=30))]
    else:
        o = [lathe([(.0, -.14), (.9, -.14), (.985, -.08), (1, 0), (.985, .1), (.94, .15), (.88, .15), (.84, .1), (.82, .02), (.70, .02), (.69, .1), (.665, .12), (.64, .1), (.63, .02)], m=g, seg=160)]
        if kind == 'open': o += [lathe([(.69, .05), (.755, .075), (.83, .05)], m=enamel(CORAL)), lathe([(0, .13), (.3, .12), (.5, .09), (.64, .03)], m=enamel(CREAM))]
        else: o += [lathe([(.69, .04), (.83, .04)], m=mat('slate', '#2b2540', .5)), lathe([(0, -.01), (.5, .0), (.64, .03)], m=mat('slate2', '#4b4266', .4, coat=.5, bump=.05))]
    group(o, (-12, 9, 0)); shot(f'assets/ui/medal-{kind}.webp', (320, 320), 5)

def lock_parts():
    g = gold(); st = soft('steel', '#8a86a0')
    bd = [(-.85, -1.1), (.85, -1.1), (.85, .2), (-.85, .2)]; o = [shape([fillet(bd, .3)], .7, .12, g), shape([fillet(bd, .3, .15)], .7, .05, enamel(CREAM), .05)]
    o += [rod([(-.5, 0, 0), (-.5, .5, 0), (-.35, .9, 0), (0, 1.07, 0), (.35, .9, 0), (.5, .5, 0), (.5, 0, 0)], .17, st)]
    o += [lathe([(0, .0), (.33, .0), (.36, .03), (.33, .06), (0, .06)], (0, -.42, .38), g), shape([arc(.13, -60, 240, 24, 0, .07) + [(-.13, -.24), (.13, -.24)]], .08, .01, mat('hole', '#1a1226', .6), 0)]; o[-1].location = (0, -.43, .42)
    return o

def lock():
    stage(448, 512, 2.75); group(lock_parts(), (-12, 12, 0)); shot('assets/ui/lock.webp', (256, 300), 5)

# ---------------------------------------------------------------- the bucket
def bucket(W=400):
    """A child's beach bucket in matte frosted plastic. Neutral grey, the game gives it the sand's colour. Built upright on Z, front is -Y.
    Stack: back x colour, sand, bucket x colour (body half see-through), lid x colour or chain. tint = where and how strongly the colour goes."""
    import json
    s = stage(W, W, 3, 64, env=.55, sun=1.5); HT, TILT = 1.55, 20; R = lambda z: .70 + .28 * z / HT; rr = .115; zr = HT
    matte = soft
    pla, cre = matte('plastic', '#dcdcdc'), matte('handle', '#FFF1D8')
    def scallop(x, z):                                                         # the one bit of decoration: an embossed shell, 0..1
        u, v = x / .44, (z - .70) / .42; r_ = np.hypot(u, v + .85); a = np.arctan2(u, v + .85); lim = 1.72 * (1 - .32 * (a / .9) ** 2) + .10 * np.abs(np.cos(a * 9)); st = lambda q: np.clip(q, 0, 1) ** 2 * (3 - 2 * np.clip(q, 0, 1))
        fan = st((lim - r_) / .16) * st((.86 - np.abs(a)) / .12) * st((r_ - .12) / .1); foot = st((.30 - np.abs(u)) / .1) * st((.17 - np.abs(v + .80)) / .1); return np.maximum(fan * (.30 + .70 * np.abs(np.cos(a * 9)) ** .8), foot * .8)
    def wall(a0, a1, rad, zs, emb=0, n=420):
        a = np.linspace(a0, a1, n); A, Z = np.meshgrid(a, zs); Q = rad(Z); X = Q * np.sin(A); Q = Q + (emb * scallop(X, Z) if emb else 0); v = np.stack([Q * np.sin(A), -Q * np.cos(A), Z], -1).reshape(-1, 3); k = len(zs)
        me = bpy.data.meshes.new('wall'); me.from_pydata(v.tolist(), [], [(i * n + q, i * n + q + 1, (i + 1) * n + q + 1, (i + 1) * n + q) for i in range(k - 1) for q in range(n - 1)]); o = bpy.data.objects.new('wall', me); bpy.context.collection.objects.link(o); return put(o, pla)
    def ring(a0, a1, n=160): return rod([((R(zr) + .02) * math.sin(a), -(R(zr) + .02) * math.cos(a), zr) for a in np.linspace(a0, a1, n)], rr, pla)
    edge = .09; outer = lambda z: R(z) - edge * (1 - np.sqrt(np.clip(1 - np.clip((edge - z) / edge, 0, 1) ** 2, 0, 1)))    # rounded foot
    zs = np.concatenate([np.linspace(0, edge, 12), np.linspace(edge, HT, 170)[1:]]); hp = math.pi / 2
    body = wall(-hp - .02, hp + .02, outer, zs, .06); inside = wall(hp, 3 * hp, lambda z: R(z) - .045, np.linspace(.05, HT, 60), 0, 200); floor = lathe([(1e-3, .05), (R(0) - .03, .05)], m=pla); under = lathe([(1e-3, .0), (R(0) - edge, .0)], m=pla)
    rim, rim_all = ring(-hp - .02, hp + .02), ring(0, math.tau)
    lean = math.radians(38); hr = R(zr) + rr + .05; arcp = lambda a: (hr * math.cos(a), hr * .95 * math.sin(a) * math.sin(lean), zr - .03 + hr * .95 * math.sin(a) * math.cos(lean))
    handle = rod([arcp(math.radians(180 * i / 24)) for i in range(25)], .078, cre); lugs = [ball(.135, (k * (hr - .01), -.02, zr - .03), cre, (.62, 1, 1)) for k in (-1, 1)]
    lz = zr + rr; Rr = R(zr) + .02 + rr; lid = [turn_(pts, pla) for pts in ([(1e-3, lz + .05), (Rr - .30, lz + .05), (Rr - .25, lz + .035), (Rr - .2, lz + .035), (Rr - .15, lz + .075), (Rr - .03, lz + .075), (Rr + .03, lz + .05), (Rr + .05, lz), (Rr + .05, lz - .13), (Rr + .03, lz - .16), (Rr - .02, lz - .16), (1e-3, lz - .1)],)]
    # chain: one fat strand hanging across, a plain padlock on it
    sl, key_ = matte('slate', '#6a6480', .7), matte('keyhole', '#3a3350', .8); lnk = []
    P = [Vector(((R(z) + .10) * math.sin(a), -(R(z) + .10) * math.cos(a), z)) for a, z in [(q, 1.27 - .20 * math.cos(q * .86) ** 2) for q in np.linspace(-1.95, 1.95, 401)]]; L = [0]
    for a, c in zip(P, P[1:]): L.append(L[-1] + (c - a).length)
    n = round(L[-1] / .27)
    for k in range(n + 1):
        i = min(max(int(np.searchsorted(L, L[-1] * k / n)), 1), 399); t = (P[i + 1] - P[i - 1]).normalized(); nr = Vector((P[i].x, P[i].y, 0)).normalized(); u = nr.cross(t).normalized(); nr = t.cross(u); q_ = math.radians(28 if k % 2 else -52); u2 = u * math.cos(q_) + nr * math.sin(q_); pts = [P[i] + t * (.09 * sg + .105 * math.cos(q)) + u2 * .105 * math.sin(q) for sg, q0 in ((1, -90), (-1, 90)) for q in [math.radians(q0 + 180 * w_ / 8) for w_ in range(9)]]
        cu = bpy.data.curves.new('l', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .05; cu.bevel_resolution = 5; sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1); sp.use_cyclic_u = True
        for q, p_ in zip(sp.points, pts): q.co = (*p_, 1)
        lnk.append(mesh(cu, sl, angle=70))
    bd = [(-.36, -.30), (.36, -.30), (.36, .28), (-.36, .28)]; lk = [shape([fillet(bd, .12)], .26, .09, cre), rod([(-.2, .2, 0), (-.2, .42, 0), (-.13, .56, 0), (0, .61, 0), (.13, .56, 0), (.2, .42, 0), (.2, .2, 0)], .065, sl), shape([arc(.07, -60, 240, 20, 0, .05) + [(-.065, -.13), (.065, -.13)]], .04, .008, key_, .13)]
    e = group(lk, (90, 0, 0), (0, -1.05, .76), .86); chain = lnk + lk
    everything = [body, inside, floor, under, rim, rim_all, handle] + lugs + lid + chain; top = group([o for o in everything if o.parent is None] + [e], (-90 + TILT, 0, 0))
    for o in lid + chain: o.hide_render = True
    lo, hi = bounds(); lo[1] -= .03; w, h = (hi - lo) * 1.05; c = s.camera; c.location.x, c.location.y = (lo + hi) / 2; H = round(W * h / w / 2) * 2; c.data.ortho_scale = max(w, h); s.render.resolution_x, s.render.resolution_y = W, H; s.render.resolution_percentage = 200 if FINAL else 100
    K = s.render.resolution_percentage / 100; out = os.path.join(ROOT, 'assets/ui') if FINAL else '/tmp/sandbank-test/things'; os.makedirs(out, exist_ok=True)
    def layer(show, hold=(), lit=()):
        for o in everything: o.hide_render = o not in show and o not in hold and o not in lit; o.visible_camera = o in show or o in hold; o.is_holdout = o in hold
        t = time.time(); s.render.filepath = tmp = f'/tmp/sandbank-test/bucket.{os.getpid()}.png'; bpy.ops.render.render(write_still=True); im = Image.open(tmp).convert('RGBA'); os.remove(tmp); print(f'RENDERED layer in {time.time() - t:.0f}s', flush=True); return im
    def values(vals, hold=()):
        """Plain numbers instead of light: how see-through, how strongly coloured."""
        keep = {o: o.data.materials[0] for o in vals}; vt = s.view_settings.view_transform; s.view_settings.view_transform = 'Raw'; sm = s.cycles.samples; s.cycles.samples = 16
        for o, (a, b) in vals.items():
            m = bpy.data.materials.new('v'); m.use_nodes = True; n_, l_ = m.node_tree.nodes, m.node_tree.links; em, lw, mr = n_.new('ShaderNodeEmission'), n_.new('ShaderNodeLayerWeight'), n_.new('ShaderNodeMapRange'); lw.inputs[0].default_value = .5; mr.inputs[3].default_value = a; mr.inputs[4].default_value = b; mr.interpolation_type = 'SMOOTHSTEP'
            l_.new(lw.outputs[1], mr.inputs[0]); l_.new(mr.outputs[0], em.inputs[0]); l_.new(em.outputs[0], n_['Material Output'].inputs[0]); o.data.materials[0] = m
        im = layer(list(vals), hold); s.view_settings.view_transform = vt; s.cycles.samples = sm
        for o, m in keep.items(): o.data.materials[0] = m
        a = np.asarray(im, float) / 255; return a[..., 0] * a[..., 3]
    def grey(im, top=None, lift=1.0):
        a = np.asarray(im, float); l_ = a[..., :3].mean(-1); top = top or np.percentile(l_[a[..., 3] > 200], 90); l_ = 255 * np.clip(l_ / top, 0, 1) ** lift; return Image.fromarray(np.dstack([l_, l_, l_, a[..., 3]]).round().astype(np.uint8), 'RGBA'), top
    def times(im, a): q = np.asarray(im, float).copy(); q[..., 3] = 255 * a; return Image.fromarray(q.round().astype(np.uint8), 'RGBA')
    def save(im, n): im = im.resize((W, H), Image.LANCZOS) if im.size != (W, H) else im; im.save(f'{out}/{n}' + ('.webp' if FINAL else '.png'), **(dict(quality=92, method=6) if FINAL else {})); return im
    def halo(im, k, v): a = im.getchannel('A').filter(ImageFilter.GaussianBlur(k * K)).point(lambda q: min(255, int(q * 1.6 * v))); b = Image.new('RGBA', im.size, (40, 28, 46, 0)); b.putalpha(a); return Image.alpha_composite(b, im)
    F, top_ = grey(layer([body, rim, under], lit=[inside, floor]), None, .5); F = times(F, values({body: (.46, .92), rim: (1, 1), under: (.95, .95)})); F = Image.alpha_composite(F, layer(lugs, hold=[body, rim]))
    B, _ = grey(layer([inside, floor, rim_all], lit=[body]), top_, .6); B = halo(Image.alpha_composite(B, layer([handle], hold=[rim_all, inside], lit=lugs)), 2, .35)
    T = values({body: (.52, .80), rim: (1, 1), under: (.86, .86), inside: (.52, .52), floor: (.52, .52), rim_all: (1, 1)}, hold=lugs); T = times(Image.new('RGBA', F.size, (255, 255, 255, 255)), T)
    Ld, _ = grey(layer(lid, lit=[body, rim])); C_ = halo(layer(chain, hold=[body, rim, rim_all, inside]), 2.5, .4)
    for n, im in (('bucket', F), ('bucket-back', B), ('bucket-tint', T), ('bucket-lid', halo(Ld, 2, .3)), ('bucket-chain', C_)): save(im, n)
    px = lambda *v: (lambda q: (round((q.x - c.location.x) / c.data.ortho_scale * max(W, H) + W / 2), round(H / 2 - (q.y - c.location.y) / c.data.ortho_scale * max(W, H))))(top.matrix_world @ Vector(v))
    bow = lambda z, r_, d=1: [px(r_ * math.sin(a), -r_ * math.cos(a), z) for a in np.linspace(-hp, hp, 13)[::d]]; poly = bow(.06, R(.06) - .03) + bow(HT - .06, R(HT) - .03, -1); xs, ys = zip(*poly); ml, mr_ = px(-(R(zr) + .02 - rr), 0, zr + .05), px(R(zr) + .02 - rr, 0, zr + .05)
    json.dump(dict(v=2, w=W, h=H, window=[min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)], mouth=[ml[0], ml[1], mr_[0] - ml[0]], poly=poly, lock=[*px(0, -1.05, .75), round(.5 * W / (w / 1))]), open(f'{out}/bucket.json', 'w')); print('RENDERED', open(f'{out}/bucket.json').read(), flush=True)

def turn_(pts, m, angle=35):
    o = weld(lathe(pts, seg=192)); put(o, m); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle)); return o

# ---------------------------------------------------------------- the belt the buckets ride on
def planks(tone, k, rough=.78):
    """Dry painted or bare wood, grain along local Y; k picks another piece of the tree."""
    m = mat(f'wood{k}', tone, rough, bump=.35, bump_scale=9, vary=.10); n, l = m.node_tree.nodes, m.node_tree.links; m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .2; mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.6, .14, 1.6); mp.inputs['Location'].default_value = (k * 7.3, k * 3.1, 0)
    tc = next(x for x in n if x.type == 'TEX_COORD'); l.new(tc.outputs['Object'], mp.inputs[0]); [l.new(mp.outputs[0], x.inputs['Vector']) for x in n if x.type == 'TEX_NOISE']; return m

def tile(path, h, objs, tilt, U=64, W=512, up=0):
    """Render wider than needed and keep the middle W pixels: everything repeats every W/U units, lit only from infinitely far away, so the ends meet."""
    s = bpy.context.scene; [setattr(o.data, 'color', lin('#fff1dc')[:3]) for o in s.objects if o.type == 'LIGHT']; [bpy.data.objects.remove(o) for o in list(s.objects) if o.type == 'LIGHT' and o.data.type == 'AREA']; group(objs, (-90 + tilt, 0, 0)); k = 2 if FINAL else 1
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = (W + 128) * k, h * k, 100; s.camera.data.ortho_scale = (W + 128) / U; s.camera.location.y = up; out = os.path.join(ROOT, path) if FINAL else '/tmp/sandbank-test/things/' + os.path.basename(path).replace('.webp', '.png')
    t = time.time(); s.render.filepath = tmp = f'/tmp/sandbank-test/tile.{os.getpid()}.png'; bpy.ops.render.render(write_still=True); a = np.asarray(Image.open(tmp).convert('RGB').resize((W + 128, h), Image.LANCZOS), float); os.remove(tmp)
    f = np.linspace(0, 1, 64)[None, :, None]; f = f * f * (3 - 2 * f); q = a[:, 64:W + 64].copy(); q[:, -64:] = q[:, -64:] * (1 - f) + a[:, :64] * f; im = Image.fromarray(q.round().astype(np.uint8))   # the margin on the left fades into the right end
    im.save(out, **(dict(quality=92, method=6) if FINAL else {})); print(f'RENDERED {out} {im.size} in {time.time() - t:.0f}s', flush=True)

def belt():
    """A boardwalk that moves: eight dark driftwood slats on rubber."""
    stage(640, 90, 10, 96, env=.6, sun=1.9); tones = ['#54494c', '#4a4044', '#5d5154', '#50464a', '#473d42', '#584d50', '#4d4347', '#63575a']; mats = [planks(c, k) for k, c in enumerate(tones)]; nail = mat('nail', '#2c2529', .8); D = 3.5
    o = [box((48, D, .2), (0, 0, -.16), 0, mat('rubber', '#2a2430', .85))]
    for i in range(-16, 16):
        o += [box((.9, D, .2), (i + .5, 0, 0), .06, mats[i % 8])] + [ball(.045, (i + .5 + x, y, .1), nail, (1, 1.6, .5)) for x in (-.27, .27) for y in (-D / 2 + .32, D / 2 - .45)]
    tile('assets/ui/belt.webp', 90, o, 20, up=-.05)

def belt_rail():
    """Two cream boards with a shadowy gap between them for the rollers."""
    stage(640, 110, 10, 96, env=.6, sun=1.9); m = [planks('#F8F3EA', 11), planks('#F3EDE2', 12)]; o = [box((48, .2, 4), (0, .5, 0), 0, mat('gap', '#5f5a7c', .9))]
    for i in range(-6, 6):
        for z, h in ((.50, .48), (-.69, .36)):
            b = box((.5, 3.985, h), (i * 4 + 2, 0, z), .07, m[i % 2]); b.rotation_euler = (0, 0, math.pi / 2); o.append(b)
    tile('assets/ui/belt-rail.webp', 110, o, 20, up=-.05)

def belt_wheel():
    """A roller painted like a beach parasol. Lit straight from the front, because the game turns the picture."""
    s = stage(320, 320, 2.3, 64, env=.0, sun=0); [bpy.data.objects.remove(o) for o in list(s.objects) if o.type == 'LIGHT']; s.world.node_tree.nodes['Background'].inputs[0].default_value = (1, .97, .92, 1); [s.world.node_tree.links.remove(l) for l in list(s.world.node_tree.nodes['Background'].inputs[0].links)]; s.world.node_tree.nodes['Background'].inputs[1].default_value = .55
    light('SUN', (0, 0, 10), energy=1.5, color='#fff4e2', size=math.radians(50)); cr, sea, dk = (mat(a, b, .7) for a, b in (('wcream', '#F6E8CB'), ('wsea', '#5E9EA3'), ('whub', '#4a3f4c')))
    o = [turn_([(1e-3, 0), (.74, 0), (.78, .06), (.86, .1), (.95, .08), (1, 0), (.98, -.1), (.9, -.15)], cr)]
    o += [shape([fillet(arc(.74, a + 1, a + 44, 8) + [(.1 * math.cos(math.radians(a + 22)), .1 * math.sin(math.radians(a + 22)))], .03)], .08, .02, sea, .0) for a in (0, 90, 180, 270)]
    o += [turn_([(1e-3, .12), (.1, .115), (.17, .08), (.19, .0)], dk)]; group(o); shot('assets/ui/belt-wheel.webp', (120, 120), 2, .25)

# ---------------------------------------------------------------- the sign
def glyphs(word, H, x0=0, y0=0, gap=0):
    """Outlines of each letter, capitals H tall, set in one line centred on x0 with its foot on y0."""
    f = bpy.data.fonts.load(FONT, check_existing=True); out = []; x = 0
    for ch in word:
        cu = bpy.data.curves.new('t', 'FONT'); cu.body = ch; cu.font = f; cu.size = H / .7; cu.resolution_u = 10; o = bpy.data.objects.new('t', cu); bpy.context.collection.objects.link(o)
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.convert(target='CURVE'); o = bpy.context.object; L = []
        for sp in o.data.splines:
            P = []; B = sp.bezier_points; n = len(B)
            for i in range(n):
                a, b = B[i], B[(i + 1) % n]; flat = (a.co - a.handle_right).length < 1e-5 and (b.co - b.handle_left).length < 1e-5; k = 1 if flat else 10
                for t in [q / k for q in range(k)]: u = 1 - t; p = a.co * u ** 3 + a.handle_right * 3 * u * u * t + b.handle_left * 3 * u * t * t + b.co * t ** 3; P.append((p.x, p.y))
            L.append([p for i, p in enumerate(P) if (Vector(p) - Vector(P[i - 1])).length > 1e-4])
        bpy.data.objects.remove(o); xs = [p[0] for l in L for p in l]; out.append([[(px - min(xs) + x, py) for px, py in l] for l in L]); x += max(xs) - min(xs) + gap
    dx = x0 - (x - gap) / 2; return [[[(px + dx, py + y0) for px, py in l] for l in L] for L in out]

def weld(o):
    import bmesh; b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(o.data); b.free(); return o

def grow(letters, d, K=90):
    """One solid outline, d around all letters together: drawn fat in an image, then traced back."""
    X0, Y0 = -5, -4; W, Hh = 10 * K, 8 * K; im = Image.new('L', (W, Hh), 0); dr = ImageDraw.Draw(im); q = lambda p: ((p[0] - X0) * K, (p[1] - Y0) * K)
    for L in letters:
        for l in L:
            P = [q(p) for p in l]; dr.polygon(P, fill=255); R = d * K
            for a, b in zip(P, P[1:] + P[:1]): dr.line((a, b), fill=255, width=round(2 * R)); dr.ellipse((a[0] - R, a[1] - R, a[0] + R, a[1] + R), fill=255)
    A = np.asarray(im.filter(ImageFilter.GaussianBlur(.05 * K)), float) / 255 - .5; nxt = {}
    I = A > 0; cells = I[:-1, :-1].astype(int) + 2 * I[:-1, 1:] + 4 * I[1:, 1:] + 8 * I[1:, :-1]; E = {1: 'LT', 2: 'TR', 3: 'LR', 4: 'RB', 5: 'LTRB', 6: 'TB', 7: 'LB', 8: 'BL', 9: 'BT', 10: 'TRBL', 11: 'BR', 12: 'RL', 13: 'RT', 14: 'TL'}
    def pt(x, y, e):
        (x0, y0), (x1, y1) = {'T': ((x, y), (x + 1, y)), 'B': ((x, y + 1), (x + 1, y + 1)), 'L': ((x, y), (x, y + 1)), 'R': ((x + 1, y), (x + 1, y + 1))}[e]; t = A[y0, x0] / (A[y0, x0] - A[y1, x1]); return (round(x0 + (x1 - x0) * t, 4), round(y0 + (y1 - y0) * t, 4))
    for y, x in np.argwhere((cells > 0) & (cells < 15)):
        e = E[int(cells[y, x])]
        for k in range(0, len(e), 2): nxt[pt(x, y, e[k])] = pt(x, y, e[k + 1])
    loops = []
    while nxt:
        a, b = nxt.popitem(); l = [a]
        while b in nxt: l.append(b); b = nxt.pop(b)
        loops.append(l)
    return [(x / K + X0, y / K + Y0) for x, y in max(loops, key=len)[::3]]

def logo():
    """Every letter is a little vault: brass wall, cream enamel back, glass front, and one bank of sand running through the word."""
    H = 2.0; rows = [('SAND', .12), ('BANK', -H - .12)]; s = stage(1640, 1120, 7.6, 96, exposure=-.1); s.render.resolution_percentage = 100 if FINAL else 32
    g, cr, parts, L = gold(.18), mat('cream', CREAM, .3, coat=1, emit=.4), [], []; pn = pane(None, 0)
    for r_, (word, y0) in enumerate(rows):
        m = strata([(y0 + .42, SANDS['violet']), (y0 + .80, SANDS['sea']), (y0 + 1.18, SANDS['coral']), (y0 + 3, SANDS['sun'])], 26, .07, 1.9, .03 * (-1) ** r_, .05)
        top = lambda x: y0 + 1.50 + .10 * math.sin(x * 1.5 + r_ * 2) + .05 * math.sin(x * 3.7 + 1)
        for G in glyphs(word, H, 0, y0, .16):
            L.append(G); parts += [shape(G, .1, .02, cr, 0, inset=.02), shape(G, .52, .055, g, .2, rim=True, seg=6), shape(G, .03, .012, pn, .36, inset=.05)]
            sd = weld(shape(G, .3, .04, None, .17, inset=.05)); xs = [i / 40 * 8 - 4 for i in range(41)]; cut = weld(shape([[(-4, y0 - 1), (4, y0 - 1)] + [(x, top(x)) for x in xs[::-1]]], 2, 0, None)); cut.hide_render = True
            b = sd.modifiers.new('b', 'BOOLEAN'); b.object = cut; b.operation = 'INTERSECT'; b.solver = 'EXACT'; k = sd.modifiers.new('v', 'BEVEL'); k.width = .03; k.segments = 3; k.limit_method = 'ANGLE'; k.angle_limit = math.radians(50); put(sd, m, False); parts.append(sd)
    parts += [shape([grow(L, .2)], .4, .09, mat('ink', INK, .25, coat=1, vary=.05), -.2), shape([grow(L, .3)], .44, .1, g, -.36)]
    group(parts, (-9, 5, 0)); shot('assets/ui/logo.webp', (1500, 0), 8, .45)

# ---------------------------------------------------------------- app icon
def icon():
    """Pinch up to his belly in savings, holding up a coin, in front of an enamel sunburst. One scene, two framings."""
    import crab as C
    s = stage(1024, 1024, 3.7, 96, sun=2.0, exposure=-.3); before = set(bpy.data.objects); P = C.Pinch()
    P.pose(mouth=(.36, .26, .18, 0, .04, 0), lids=(.02, .02), low=(.25, .25), look=(.10, .05), big=(1.20, -.60, 1.16, .02, .0, .0, .42), small=(-1.20, -.60, 1.05, -.12, 0, -.25, .34), visor=(0, .05, .03), twist=.0, roll=.02)
    e = group([o for o in bpy.data.objects if o not in before], (-90, 0, 0)); e.location = (0, -1.45, 0)
    ray = [enamel('#12707F'), enamel('#2FA9B4')]; n = 24
    for i in range(n):
        a, b = (i - .5) / n * math.tau, (i + .5) / n * math.tau; w = shape([[(0, 0), (6 * math.cos(a), 6 * math.sin(a)), (6 * math.cos(b), 6 * math.sin(b))]], .3, .03, ray[i % 2], -2.4); w.location.y = -.35
    xs = [i / 60 * 8 - 4 for i in range(61)]; top = lambda x: -.98 + .07 * math.sin(x * 2.1 + .6) + .03 * math.sin(x * 5)
    m = strata([(-1.60, SANDS['violet']), (-1.28, SANDS['sea']), (3, SANDS['sun'])], 15, .05, 2.2, .04, .05, .3); shape([[(-4, -4), (4, -4)] + [(x, top(x)) for x in xs[::-1]]], 2.6, .16, m, .2, seg=8)
    c = group(coin_parts(), (-4, -10, 8), (1.27, 1.13, .66), .40)
    save = lambda im, n: im.save(os.path.join(ROOT, 'app', n + '.png') if FINAL else f'/tmp/sandbank-test/things/{n}.png')
    def every(im):
        im = im.convert('RGB'); save(im.resize((180, 180), Image.LANCZOS), 'icon-180'); k = Image.new('L', (2048, 2048), 0); ImageDraw.Draw(k).rounded_rectangle((0, 0, 2047, 2047), 460, fill=255)
        im = im.convert('RGBA'); im.putalpha(k.resize(im.size, Image.LANCZOS)); save(im.resize((192, 192), Image.LANCZOS), 'icon-192'); return im
    shot('app/icon-512.png', (512, 512), 0, 0, False, post=every)
    s.camera.data.ortho_scale = 5.3; s.camera.location.x, s.camera.location.y = .09, .1; shot('app/mask-512.png', (512, 512), 0, 0, False, post=lambda im: im.convert('RGB'))

ITEMS = {'coin': coin, 'pearl': pearl, 'bar': bar, 'key': key, 'shell': shell, 'gem': gem, 'tool-pinch': tool_pinch, 'tool-tilt': tool_tilt, 'tool-swap': tool_swap, 'star-on': lambda: star(True), 'star-off': lambda: star(False),
         'medal-open': lambda: medal('open'), 'medal-done': lambda: medal('done'), 'medal-locked': lambda: medal('locked'), 'lock': lock, 'bucket': bucket, 'belt': belt, 'belt-rail': belt_rail, 'belt-wheel': belt_wheel, 'logo': logo, 'icon': icon}
if __name__ == '__main__':
    for name in (sys.argv[1:] or ITEMS): ITEMS[name]()
