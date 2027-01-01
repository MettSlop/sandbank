"""Shared Blender helpers so all Sandbank art looks like one thing. from kit import *"""
import bpy, math, os, sys, time
from mathutils import Vector
from PIL import Image
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
FINAL = bool(os.environ.get('FINAL'))

def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c] + [1]

def scene(w, h, samples=128, transparent=False, look='AgX - Medium High Contrast', exposure=0):
    """Empty scene. Without FINAL it renders at 1/4 size with few samples."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene; r = s.render; r.engine = 'CYCLES'; c = s.cycles
    c.samples = samples if FINAL else min(samples, 24); c.use_denoising = True; c.use_adaptive_sampling = True
    c.max_bounces = 8; c.transparent_max_bounces = 12; c.caustics_reflective = c.caustics_refractive = False
    r.resolution_x, r.resolution_y = w, h; r.resolution_percentage = 100 if FINAL else 25
    r.film_transparent = transparent; r.use_persistent_data = True
    r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'
    s.view_settings.view_transform = 'AgX'; s.view_settings.exposure = exposure
    try: s.view_settings.look = look
    except TypeError: pass
    if not FINAL: r.threads_mode = 'FIXED'; r.threads = 2
    return s

def camera(loc, target, lens=50, ortho=None, fstop=None, focus=None):
    d = bpy.data.cameras.new('cam'); o = bpy.data.objects.new('cam', d); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); d.lens = lens; d.clip_end = 2000
    if ortho: d.type = 'ORTHO'; d.ortho_scale = ortho
    if fstop: d.dof.use_dof = True; d.dof.aperture_fstop = fstop; d.dof.focus_distance = focus or (Vector(target) - Vector(loc)).length
    bpy.context.scene.camera = o; return o

def light(kind, loc, target=(0, 0, 0), energy=100, color='#ffffff', size=1.0):
    d = bpy.data.lights.new(kind, kind); d.energy = energy; d.color = lin(color)[:3]
    if kind == 'AREA': d.size = size
    elif kind == 'SUN': d.angle = size
    else: d.shadow_soft_size = size
    o = bpy.data.objects.new(kind, d); bpy.context.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o

def sky(top, horizon, ground=None, strength=1.0):
    """Gradient environment; also what metal reflects."""
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; n, l = w.node_tree.nodes, w.node_tree.links
    g, m, t, rp = n.new('ShaderNodeTexCoord'), n.new('ShaderNodeSeparateXYZ'), n.new('ShaderNodeMapRange'), n.new('ShaderNodeValToRGB')
    t.inputs[1].default_value = -1; l.new(g.outputs['Generated'], m.inputs[0]); l.new(m.outputs[2], t.inputs[0]); l.new(t.outputs[0], rp.inputs[0])
    e = rp.color_ramp.elements; e[0].position, e[0].color = .47, lin(ground or horizon); e[1].position, e[1].color = 1, lin(top)
    x = e.new(.5); x.color = lin(horizon); b = n['Background']; l.new(rp.outputs[0], b.inputs[0]); b.inputs[1].default_value = strength

def mat(name, color='#888888', rough=.5, metal=0, coat=0, sss=0, emit=0, trans=0, ior=1.45, bump=0, bump_scale=40, vary=0, sheen=0):
    """Principled material. bump = fine noise relief, vary = soft patches of lighter/darker colour."""
    m = bpy.data.materials.new(name); m.use_nodes = True; n, l = m.node_tree.nodes, m.node_tree.links; b = n['Principled BSDF']
    c = lin(color); i = b.inputs; i['Base Color'].default_value = c; i['Roughness'].default_value = rough; i['Metallic'].default_value = metal
    i['Coat Weight'].default_value = coat; i['Coat Roughness'].default_value = .05; i['Subsurface Weight'].default_value = sss; i['Subsurface Radius'].default_value = (.3, .12, .06)
    i['Transmission Weight'].default_value = trans; i['IOR'].default_value = ior; i['Sheen Weight'].default_value = sheen
    if emit: i['Emission Color'].default_value = c; i['Emission Strength'].default_value = emit
    if vary or bump:
        tc = n.new('ShaderNodeTexCoord')
    if vary:
        t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 3; t.inputs['Detail'].default_value = 6; l.new(tc.outputs['Object'], t.inputs['Vector'])
        h = n.new('ShaderNodeHueSaturation'); h.inputs['Color'].default_value = c; r = n.new('ShaderNodeMapRange'); r.inputs[1].default_value = .3; r.inputs[2].default_value = .7
        r.inputs[3].default_value = 1 - vary; r.inputs[4].default_value = 1 + vary; l.new(t.outputs[0], r.inputs[0]); l.new(r.outputs[0], h.inputs['Value']); l.new(h.outputs[0], i['Base Color'])
    if bump:
        t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = bump_scale; t.inputs['Detail'].default_value = 8; l.new(tc.outputs['Object'], t.inputs['Vector'])
        u = n.new('ShaderNodeBump'); u.inputs['Strength'].default_value = bump; u.inputs['Distance'].default_value = .02; l.new(t.outputs[0], u.inputs['Height']); l.new(u.outputs[0], i['Normal'])
    return m

def brass(): return mat('brass', '#C9973F', .22, 1, bump=.08, bump_scale=14, vary=.08)
def enamel(c='#FFF3DC'): return mat('enamel' + c, c, .3, coat=1, bump=.04, bump_scale=8)
def sand(c='#E8C88F'): return mat('sand' + c, c, .95, bump=.9, bump_scale=260, vary=.12, sheen=.15)
def wood(c='#8A5A35'): return mat('wood' + c, c, .6, bump=.4, bump_scale=18, vary=.3)
def glass(c='#ffffff'): return mat('glass' + c, c, .02, trans=1)

def put(o, m, smooth=True):
    """Give an object its material and smooth shading."""
    o.data.materials.clear(); o.data.materials.append(m)
    if smooth and o.type == 'MESH': o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
    return o

def box(size, loc=(0, 0, 0), bevel=.05, m=None, rot=(0, 0, 0), seg=4):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = seg; b.harden_normals = True
    return put(o, m, True) if m else o

def lathe(profile, loc=(0, 0, 0), m=None, seg=96):
    """Spin [(radius, z), ...] around Z."""
    v, f = [], []
    for r, z in profile:
        for k in range(seg): a = k / seg * math.tau; v.append((r * math.cos(a), r * math.sin(a), z))
    for i in range(len(profile) - 1):
        for k in range(seg): a, b = i * seg + k, i * seg + (k + 1) % seg; f.append((a, b, b + seg, a + seg))
    me = bpy.data.meshes.new('lathe'); me.from_pydata(v, [], f); me.validate(); o = bpy.data.objects.new('lathe', me); o.location = loc; bpy.context.collection.objects.link(o)
    return put(o, m) if m else o

def render(path, webp=90):
    """Render to ROOT/path (.webp or .png). Test renders go to /tmp/sandbank-test/<name>.png instead. Returns the file written."""
    s = bpy.context.scene; out = os.path.join(ROOT, path) if FINAL else '/tmp/sandbank-test/' + os.path.basename(path).rsplit('.', 1)[0] + '.png'
    os.makedirs(os.path.dirname(out), exist_ok=True); tmp = out.rsplit('.', 1)[0] + '.tmp.png'; s.render.filepath = tmp; t = time.time()
    bpy.ops.render.render(write_still=True); im = Image.open(tmp); im.save(out, **({'quality': webp, 'method': 6} if out.endswith('.webp') else {})); os.remove(tmp)
    print(f'RENDERED {out} {im.size} in {time.time() - t:.0f}s', flush=True); return out
