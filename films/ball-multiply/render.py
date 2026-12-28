"""Blender render of renders/sim.npz. python render.py [--still T ...]. Full runs are resumable."""
import sys, os, math, time
import numpy as np
ROOT = os.path.dirname(os.path.abspath(__file__)); os.chdir(ROOT); sys.path.insert(0, ROOT)
import bpy, bmesh
from common import *

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
S = 0.01                                                    # pixels -> Blender units
def W3(x, y, depth=0.0): return (x * S, depth, y * S)
def link(o): sc.collection.objects.link(o); return o
def lin(c): return tuple((v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c)

def material(name):
    m = bpy.data.materials.new(name); m.node_tree.nodes.clear(); nt = m.node_tree
    return m, nt, nt.nodes.new('ShaderNodeOutputMaterial')

def ball_material():
    """Self-lit sphere shaded by view angle; colour comes from each object."""
    m, nt, out = material('ball')
    info = nt.nodes.new('ShaderNodeObjectInfo'); lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 1.35; mr.inputs['To Max'].default_value = 0.35
    em = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(lw.outputs['Facing'], mr.inputs['Value']); nt.links.new(info.outputs['Color'], em.inputs['Color'])
    nt.links.new(mr.outputs[0], em.inputs['Strength']); nt.links.new(em.outputs[0], out.inputs['Surface'])
    return m

def emit(name, color, k=1.0):
    m, nt, out = material(name); em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*lin(color), 1); em.inputs['Strength'].default_value = k
    nt.links.new(em.outputs[0], out.inputs['Surface']); return m, em

def metal(name, color, rough):
    m, nt, out = material(name); b = nt.nodes.new('ShaderNodeBsdfPrincipled')
    b.inputs['Base Color'].default_value = (*lin(color), 1); b.inputs['Metallic'].default_value = 0.75; b.inputs['Roughness'].default_value = rough
    nt.links.new(b.outputs[0], out.inputs['Surface']); return m

def box(name, sx, sy, sz, mat, bevel=0.03):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    o = link(bpy.data.objects.new(name, me))
    if bevel: md = o.modifiers.new('b', 'BEVEL'); md.width = bevel; md.segments = 3; me.shade_smooth()
    return o

# balls: one mesh, instanced
me = bpy.data.meshes.new('sphere'); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0); bm.to_mesh(me); bm.free()
me.shade_smooth(); me.materials.append(ball_material())
balls = []
def ball(i):
    while len(balls) <= i:
        o = link(bpy.data.objects.new('b', me)); o.rotation_mode = 'QUATERNION'; balls.append(o)
    return balls[i]

# ring + progress ticks
ring_m, ring_em = emit('ring', (0.92, 0.93, 1.0), 1.0)
cu = bpy.data.curves.new('ring', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 2.2 * S; cu.bevel_resolution = 2
sp = cu.splines.new('POLY'); K = 240; sp.points.add(K - 1); sp.use_cyclic_u = True
for i in range(K): a = math.tau * i / K; sp.points[i].co = (*W3(R * math.cos(a), R * math.sin(a)), 1)
cu.materials.append(ring_m); ring = link(bpy.data.objects.new('ring', cu))
tick_off, _ = emit('tickoff', (0.22, 0.23, 0.3)); tick_on, tick_em = emit('tickon', (0.95, 0.95, 1.0), 1.1)
ticks = []
for i in range(96):
    a = math.pi / 2 - math.tau * i / 96
    o = box(f't{i}', 2.6 * S, 2 * S, 9 * S, tick_off, 0)
    o.location = W3((R + 13) * math.cos(a), (R + 13) * math.sin(a)); o.rotation_euler.y = math.pi / 2 - a
    ticks.append(o)

# pistons, rods, wall mounts
steel = metal('steel', (0.62, 0.64, 0.74), 0.38); dark = metal('dark', (0.05, 0.05, 0.08), 0.6)
orange, _ = emit('orange', (1.0, 0.47, 0.12), 1.25)
pistons = []
for side in (-1, 1):
    body = box('piston', PW * S, 0.5, PH * S, steel, 0.06)
    stripe = box('stripe', 4 * S, 0.54, (PH - 10) * S, orange, 0.01); stripe.parent = body; stripe.location = (-side * (PW / 2 - 1) * S, 0, 0)
    for k in range(5):
        slot = box('slot', 17 * S, 0.02, 9 * S, dark, 0.008); slot.parent = body; slot.location = (0, -0.26, (76 - 38 * k) * S)
    rod = box('rod', 1.0, 0.14, ROD * S, steel, 0.02)
    mount = box('mount', 27 * S, 0.34, 60 * S, steel, 0.05); mount.location = W3(side * (R + 22), 0)
    lamp = box('lamp', 9 * S, 0.02, 32 * S, orange, 0.004); lamp.location = W3(side * (R + 22), 0, -0.18)
    pistons.append((side, body, rod))
flash_m, flash_em = emit('flash', (1.0, 0.86, 0.95), 3.0)
flash = box('flash', 1.0, 0.1, (PH - 16) * S, flash_m, 0.03)

# burst: ring fragments flying outward
spark_m, _ = emit('spark', (1.0, 0.72, 0.35), 2.4)
rng = np.random.default_rng(9)
sparks = [(box(f's{i}', 3 * S, 0.02, float(rng.uniform(22, 60)) * S, spark_m, 0), math.tau * i / 46 + float(rng.uniform(-0.05, 0.05)),
           float(rng.uniform(350, 900)), float(rng.uniform(-2.5, 2.5))) for i in range(46)]

cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = W * S; cam.sensor_fit = 'HORIZONTAL'
co = link(bpy.data.objects.new('c', cam)); dist = 12.0
co.location = ((W / 2 - CX) * S, -dist, (CY - H / 2) * S); co.rotation_euler = (math.pi / 2, 0, 0); sc.camera = co
world = bpy.data.worlds.new('w'); sc.world = world
bg = world.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (*lin((0.022, 0.022, 0.045)), 1)
for loc, energy, color in (((-4, -5, 4), 260, (1, 0.95, 0.9)), ((5, -3, -2), 110, (0.6, 0.7, 1.0))):
    l = bpy.data.lights.new('a', 'AREA'); l.energy = energy; l.size = 3; l.color = color
    lo = link(bpy.data.objects.new('a', l)); lo.location = loc
    lo.rotation_euler = (-lo.location).to_track_quat('-Z', 'Y').to_euler()

sc.render.engine = 'CYCLES'; c = sc.cycles
c.samples = 12; c.use_denoising = False; c.max_bounces = 2; c.diffuse_bounces = 1; c.glossy_bounces = 2
c.use_adaptive_sampling = True; c.adaptive_threshold = 0.03
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.use_persistent_data = True
sc.view_settings.view_transform = 'Standard'
sc.render.image_settings.file_format = 'PNG'

D = np.load('renders/sim.npz'); off, P, V, C, counts = D['off'], D['pos'], D['vel'], D['col'], D['counts']
from mathutils import Vector

def pose(f):
    t = f / FPS
    p, v, cl = P[off[f]:off[f+1]], V[off[f]:off[f+1]], C[off[f]:off[f+1]]
    n = len(p); r = radius(n) if n < LIMIT else radius(LIMIT)
    exploding = BURST <= t < RESET
    for i in range(n):
        o = ball(i); sp = float(np.hypot(v[i, 0], v[i, 1]))
        st = 1 + min(sp / 4000, 0.2) if n > 1 else 1.0          # stretch along the direction of travel
        o.location = W3(float(p[i, 0]), float(p[i, 1]), ((i * 7919) % 97 / 97 - 0.5) * 0.16)
        o.scale = (r * S, r * S, r * S * st)
        o.rotation_quaternion = Vector((float(v[i, 0]), 0, float(v[i, 1]))).to_track_quat('Z', 'Y') if sp > 1 else (1, 0, 0, 0)
        k = cl[i]; o.color = (*lin(PALETTE[k]), 1) if k >= 0 else (1, 1, 1, 1)
        o.hide_render = False
    for o in balls[n:]: o.hide_render = True
    g = half_gap(t)
    for side, body, rod in pistons:
        x = side * (g + PW / 2); body.location = W3(x, 0)
        x0, x1 = side * (g + PW), side * (R + 12)
        rod.location = W3((x0 + x1) / 2, 0); rod.scale = (abs(x1 - x0) * S, 1, 1)
    flash.hide_render = not (g < 30 and t < BURST)
    flash.scale = (max(2 * g, 6) * S, 1, 1); flash_em.inputs['Strength'].default_value = 3.5 * max(0, 1 - g / 30)
    heat = float(np.clip((counts[f] - 1400) / 1500, 0, 1)) if t < RESET else 0.0
    base = np.array((0.92, 0.93, 1.0)); hot = np.array((1.0, 0.27, 0.2)); mid = np.array((1.0, 0.78, 0.45))
    rc = base + (mid - base) * min(heat * 2, 1) if heat < 0.5 else mid + (hot - mid) * (heat - 0.5) * 2
    ring_em.inputs['Color'].default_value = (*lin(rc), 1); tick_em.inputs['Color'].default_value = (*lin(rc), 1)
    ring.hide_render = exploding
    lit = int(round(96 * counts[f] / LIMIT)) if t < RESET else 0
    for i, o in enumerate(ticks):
        o.hide_render = exploding; o.data = o.data; o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = tick_on if i < lit else tick_off
    for o, a, speed, spin in sparks:
        o.hide_render = not exploding
        d = R + speed * max(0, t - BURST)
        o.location = W3(d * math.cos(a), d * math.sin(a), -0.1); o.rotation_euler.y = math.pi / 2 - a + spin * max(0, t - BURST)

def shot(f, path):
    pose(f); sc.render.filepath = path; t0 = time.time(); bpy.ops.render.render(write_still=True)
    print(f'RENDERED {f} {time.time() - t0:.1f}s', flush=True)

os.makedirs('renders/frames', exist_ok=True); os.makedirs('renders/stills', exist_ok=True)
if '--still' in sys.argv:
    for t in map(float, sys.argv[sys.argv.index('--still') + 1:]): shot(min(int(t * FPS), N - 1), f'{ROOT}/renders/stills/{t:.2f}.png')
else:
    for f in range(N):
        p = f'{ROOT}/renders/frames/{f:05d}.png'
        if not os.path.exists(p): shot(f, p + '.tmp.png'); os.replace(p + '.tmp.png', p)
