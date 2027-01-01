"""Desk hardware for the interface: enamel plates, buttons, bell, stamp, counter... -> assets/ui/*.webp
tools/blender/run.sh tools/blender/ui_parts.py [name ...]   (no name = all)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import random

U = 100  # px per unit in the final picture

def start(w, h, exposure=-.25, samples=96, persp=None):
    """Flat-lay scene, w x h units seen straight from above (or persp = camera position looking at the origin)."""
    s = scene(int(w * U), int(h * U), samples, transparent=True, exposure=exposure, look='AgX - Medium High Contrast')
    s.view_settings.view_transform = 'Khronos PBR Neutral'; s.view_settings.look = 'None'  # keeps the brand colours true
    if persp: camera(persp[0], persp[1], ortho=persp[2])
    else: camera((0, 0, 50), (0, 0, 0), ortho=max(w, h))
    sky('#fff1dc', '#e6b98a', '#4a3550', .55)
    light('SUN', (-6, 9, 12), energy=2.7, color='#ffedd2', size=.25)
    light('AREA', (-30, 42, 40), energy=42000, color='#fff0d8', size=26)   # big soft window, upper left
    light('AREA', (45, -30, 30), energy=9000, color='#9fd8e6', size=20)    # cool bounce from the sea
    return s

def rrect(w, h, r, step=0, k=14):
    """Outline of a rounded rectangle; step > 0 gives stepped deco corners."""
    p = []
    def arc(cx, cy, rr, a0, a1):
        for i in range(k + 1): a = math.radians(a0 + (a1 - a0) * i / k); p.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    x, y = w / 2, h / 2
    for sx, sy, a in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        if not step: arc(sx * (x - r), sy * (y - r), r, a, a + 90); continue
        q = [(x, y - step - r, 0), (x - step, y - r, 1)]  # the two small outer corners in the first quadrant, mirrored below
        c, s_ = math.cos(math.radians(a)), math.sin(math.radians(a)); W, H = (x, y) if a in (0, 180) else (y, x)
        loc = []
        def la(cx, cy, rr, a0, a1):
            for i in range(k + 1): t = math.radians(a0 + (a1 - a0) * i / k); loc.append((cx + rr * math.cos(t), cy + rr * math.sin(t)))
        la(W - r, H - step - r, r, 0, 90); la(W - step + r * 0, H - step + r, r, 270, 180) if 0 else la(W - step + r, H - step + r, r, 270, 180) if r * 2 < step else None
        la(W - step - r, H - r, r, 0, 90)
        p += [(c * X - s_ * Y, s_ * X + c * Y) for X, Y in loc]
    return p

def slab(outlines, z, thick, bevel, m, seg=5):
    """Extruded shape (first outline = outside, others = holes) with soft edges; z = its underside."""
    c = bpy.data.curves.new('slab', 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'
    for o in outlines:
        s = c.splines.new('POLY'); s.points.add(len(o) - 1); s.use_cyclic_u = True
        for pt, (x, y) in zip(s.points, o): pt.co = (x, y, 0, 1)
    c.bevel_depth = bevel; c.bevel_resolution = seg; c.offset = -bevel; c.extrude = max(thick / 2 - bevel, .001)
    o = bpy.data.objects.new('slab', c); o.location.z = z + thick / 2; bpy.context.collection.objects.link(o); c.materials.append(m); return o

def ring(w, h, r, t, z, thick, bevel, m, step=0):
    return slab([rrect(w, h, r, step), rrect(w - 2 * t, h - 2 * t, max(r - t, .03), step)], z, thick, bevel, m)

def smooth_brass(): return mat('brass', '#DDAF5A', .25, 1, bump=.05, bump_scale=9)
def gloss(c, r=.22): return mat('en' + c, c, r, coat=1, bump=.012, bump_scale=5)

# --- nine-slices ---------------------------------------------------------------------------------
def plate():      # cream enamel sign, brass rim with stepped corners
    start(5.12, 5.12); b = smooth_brass()
    ring(4.9, 4.9, .09, .17, 0, .3, .07, b, .34); slab([rrect(4.66, 4.66, .07, .34)], 0, .2, .06, gloss('#FFF5E4'))
    ring(4.1, 4.1, .07, .035, .16, .07, .015, b, .34); render('assets/ui/plate.webp')

def sign():       # the same, small and plain: goals, star count
    start(3.2, 1.6); b = smooth_brass()
    ring(3.1, 1.5, .07, .12, 0, .28, .05, b, .17); slab([rrect(2.92, 1.32, .05, .17)], 0, .18, .05, gloss('#FFF5E4')); render('assets/ui/sign.webp')

def button(name, c):  # fat enamel button in a brass cup
    start(3.2, 1.6); b = smooth_brass()
    ring(3.12, 1.52, .5, .13, 0, .34, .06, b); slab([rrect(2.9, 1.3, .4)], .02, .42, .17, gloss(c, .2), 8); render(f'assets/ui/{name}.webp')

def slot():       # sunk tray lined with dark felt
    start(3, 3); b = smooth_brass()
    ring(2.9, 2.9, .42, .15, 0, .3, .07, b); slab([rrect(2.66, 2.66, .32), rrect(2.3, 2.3, .2)], -.6, .62, .1, mat('wall', '#3a2c4c', .8))
    slab([rrect(2.7, 2.7, .3)], -.7, .12, .02, mat('felt', '#2a2040', 1, bump=.7, bump_scale=90, sheen=.5)); render('assets/ui/slot.webp')

def bar():        # brass mouth the receipts come out of
    start(6, .9); b = smooth_brass()
    slab([rrect(5.9, .8, .3)], 0, .4, .14, b, 8); slab([rrect(5.3, .2, .09)], .36, .05, .015, mat('slit', '#120c18', .9))
    for x in (-2.72, 2.72): lathe([(0, .5), (.05, .5), (.075, .47), (.08, .38)], (x, 0, 0), b)
    render('assets/ui/bar.webp')

def slats():      # one period of the roller shutter
    s = start(2, 1.6, samples=64); m = mat('slat', '#1E7F8C', .5)
    for i in range(-3, 4):
        bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=.3, depth=40, location=(0, i * .4, -.16), rotation=(0, math.pi / 2, 0)); put(bpy.context.object, m)
    s.render.film_transparent = False; f = render('assets/ui/slats.webp')
    im = Image.open(f).convert('RGB'); im.resize((1, im.height), Image.BOX).resize((8, im.height)).save(f, quality=95)  # the same all along, so it tiles

def chain():      # one period (two links)
    start(.4, 1.0); b = smooth_brass()
    for i, y in enumerate((-.75, -.25, .25, .75)):
        bpy.ops.mesh.primitive_torus_add(major_radius=.2, minor_radius=.045, location=(0, y, 0), rotation=(0, math.radians(18 if i % 2 else 72), 0), major_segments=48, minor_segments=16)
        o = bpy.context.object; o.scale = (.7, 1.5, 1); put(o, b)
    render('assets/ui/chain.webp')

# --- objects -------------------------------------------------------------------------------------
def knob():       # round button: brass cup, cream enamel dome
    start(2, 2); b = smooth_brass()
    lathe([(.7, 0), (.95, 0), (.97, .1), (.94, .22), (.86, .27), (.78, .24), (.74, .14), (.7, .1)], m=b)
    lathe([(0, .3), (.25, .29), (.5, .25), (.66, .18), (.74, .08), (.76, 0)], m=gloss('#FFF5E4')); render('assets/ui/knob.webp')

def porthole():   # brass ring with a see-through middle
    start(2.4, 2.4); b = smooth_brass()
    lathe([(.9, 0), (.9, .12), (.94, .17), (.98, .14), (1.0, .2), (1.06, .27), (1.12, .24), (1.16, .12), (1.17, 0)], m=b)
    for i in range(10): a = i / 10 * math.tau + .31; lathe([(0, .33), (.03, .325), (.045, .3), (.05, .2)], (1.06 * math.cos(a), 1.06 * math.sin(a), 0), b)
    render('assets/ui/porthole.webp')

def wheel():      # vault wheel, pointer spoke up
    start(5.2, 5.2); b = smooth_brass(); e = gloss('#1E7F8C', .3)
    bpy.ops.mesh.primitive_torus_add(major_radius=2.0, minor_radius=.17, location=(0, 0, .5), major_segments=128, minor_segments=32); put(bpy.context.object, b)
    for i in range(5):
        a = math.pi / 2 + i * math.tau / 5; d = (math.cos(a), math.sin(a)); L = 2.3
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=.1, depth=L, location=(d[0] * L / 2, d[1] * L / 2, .5), rotation=(0, math.pi / 2, a)); put(bpy.context.object, b)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.2 if i else .25, location=(d[0] * 2.3, d[1] * 2.3, .5), segments=48, ring_count=24); put(bpy.context.object, b if i else gloss('#F2644B', .2))
    lathe([(0, .95), (.3, .94), (.52, .88), (.6, .8), (.62, .6)], m=e)
    lathe([(.58, .5), (.6, .84), (.66, .9), (.74, .86), (.8, .7), (.82, .4)], m=b)
    for i in range(16): a = i / 16 * math.tau; o = box((.16, .035, .05), (.38 * math.cos(a), .38 * math.sin(a), .935), .012, b, (0, math.radians(7), a))
    lathe([(0, 1.06), (.08, 1.05), (.13, 1.0), (.14, .9)], m=b); render('assets/ui/wheel.webp')

def bell():       # desk bell, seen from the customer's side
    start(3.6, 3, persp=((0, -20, 9), (0, 0, .86), 3.6)); b = smooth_brass(); light('SUN', (-7, -12, 9), energy=1, color='#ffe9c8', size=.3)
    lathe([(0, 0), (1.38, 0), (1.42, .05), (1.42, .14), (1.36, .2), (1.2, .22), (0, .22)], m=mat('base', '#2b2138', .3, coat=1))
    lathe([(1.34, .2), (1.36, .24), (1.3, .27), (1.24, .24)], m=b)
    lathe([(1.14, .36), (1.17, .33), (1.2, .36), (1.17, .42), (1.13, .52), (1.08, .74), (.96, 1.0), (.76, 1.22), (.5, 1.37), (.22, 1.44), (0, 1.45)], m=b, seg=160)
    lathe([(.16, 1.42), (.16, 1.5), (.1, 1.53), (.07, 1.56), (.07, 1.7)], m=b); lathe([(.07, 1.68), (.16, 1.7), (.18, 1.76), (.15, 1.83), (.06, 1.87), (0, 1.875)], m=gloss('#F2644B', .2))
    render('assets/ui/bell.webp')

def stamp():      # rubber stamp with a turned handle
    start(2.6, 3.4, persp=((-5, -20, 9), (0, 0, 1.38), 3.4)); w = mat('w', '#7a3f22', .32, coat=.8, bump=.12, bump_scale=14, vary=.22); light('SUN', (-7, -12, 9), energy=1.2, color='#ffe9c8', size=.3)
    lathe([(0, 0), (.92, 0), (.92, .12), (0, .12)], m=mat('rub', '#b5382a', .8)); lathe([(0, .12), (1.0, .12), (1.03, .18), (1.03, .4), (.98, .46), (.4, .5)], m=w)
    lathe([(.42, .46), (.44, .52), (.4, .6), (.33, .62)], m=smooth_brass())
    lathe([(.3, .58), (.24, .75), (.2, 1.0), (.22, 1.3), (.33, 1.6), (.46, 1.85), (.5, 2.1), (.44, 2.36), (.28, 2.54), (.1, 2.61), (0, 2.62)], m=w)
    render('assets/ui/stamp.webp')

def book():       # the savings book's cover: leather, gilt lines, a shell
    start(3.6, 4.8); g = smooth_brass(); le = mat('leather', '#14707D', .42, bump=.55, bump_scale=34, vary=.1, coat=.15)
    slab([rrect(3.46, 4.66, .2)], -.1, .06, .02, le); slab([rrect(3.36, 4.54, .1)], -.06, .12, .01, mat('pages', '#FFF3DC', .9)); slab([rrect(3.46, 4.66, .2)], .05, .12, .05, le)
    box((.05, 4.5, .02), (-1.42, 0, .168), .01, mat('crease', '#0c4f59', .7))
    for inset, t in ((.16, .03), (.24, .012)): o = ring(3.04 - inset, 4.5 - inset, .06, t, .165, .02, .005, g, .3); o.location.x = .16
    for i in range(9):  # shell / rising sun: rays fanned over a base
        a = math.radians(18 + i * 18); L = .62 + .1 * math.sin(math.radians(i * 22.5)); n = 10
        pts = [(.16 * math.cos(a - .1), .16 * math.sin(a - .1))] + [((L - .07) * math.cos(a) + .085 * math.cos(a + t), (L - .07) * math.sin(a) + .085 * math.sin(a + t)) for t in [(-90 + 180 * k / n) * math.pi / 180 for k in range(n + 1)]] + [(.16 * math.cos(a + .1), .16 * math.sin(a + .1))]
        o = slab([pts], .165, .035, .012, g); o.location.x = .16; o.location.y = .55
    for y, w in ((.52, .62), (.43, .44), (.34, .26)): o = slab([rrect(w, .045, .02)], .165, .03, .008, g); o.location.x = .16; o.location.y = y
    render('assets/ui/book.webp')

def cover():      # the open savings book's leather edge, nine-slice
    start(3.2, 3.2); le = mat('leather', '#14707D', .42, bump=.5, bump_scale=34, vary=.1, coat=.15)
    slab([rrect(3.1, 3.1, .2)], 0, .2, .07, le); ring(2.94, 2.94, .14, .025, .19, .02, .005, smooth_brass()); render('assets/ui/cover.webp')

def counter():    # one period of the bank counter, seen from the front: top, brass edge, fluted enamel
    s = start(4.8, 6, persp=((0, -30, 7), (0, 0, 0), 6)); b = smooth_brass(); en = gloss('#FFF0D6', .3); top = mat('marble', '#2b5a63', .16, coat=1, vary=.18)
    light('SUN', (-5, -14, 9), energy=2.2, color='#ffe9c8', size=.3)
    box((20, 3, .34), (0, .9, 2.3), .1, top); box((20, .16, .14), (0, -.58, 2.08), .05, b); box((20, .12, .07), (0, -.5, 1.9), .03, b)
    box((20, 1, 8), (0, .15, -2.2), .02, en)
    for i in range(-20, 21): bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=.215, depth=8, location=(i * .48 + .24, -.36, -2.45)); put(bpy.context.object, en)
    box((20, .3, .16), (0, -.46, 1.52), .05, b); s.render.film_transparent = True; render('assets/ui/counter.webp')

def seamless(f):  # fade the picture into itself, half a tile on, so it repeats sideways
    import numpy as np
    a = np.asarray(Image.open(f).convert('RGBA')).astype(float); w = a.shape[1]; k = np.clip(1.5 - abs(np.arange(w) + .5 - w / 2) / w * 4, 0, 1)[None, :, None]; k = k * k * (3 - 2 * k)
    Image.fromarray((a * k + np.roll(a, w // 2, 1) * (1 - k)).round().astype('uint8')).save(f, quality=90)

def shelf():      # the same counter from higher up: room on top for the buckets
    start(4.8, 8, persp=((0, -26, 15.01), (0, 0, 0), 8)); light('SUN', (-5, -14, 9), energy=1.8, color='#ffe9c8', size=.3); b = smooth_brass(); en = gloss('#FFF0D6', .3)
    c, s = math.cos(math.radians(30)), math.sin(math.radians(30)); z0 = (4 - 2.1) / c - 2.4 * s / c  # front edge sits 2.1 units under the top of the picture
    top = mat('marble', '#2b5a63', .3, coat=.35, vary=.2)
    box((20, 8, .3), (0, 1.6, z0), .09, top); box((20, .16, .14), (0, -2.38, z0 - .22), .05, b); box((20, .12, .07), (0, -2.3, z0 - .4), .03, b); box((20, .3, .16), (0, -2.26, z0 - .78), .05, b); box((20, 1, 12), (0, -1.65, z0 - 6.2), .02, en)
    for i in range(-10, 11): bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=.215, depth=12, location=(i * .48 + .24, -2.16, z0 - 6.75)); put(bpy.context.object, en)
    seamless(render('assets/ui/shelf.webp'))

# --- paper (numpy, seamless) ---------------------------------------------------------------------
def paper():
    import numpy as np
    n = 512; rng = np.random.default_rng(4); f = np.hypot(np.fft.fftfreq(n)[:, None], np.fft.fftfreq(n)[None]); f[0, 0] = 1
    def noise(p, lo=0): z = np.fft.ifft2(np.fft.fft2(rng.normal(size=(n, n))) * f ** -p * (f > lo)).real; return z / z.std()
    h = noise(1.0, .01); relief = np.roll(h, 1, 0) + np.roll(h, 1, 1) - 2 * h; relief /= relief.std()
    v = noise(1.6, .003) * .006 + relief * .008; fib = (noise(.3) > 3.2) * -.03
    im = np.clip((np.array([255, 243, 220]) / 255)[None, None] * (1 + v + fib)[..., None], 0, 1); Image.fromarray((im * 255).astype('uint8')).save(os.path.join(ROOT, 'assets/ui/paper.webp'), quality=82)

ALL = dict(plate=plate, sign=sign, **{'btn-coral': lambda: button('btn-coral', '#F2573C'), 'btn-sea': lambda: button('btn-sea', '#1A7F8E'), 'btn-cream': lambda: button('btn-cream', '#FFF5E4')},
           slot=slot, bar=bar, slats=slats, chain=chain, knob=knob, porthole=porthole, wheel=wheel, bell=bell, stamp=stamp, book=book, cover=cover, counter=counter, shelf=shelf, paper=paper)
for k in sys.argv[1:] or ALL: ALL[k]()
