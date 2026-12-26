"""Shared Blender kit. Units: 1 = about 10 cm. Bench top is z=0, camera looks toward +Y. Vertical 9:16."""
import bpy, bmesh, math, os
from mathutils import Vector
ROOT = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(ROOT, "tex")

PALETTE = dict(wall=(0.012, 0.085, 0.115), wall_hole=(0.003, 0.02, 0.03), wood=(0.23, 0.095, 0.032),
               bench=(0.36, 0.19, 0.085), card=(0.42, 0.25, 0.11), orange=(0.85, 0.22, 0.02),
               blue=(0.008, 0.13, 0.55), red=(0.55, 0.015, 0.02), white=(0.8, 0.77, 0.7),
               accent=(1.0, 0.52, 0.06))  # accent = guide lines / arrows (warm amber)

# ---------- basics ----------
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(t, a, b):
    """0..1 smoothstep as t goes a->b."""
    x = clamp((t - a) / (b - a)); return x * x * (3 - 2 * x)
def ease_back(t, a, b, s=1.6):
    x = clamp((t - a) / (b - a)) - 1; return 1 + (s + 1) * x**3 + s * x**2
def lerp(a, b, k):
    if isinstance(a, (tuple, list, Vector)): return Vector(a).lerp(Vector(b), k)
    return a + (b - a) * k

def link(o, parent=None):
    bpy.context.scene.collection.objects.link(o)
    if parent: o.parent = parent
    return o

def empty(name="e", loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); o.location = loc; return link(o, parent)

def mesh_obj(name, verts, faces, mat=None, smooth=True, parent=None):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    if smooth: me.shade_smooth()
    o = bpy.data.objects.new(name, me)
    if mat: me.materials.append(mat)
    return link(o, parent)

def visible(obj, on):
    """Show/hide an object and all children."""
    obj.hide_render = not on; obj.hide_viewport = not on
    for c in obj.children: visible(c, on)

# ---------- materials ----------
def mat(name, color=(0.8, 0.8, 0.8), rough=0.5, metal=0.0, emit=None, emit_strength=0.0, coat=0.0, transmission=0.0, ior=1.45):
    m = bpy.data.materials.new(name)
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    i = b.inputs
    i['Base Color'].default_value = (*color, 1); i['Roughness'].default_value = rough; i['Metallic'].default_value = metal
    i['Coat Weight'].default_value = coat; i['Transmission Weight'].default_value = transmission; i['IOR'].default_value = ior
    if emit:
        i['Emission Color'].default_value = (*emit, 1); i['Emission Strength'].default_value = emit_strength
    return m

def bsdf(m): return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')

def emission(name, color=(1, 1, 1), strength=1.0):
    return mat(name, (0, 0, 0), 1.0, emit=color, emit_strength=strength)

def clear_plastic(name="pet", tint=(0.93, 0.97, 1.0), reflect=1.0):
    """Thin clear plastic / glass shell: transparent + fresnel-weighted gloss. Noise free and reads well."""
    m = bpy.data.materials.new(name); nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (*tint, 1)
    gl = nt.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.04
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.25
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.035; mr.inputs['To Max'].default_value = 0.75 * reflect
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lw.outputs['Facing'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], mix.inputs['Fac'])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(gl.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    return m

def water(name="water"):
    return mat(name, (0.82, 0.95, 1.0), 0.0, transmission=1.0, ior=1.33)

def noisy(name, c1, c2, scale=(1, 1, 1), noise=4.0, rough=0.6, bump=0.0, coat=0.0):
    """Two-colour noise material in object space (stretch `scale` for wood grain / cardboard fibre)."""
    m = mat(name, c1, rough, coat=coat); nt = m.node_tree; b = bsdf(m)
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = scale
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = noise; nz.inputs['Detail'].default_value = 6
    cr = nt.nodes.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements
    e[0].position = 0.35; e[0].color = (*c1, 1); e[1].position = 0.65; e[1].color = (*c2, 1)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs[0], nz.inputs['Vector'])
    nt.links.new(nz.outputs['Fac'], cr.inputs['Fac']); nt.links.new(cr.outputs[0], b.inputs['Base Color'])
    fine = nt.nodes.new('ShaderNodeTexNoise'); fine.inputs['Scale'].default_value = noise * 7; fine.inputs['Detail'].default_value = 8
    nt.links.new(mp.outputs[0], fine.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = max(bump, 0.12); bp.inputs['Distance'].default_value = 0.035
    nt.links.new(fine.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal'])
    rr = nt.nodes.new('ShaderNodeMapRange')
    rr.inputs['From Min'].default_value = 0.3; rr.inputs['From Max'].default_value = 0.7
    rr.inputs['To Min'].default_value = max(rough - 0.12, 0.05); rr.inputs['To Max'].default_value = min(rough + 0.12, 1.0)
    nt.links.new(fine.outputs['Fac'], rr.inputs['Value']); nt.links.new(rr.outputs[0], b.inputs['Roughness'])
    return m

def cardboard(name="card", k=1.0):
    c = PALETTE['card']
    return noisy(name, tuple(v * 0.82 * k for v in c), tuple(v * 1.1 * k for v in c), scale=(1.2, 9, 1.2), noise=5, rough=0.85, bump=0.25)

def image_mat(name, path, emit=0.0, rough=0.35):
    """UV-mapped image. emit>0 makes a self-lit screen."""
    m = mat(name, (0, 0, 0) if emit else (1, 1, 1), rough); nt = m.node_tree; b = bsdf(m)
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(path); tx.extension = 'CLIP'
    if emit:
        nt.links.new(tx.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
    else:
        nt.links.new(tx.outputs['Color'], b.inputs['Base Color'])
    return m

# ---------- primitives ----------
def box(name, size, loc=(0, 0, 0), mat=None, bevel=0.02, parent=None, rot=(0, 0, 0)):
    sx, sy, sz = (s / 2 for s in size)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=2)
    for v in bm.verts: v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.location = loc; o.rotation_euler = rot
    if mat: me.materials.append(mat)
    link(o, parent)
    if bevel:
        md = o.modifiers.new('bev', 'BEVEL'); md.width = bevel; md.segments = 3; me.shade_smooth()
        o.modifiers.new('wn', 'WEIGHTED_NORMAL').keep_sharp = True
    return o

def plane_uv(name, w, h, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    """Upright XZ plane facing -Y (toward camera) with 0..1 UVs."""
    o = mesh_obj(name, [(-w/2, 0, -h/2), (w/2, 0, -h/2), (w/2, 0, h/2), (-w/2, 0, h/2)], [(0, 1, 2, 3)], mat, False, parent)
    uv = o.data.uv_layers.new()
    for li, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]): uv.data[li].uv = c
    o.location = loc; o.rotation_euler = rot
    return o

def lathe(name, profile, mat=None, seg=64, loc=(0, 0, 0), parent=None, cap=False):
    """Revolve [(radius, z), ...] around Z."""
    v, f = [], []
    n = len(profile)
    for i in range(seg):
        a = 2 * math.pi * i / seg
        v += [(r * math.cos(a), r * math.sin(a), z) for r, z in profile]
    for i in range(seg):
        j = (i + 1) % seg
        for k in range(n - 1):
            f.append((i*n+k, j*n+k, j*n+k+1, i*n+k+1))
    if cap:
        f.append(tuple(i * n for i in range(seg))[::-1]); f.append(tuple(i*n+n-1 for i in range(seg)))
    o = mesh_obj(name, v, f, mat, True, parent); o.location = loc
    return o

def tube(name, points, radius, mat=None, parent=None, cyclic=False, res=4):
    """Poly-line tube. Animate drawing with obj.data.bevel_factor_end = 0..1."""
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = radius; cu.bevel_resolution = res; cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(len(points) - 1)
    for p, co in zip(sp.points, points): p.co = (*co, 1)
    sp.use_cyclic_u = cyclic
    cu.bevel_factor_mapping_end = 'SPLINE'
    o = bpy.data.objects.new(name, cu)
    if mat: cu.materials.append(mat)
    return link(o, parent)

def text(body, size=0.3, loc=(0, 0, 0), mat=None, rot=(math.pi/2, 0, 0), parent=None, extrude=0.002):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = body; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.extrude = extrude
    o = bpy.data.objects.new('t', cu); o.location = loc; o.rotation_euler = rot
    if mat: cu.materials.append(mat)
    return link(o, parent)

def arrow(name, mat, length=0.8, parent=None):
    """Flat 3D arrow pointing +X, tip at origin."""
    l = length; pts = [(-l, -0.07), (-0.3, -0.07), (-0.3, -0.2), (0, 0), (-0.3, 0.2), (-0.3, 0.07), (-l, 0.07)]
    v = [(x, -0.03, z) for x, z in pts] + [(x, 0.03, z) for x, z in pts]; n = len(pts)
    f = [tuple(range(n)), tuple(range(n, 2*n))[::-1]] + [(i, i+n, (i+1) % n + n, (i+1) % n) for i in range(n)]
    return mesh_obj(name, v, f, mat, False, parent)

# ---------- camera & lights ----------
def camera(loc=(0, -9, 3), target=(0, 0, 1.5), lens=70, fstop=0.16):
    """Returns (cam, aim). Move cam.location / aim.location per frame; focus follows the aim point."""
    c = bpy.data.cameras.new('cam'); c.lens = lens; c.sensor_fit = 'VERTICAL'; c.sensor_height = 36
    cam = link(bpy.data.objects.new('cam', c)); cam.location = loc
    aim = empty('aim', target)
    tc = cam.constraints.new('TRACK_TO'); tc.target = aim; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
    if fstop:
        c.dof.use_dof = True; c.dof.focus_object = aim; c.dof.aperture_fstop = fstop
    bpy.context.scene.camera = cam
    return cam, aim

def area(loc, energy, size=2.0, color=(1, 1, 1), target=(0, 0, 1)):
    l = bpy.data.lights.new('a', 'AREA'); l.energy = energy; l.size = size; l.color = color
    o = link(bpy.data.objects.new('a', l)); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o

def world(color=(0.05, 0.055, 0.07), strength=1.0):
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w
    bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs['Color'].default_value = (*color, 1); bg.inputs['Strength'].default_value = strength
    return bg

def studio_lights(dim=1.0):
    """Warm key from front-left, cool rim from back-right, soft fill. Returns dict."""
    return dict(key=area((-4, -4, 6), 550*dim, 2.5, (1.0, 0.86, 0.68)),
                fill=area((5, -5, 2.5), 140*dim, 4, (0.75, 0.85, 1.0)),
                rim=area((3.5, 3, 4.5), 420*dim, 1.2, (0.55, 0.75, 1.0)),
                bg=area((-2.5, 2.5, 5.5), 180*dim, 1.5, (1.0, 0.7, 0.42), target=(0, 6, 2)))

# ---------- the workshop set (shared by every lit shot) ----------
def bench():
    wood = noisy('benchwood', tuple(v*0.7 for v in PALETTE['bench']), tuple(v*1.2 for v in PALETTE['bench']), scale=(1.0, 14, 14), noise=1.6, rough=0.24, coat=0.45)
    return box('bench', (30, 36, 0.5), (0, -12.5, -0.25), wood, 0.04)

def workshop(with_bench=True):
    """Back wall with pegboard, shelves, books, clock, plant, jars, tools. Sits behind at y~5.5 (soft in DOF)."""
    import random
    r = random.Random(7)
    if with_bench: bench()
    wall = mat('wall', PALETTE['wall'], 0.7); hole = mat('hole', PALETTE['wall_hole'], 0.9)
    box('wall', (30, 0.2, 18), (0, 6, 5), wall, 0)
    hm = bpy.data.meshes.new('holem'); bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, radius=0.045, segments=10); bm.to_mesh(hm); bm.free(); hm.materials.append(hole)
    for i in range(-20, 21):
        for k in range(0, 24):
            o = bpy.data.objects.new('h', hm); o.location = (i*0.36, 5.89, 0.2 + k*0.36); o.rotation_euler = (math.pi/2, 0, 0); link(o)
    wood = noisy('shelfwood', tuple(v*0.7 for v in PALETTE['wood']), PALETTE['wood'], scale=(1, 10, 10), noise=2, rough=0.45)
    cols = [(0.28, 0.035, 0.02), (0.05, 0.11, 0.09), (0.45, 0.19, 0.03), (0.06, 0.05, 0.12), (0.55, 0.45, 0.28), (0.18, 0.07, 0.03)]
    gold = mat('gold', (0.8, 0.55, 0.2), 0.3, 1.0)
    books = [mat(f'book{i}', c, 0.55) for i, c in enumerate(cols)]
    def shelf(x, z, w):
        box('shelf', (w, 0.8, 0.14), (x, 5.5, z), wood)
    def book_row(x, z, n):
        for i in range(n):
            w = r.uniform(0.17, 0.27); h = r.uniform(1.0, 1.45)
            box('bk', (w, 0.6, h), (x + w/2, 5.45, z + 0.07 + h/2), r.choice(books), 0.025)
            for dz in (0.18, h - 0.18):
                box('band', (w*0.92, 0.02, 0.045), (x + w/2, 5.14, z + 0.07 + dz), gold, 0)
            x += w + 0.015
    shelf(-2.4, 1.0, 4.0); book_row(-4.2, 1.0, 13)
    shelf(-1.9, 3.7, 3.6); book_row(-3.6, 3.7, 4)
    shelf(2.6, 2.9, 2.8); shelf(3.0, 5.4, 3.0); book_row(2.2, 5.4, 6)
    # alarm clock
    brass = mat('brass', (0.75, 0.48, 0.16), 0.25, 1.0); face = mat('face', PALETTE['white'], 0.4); ink = mat('ink', (0.02, 0.02, 0.02), 0.5)
    cx, cz = -1.4, 4.42
    o = lathe('clock', [(0.02, -0.18), (0.6, -0.18), (0.66, -0.1), (0.66, 0.1), (0.6, 0.18), (0.52, 0.19)], brass, loc=(cx, 5.35, cz)); o.rotation_euler = (math.pi/2, 0, 0)
    o = lathe('cface', [(0.001, 0), (0.53, 0)], face, loc=(cx, 5.18, cz)); o.rotation_euler = (math.pi/2, 0, 0)
    for k in range(12):
        a = k*math.pi/6
        box('tick', (0.025, 0.01, 0.09), (cx + 0.43*math.sin(a), 5.165, cz + 0.43*math.cos(a)), ink, 0, rot=(0, a, 0))
    tube('hh', [(cx, 5.15, cz), (cx - 0.2, 5.15, cz + 0.14)], 0.022, ink); tube('mh', [(cx, 5.14, cz), (cx + 0.12, 5.14, cz + 0.37)], 0.015, ink)
    for s in (-1, 1):
        lathe('bell', [(0.22, 0), (0.19, 0.12), (0.1, 0.19), (0.001, 0.21)], brass, loc=(cx + s*0.42, 5.35, cz + 0.55))
    # potted plant
    pot = mat('pot', (0.55, 0.19, 0.08), 0.6); leaf = mat('leaf', (0.04, 0.2, 0.045), 0.5)
    lathe('pot', [(0.001, 0), (0.5, 0), (0.68, 0.95), (0.74, 0.97), (0.74, 1.12), (0.66, 1.12), (0.64, 1.0), (0.001, 1.0)], pot, loc=(2.3, 4.2, 0))
    for i in range(38):
        a = r.uniform(0, 6.28); sp = r.uniform(0.2, 0.9); h = r.uniform(0.7, 1.6)
        base = Vector((2.3, 4.2, 1.0))
        pts = [base + Vector((math.cos(a)*sp*u, math.sin(a)*sp*u*0.5, h*u - 0.35*sp*u*u)) for u in (0, .25, .5, .75, 1)]
        o = tube('leaf', pts, 0.07, leaf, res=2)
        for j, p in enumerate(o.data.splines[0].points): p.radius = (0.8, 1.0, 0.8, 0.5, 0.02)[j]
    # jars + rolls on right shelf
    lathe('jar', [(0.001, 0), (0.36, 0), (0.38, 0.7), (0.26, 0.82), (0.26, 0.92)], clear_plastic('jarglass'), loc=(1.9, 5.45, 2.97))
    lathe('can', [(0.001, 0), (0.32, 0), (0.32, 0.75), (0.001, 0.75)], mat('tin', (0.45, 0.47, 0.5), 0.3, 1.0), loc=(3.2, 5.45, 2.97))
    tape = mat('tape', (0.75, 0.68, 0.45), 0.4)
    for x in (0.7, 1.45):
        o = lathe('roll', [(0.16, -0.09), (0.34, -0.09), (0.34, 0.09), (0.16, 0.09), (0.16, -0.09)], tape, loc=(x, 5.7, 4.7)); o.rotation_euler = (math.pi/2, 0, 0)
    # hanging tools
    steel = mat('steel', (0.55, 0.57, 0.6), 0.28, 1.0); grip = mat('grip', PALETTE['orange'], 0.4)
    for x, z, L in ((0.45, 3.4, 1.2), (1.0, 3.2, 0.9), (4.4, 4.2, 1.3), (-4.3, 4.6, 1.1)):
        tube('shaft', [(x, 5.75, z - L), (x, 5.75, z)], 0.045, steel)
        tube('handle', [(x, 5.75, z), (x, 5.75, z + 0.65)], 0.13, grip)

# ---------- render ----------
def setup_render(samples=20, res=(540, 960)):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    c = sc.cycles
    c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.04
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    c.max_bounces = 6; c.diffuse_bounces = 2; c.glossy_bounces = 3; c.transmission_bounces = 6; c.transparent_max_bounces = 12
    c.caustics_reflective = False; c.caustics_refractive = False; c.sample_clamp_indirect = 4
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100
    sc.render.use_persistent_data = True
    sc.render.image_settings.file_format = 'PNG'
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
