"""s07 (30-40): "a whole new world". Four hard cuts through the phone camera: leaf veins (30), salt crystals (32.4),
woven threads (34.7), and a screen picture diving into its red/green/blue stripes (37)."""
import math, random
import bpy
from mathutils import Vector
import lib, macro

CUTS = (30.0, 32.4, 34.7, 37.0, 40.0)


class Group(list):
    def add(self, o):
        self.append(o); return o

    def show(self, on):
        for o in self:
            o.hide_render = o.hide_viewport = not on


def area(g, loc, energy, size, color, target=(0, 0, 0)):
    l = g.add(lib.area(loc, energy, size, color, target))
    l.visible_camera = False
    return l


def build_leaf():
    g = Group()
    col, hgt = macro.leaf_maps()
    H, W = hgt.shape
    m = lib.image_mat('leafmacro', col, rough=0.42)
    nt = m.node_tree; b = lib.bsdf(m)
    tx = next(n for n in nt.nodes if n.type == 'TEX_IMAGE')
    nt.links.new(tx.outputs['Color'], b.inputs['Emission Color'])      # light shining through the leaf
    b.inputs['Emission Strength'].default_value = 0.42

    def z(u, v):
        hh = hgt[int((1 - v) * (H - 1)), int(u * (W - 1))]
        x, y = (u - 0.5) * macro.LEAF_W, (v - 0.5) * macro.LEAF_H
        return 0.1 * float(hh) + macro.curve_drop(x, y)
    g.add(macro.grid_mesh('leafpatch', macro.LEAF_W, macro.LEAF_H, 290, 470, z, m))
    area(g, (-4.5, 2.5, 2.2), 230, 1.2, (1.0, 0.9, 0.68))
    area(g, (4, -3, 4), 90, 3, (0.7, 0.85, 1.0))
    # two dew droplets for scale and sparkle
    water = lib.water('dew')
    for x, y, r in ((0.42, 0.55, 0.17), (-0.62, -0.5, 0.09)):
        o = g.add(lib.lathe('dewdrop', [(r*math.cos(a), r*0.65*math.sin(a)) for a in [math.pi/2*i/12 for i in range(12)]] + [(0.001, r*0.65)],
                            water, 40, (x, y, 0.07 + macro.curve_drop(x, y))))
    return g


def build_salt():
    g = Group(); r = random.Random(21)
    bg = macro.bokeh('s07_saltbg.png', (6, 12, 30), [(14, 50, 78), (40, 20, 70), (4, 8, 22), (20, 80, 96), (90, 48, 40)])
    g.add(macro.grid_mesh('saltbg', 8.6, 12.4, 1, 1, lambda u, v: -3.4, lib.image_mat('saltbgm', bg, emit=1.0)))
    salt = lib.mat('salt', (0.93, 0.96, 1.0), 0.07, transmission=0.93, ior=1.5, emit=(0.6, 0.75, 1.0), emit_strength=0.035)
    core = lib.mat('saltcore', (0.95, 0.95, 0.98), 0.3, transmission=0.6, ior=1.5, emit=(1.0, 0.93, 0.85), emit_strength=0.12)

    def crystal(x, y, s, yaw, tx, ty, hopper):
        z = macro.curve_drop(x, y) + s * 0.3
        root = g.add(lib.empty('crystal', (x, y, z))); root.rotation_euler = (tx, ty, yaw)
        hz = s * r.uniform(0.6, 0.85)
        g.add(lib.box('xtal', (s, s * r.uniform(0.88, 1.1), hz), mat=salt, bevel=s * 0.045, parent=root))
        if hopper:                      # stepped square terraces, the signature of table salt
            for i, f in enumerate((0.74, 0.5, 0.27)):
                for a in range(4):
                    L = s * f
                    px, py = ((0, L/2), (-L/2, 0), (0, -L/2), (L/2, 0))[a]
                    dims = (L + s*0.05, s*0.05, s*0.045) if a % 2 == 0 else (s*0.05, L + s*0.05, s*0.045)
                    g.add(lib.box('step', dims, (px, py, hz/2 + s*0.022*(1 + i*0.5)), core, s*0.012, root))
        elif r.random() < 0.6:          # cloudy inclusion
            g.add(lib.box('incl', (s*0.28, s*0.28, hz*0.3), (r.uniform(-.1, .1)*s, r.uniform(-.1, .1)*s, 0), core, s*0.02, root,
                          rot=(0, 0, r.uniform(0, 1.5))))

    placed = [(0.02, 0.18, 1.05)]
    crystal(0.02, 0.18, 1.05, 0.42, 0.1, -0.08, True)
    for x, y, s, hop in ((-0.85, 1.05, 0.62, True), (0.82, -0.78, 0.7, True), (0.78, 1.3, 0.46, False), (-0.72, -0.72, 0.52, False)):
        placed.append((x, y, s)); crystal(x, y, s, r.uniform(0, 1.5), r.uniform(-.2, .2), r.uniform(-.2, .2), hop)
    tries = 0
    while len(placed) < 46 and tries < 3000:
        tries += 1
        x, y, s = r.uniform(-1.8, 1.8), r.uniform(-2.9, 2.9), r.uniform(0.16, 0.56)
        if all(math.hypot(x - a, y - b) > (s + c) * 0.62 for a, b, c in placed):
            placed.append((x, y, s)); crystal(x, y, s, r.uniform(0, 1.5), r.uniform(-.25, .25), r.uniform(-.25, .25), False)
    for i in range(110):
        x, y = r.uniform(-1.8, 1.8), r.uniform(-3, 3); s = r.uniform(0.025, 0.07)
        g.add(lib.box('grain', (s, s, s), (x, y, macro.curve_drop(x, y)), salt, s*0.1, rot=(r.random(), r.random(), r.random())))
    area(g, (-3.5, 2.0, 2.5), 200, 0.8, (1.0, 0.82, 0.6))
    area(g, (3.5, -2.5, 3.0), 150, 1.0, (0.55, 0.75, 1.0))
    area(g, (1.0, 3.5, 0.8), 180, 1.0, (0.8, 0.6, 1.0))
    area(g, (0, 0, -2.6), 110, 2.5, (0.7, 0.85, 1.0), (0, 0, 2))
    return g


def build_fabric():
    g = Group(); r = random.Random(9)
    sp, amp, W, H = 0.34, 0.085, 4.4, 6.8

    def yarn(name, c):
        return lib.noisy(name, tuple(v * 0.6 for v in c), tuple(min(1, v * 1.35) for v in c), scale=(22, 22, 22), noise=2.5, rough=0.62)
    warp = [yarn('warp0', (0.008, 0.07, 0.34)), yarn('warp1', (0.006, 0.22, 0.27))]
    weft = [yarn('weft0', (0.82, 0.19, 0.035)), yarn('weft1', (0.75, 0.6, 0.38)), yarn('weft2', (0.78, 0.38, 0.02))]

    def thread(along_y, i, m):
        L = H if along_y else W
        c0 = i * sp; n = int(L / 0.035)
        off = r.uniform(-0.008, 0.008); ph0 = r.uniform(0, 6.28)
        for k in range(3):
            pts, rad = [], []
            for j in range(n + 1):
                a = -L/2 + L * j / n
                wave = amp * math.cos(math.pi * (a / sp + i))
                if not along_y: wave = -wave
                ph = ph0 + k * math.tau / 3 + a * 9.5
                side = c0 + off + 0.056 * math.cos(ph) + 0.012 * math.sin(a * 3.1 + i)
                x, y = (side, a) if along_y else (a, side)
                pts.append((x, y, wave + 0.04 * math.sin(ph) + macro.curve_drop(x, y)))
                rad.append(1.0 + 0.1 * math.sin(a * 7 + i * 3 + k))
            o = g.add(lib.tube('yarn', pts, 0.062, m, res=2))
            for p, q in zip(o.data.splines[0].points, rad): p.radius = q

    for i in range(-6, 7):
        thread(True, i, warp[(i // 2) % 2])
    for j in range(-10, 11):
        thread(False, j, weft[(0, 0, 0, 1, 2, 2, 1)[j % 7]])
    hairs = [lib.mat('hairb', (0.12, 0.35, 0.7), 0.6, emit=(0.1, 0.3, 0.7), emit_strength=0.12),
             lib.mat('haira', (0.9, 0.55, 0.25), 0.6, emit=(0.9, 0.5, 0.2), emit_strength=0.12)]
    for h in range(170):
        x, y = r.uniform(-1.8, 1.8), r.uniform(-3, 3); a = r.uniform(0, 6.28); L = r.uniform(0.15, 0.55)
        pts = []
        for j in range(8):
            u = j / 7; bend = 0.08 * math.sin(u * 4 + h)
            px = x + math.cos(a) * L * u - math.sin(a) * bend; py = y + math.sin(a) * L * u + math.cos(a) * bend
            pts.append((px, py, 0.1 + 0.2 * math.sin(math.pi * u) + macro.curve_drop(px, py)))
        g.add(lib.tube('fibre', pts, 0.0045, r.choice(hairs), res=1))
    g.add(macro.grid_mesh('clothbg', 11, 15, 1, 1, lambda u, v: -3.8, lib.mat('clothbgm', (0.006, 0.01, 0.02), 1.0)))
    area(g, (-4, 3, 2.2), 260, 1.0, (1.0, 0.85, 0.62))
    area(g, (4, -3, 3.5), 110, 2.5, (0.65, 0.8, 1.0))
    area(g, (2, 4, 1.5), 90, 0.8, (0.8, 0.9, 1.0))
    return g


# ---- the screen ----
SW = 3.2
SH = SW * 16 / 9
PPU = macro.PIC[0] / SW                 # picture pixels per unit at scale 1


def screen_material():
    sharp, soft = macro.picture()
    m = bpy.data.materials.new('subpx'); nt = m.node_tree; nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new

    def math_(op, a, b=None):
        n = N('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        return n.outputs[0]

    def step(x, edge, soft_):
        n = N('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'
        L(x, n.inputs['Value'])
        L(math_('SUBTRACT', edge, soft_), n.inputs['From Min']); L(math_('ADD', edge, soft_), n.inputs['From Max'])
        return n.outputs['Result']

    def mix(f, a, b):
        n = N('ShaderNodeMix'); n.data_type = 'RGBA'
        if isinstance(f, (int, float)): n.inputs[0].default_value = f
        else: L(f, n.inputs[0])
        L(a, n.inputs[6]); L(b, n.inputs[7])
        return n.outputs[2]

    def vmath(op, a, b):
        n = N('ShaderNodeVectorMath'); n.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, tuple): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        return n.outputs[0]

    def img(p, interp):
        n = N('ShaderNodeTexImage'); n.image = bpy.data.images.load(p); n.extension = 'EXTEND'; n.interpolation = interp
        return n.outputs['Color']

    def value(name, v):
        n = N('ShaderNodeValue'); n.name = name; n.outputs[0].default_value = v
        return n.outputs[0]

    tc = N('ShaderNodeTexCoord')
    # 0 at frame centre, 1 toward the edges: water-drop optics go soft there
    w = vmath('SUBTRACT', tc.outputs['Window'], (0.5, 0.5, 0.0))
    ln = N('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L(vmath('MULTIPLY', w, (1.9, 1.7, 0.0)), ln.inputs[0])
    edge = N('ShaderNodeMapRange'); edge.interpolation_type = 'SMOOTHSTEP'
    edge.inputs['From Min'].default_value = 0.45; edge.inputs['From Max'].default_value = 1.0
    L(ln.outputs['Value'], edge.inputs['Value']); edge = edge.outputs['Result']

    cells = vmath('MULTIPLY', tc.outputs['UV'], (macro.PIC[0], macro.PIC[1], 1.0))
    fr = N('ShaderNodeSeparateXYZ'); L(vmath('FRACTION', cells, (0, 0, 0)), fr.inputs[0])
    fx, fy = fr.outputs['X'], fr.outputs['Y']
    soft_ = math_('ADD', 0.022, math_('MULTIPLY', edge, 0.1))

    def band(x, a, b):
        return math_('MULTIPLY', step(x, a, soft_), math_('SUBTRACT', 1.0, step(x, b, soft_)))
    tall = band(fy, 0.08, 0.92)
    mask = N('ShaderNodeCombineXYZ')
    for i, (a, b) in enumerate(((0.05, 0.31), (0.37, 0.63), (0.69, 0.95))):
        L(math_('MULTIPLY', band(fx, a, b), tall), mask.inputs[i])
    lit = vmath('ADD', vmath('MULTIPLY', mask.outputs[0], (1.25, 1.25, 1.25)), (0.025, 0.025, 0.025))

    hard = img(sharp, 'Closest')
    picture = mix(edge, img(sharp, 'Cubic'), img(soft, 'Linear'))     # soft edges while it is still "a picture"
    blocks = mix(value('blocks', 0.0), picture, hard)
    stripes = vmath('MULTIPLY', hard, lit)
    out_col = mix(value('stripes', 0.0), blocks, stripes)
    em = N('ShaderNodeEmission'); L(out_col, em.inputs['Color'])
    out = N('ShaderNodeOutputMaterial'); L(em.outputs[0], out.inputs['Surface'])
    return m


def build():
    lib.world((0.004, 0.005, 0.008))
    cam = macro.macro_camera()
    leaf, salt, fabric = build_leaf(), build_salt(), build_fabric()
    sm = screen_material()
    scr_g = Group()
    scr = scr_g.add(macro.grid_mesh('lcd', SW, SH, 1, 1, lambda u, v: 0.0, sm))
    macro.viewfinder(cam)
    groups = (leaf, salt, fabric, scr_g)
    # dive point on the screen: snap to the middle of a picture pixel
    tu = (int(macro.PIX_TARGET[0] * macro.PIC[0]) + 0.5) / macro.PIC[0]
    tv = (int((1 - macro.PIX_TARGET[1]) * macro.PIC[1]) + 0.5) / macro.PIC[1]
    P = Vector(((tu - 0.5) * SW, (tv - 0.5) * SH, 0))

    def update(t):
        i = 0 if t < CUTS[1] else 1 if t < CUTS[2] else 2 if t < CUTS[3] else 3
        for k, g in enumerate(groups):
            g.show(k == i)
        a, b = CUTS[i], CUTS[i + 1]
        u = lib.clamp((t - a) / (b - a)); e = 1 - (1 - u) ** 1.7        # quick at the cut, settling
        sc = bpy.context.scene
        # true colours on the screen shot (AgX would grey the pure red/green/blue)
        sc.view_settings.view_transform = 'Standard' if i == 3 else 'AgX'
        sc.view_settings.look = 'None' if i == 3 else 'AgX - Medium High Contrast'
        if i == 0:
            macro.look(cam, (lib.lerp(-0.12, 0.14, u), lib.lerp(-0.2, 0.22, u), 0.05), lib.lerp(12.7, 11.0, e),
                       tilt=0.1, roll=lib.lerp(-0.04, 0.03, u), aperture=0.42)
        elif i == 1:
            macro.look(cam, (lib.lerp(0.14, -0.05, u), lib.lerp(0.0, 0.2, u), 0.35), lib.lerp(12.4, 10.7, e),
                       tilt=0.34, roll=lib.lerp(0.09, -0.02, u), aperture=0.34)
        elif i == 2:
            macro.look(cam, (lib.lerp(-0.25, 0.25, u), lib.lerp(-0.3, 0.25, u), 0.08), lib.lerp(11.8, 10.6, e),
                       tilt=0.22, roll=lib.lerp(-0.26, -0.16, u), aperture=0.42)
        else:
            macro.look(cam, (0, 0, 0), 12.5 - 0.15 * u)
            dive = lib.ease(t, 37.55, 39.6)
            s = math.exp(math.log(78) * dive) * (1 + 0.035 * (t - 37.0))     # exponential: steady zoom
            scr.scale = (s, s, 1)
            centre = P * (1 - lib.ease(t, 37.4, 38.7))                       # bring the dive point to the middle
            scr.location = centre - P * s
            px = 540 * s / (PPU * 12.5 * 36 / macro.LENS * 9 / 16)           # output pixels per picture pixel
            nodes = sm.node_tree.nodes
            nodes['blocks'].outputs[0].default_value = lib.ease(px, 3.0, 9.0)
            nodes['stripes'].outputs[0].default_value = lib.ease(px, 7.0, 34.0)
    return update
