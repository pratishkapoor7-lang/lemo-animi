"""Shared dark-room set for s01 / s08 / s09: table, off-white wall, closed box + lens, projected picture, beam.
build() returns a Room; Room.apply(...) sets EVERY animated property, so updates are pure functions of t."""
import bpy, math, os, random
from mathutils import Vector
import lib, props

WALL_Y = -9.0
PIC_W, PIC_H, PIC_Z = 9.2, 4.6, 4.7
CANVAS, INNER, MARGIN = (1440, 800), (1280, 640), 80
BLUR = [0, 6, 16, 34, 64]          # gaussian radius (px) of level 0..4


def make_textures():
    paths = [os.path.join(lib.TEX, f'd_blur{i}.png') for i in range(len(BLUR))]
    if all(os.path.exists(p) for p in paths): return paths
    from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageChops
    src = Image.open(os.path.join(lib.TEX, 'photo.png')).convert('RGB').resize(INNER, Image.LANCZOS)
    src = ImageEnhance.Contrast(ImageEnhance.Color(src).enhance(1.9)).enhance(1.35)
    pad = Image.new('RGB', CANVAS); pad.paste(src, (MARGIN, MARGIN))
    mask = Image.new('L', CANVAS, 0)
    ImageDraw.Draw(mask).rounded_rectangle([MARGIN + 8, MARGIN + 8, CANVAS[0] - MARGIN - 8, CANVAS[1] - MARGIN - 8], 30, fill=255)
    black = Image.new('RGB', CANVAS)
    sharp = Image.composite(pad, black, mask.filter(ImageFilter.GaussianBlur(7)))
    halo = sharp.filter(ImageFilter.GaussianBlur(38)).point(lambda v: int(v * 0.15))
    for i, (r, p) in enumerate(zip(BLUR, paths)):
        im = sharp.filter(ImageFilter.GaussianBlur(r)) if r else sharp
        im = ImageChops.screen(im, halo)
        tmp = p + f'.{os.getpid()}.tmp.png'; im.save(tmp); os.replace(tmp, p)
    return paths


def _additive(name):
    """Material that adds light on top of whatever is behind it. Returns (mat, node_tree, emission node)."""
    m = bpy.data.materials.new(name); nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); add = nt.nodes.new('ShaderNodeAddShader')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); em = nt.nodes.new('ShaderNodeEmission')
    nt.links.new(tr.outputs[0], add.inputs[0]); nt.links.new(em.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs['Surface'])
    return m, nt, em


def _no_shadow(o):
    o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False


class Room:
    def __init__(self):
        paths = make_textures()
        self.bg = lib.world((0.02, 0.025, 0.04), 1.0)
        tb = lib.bench(); tb.location.y = 6.6; tb.scale.y = 2.25      # longer table: no gap below it in frame
        wallm = lib.mat('offwhite', (0.56, 0.53, 0.47), 0.9)
        lib.box('dwall', (60, 0.2, 40), (0, WALL_Y - 0.11, 6), wallm, 0)

        # ---- box + lens ----
        self.bx = props.cardboard_box(lid_open=0)
        root = self.bx['root']
        self.lens = props.lens(parent=root); self.lens.location = (0, -props.BOX_L / 2 - 0.08, props.HOLE_Z)
        self.seam_m = lib.emission('seamglow', (1.0, 0.45, 0.22), 2.0)
        self.seam = lib.box('seam', (0.025, props.BOX_L - 0.5, 0.008), (0, 0, props.BOX_H + 0.058), self.seam_m, 0, root)
        self.ring_m = lib.emission('lensglow', (1.0, 0.62, 0.42), 0.0)
        ring = [(props.HOLE_R * math.cos(math.tau * i / 64), -props.BOX_L / 2 - 0.03, props.HOLE_Z + props.HOLE_R * math.sin(math.tau * i / 64)) for i in range(64)]
        self.ring = lib.tube('lring', ring, 0.05, self.ring_m, parent=root, cyclic=True)

        # ---- projected picture ----
        self.pic_m, nt, em = _additive('projpic')
        self.pic_em = em; self.weights = []
        acc = None
        for i, p in enumerate(paths):
            tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(p); tx.extension = 'CLIP'
            mul = nt.nodes.new('ShaderNodeVectorMath'); mul.operation = 'SCALE'
            nt.links.new(tx.outputs['Color'], mul.inputs[0]); self.weights.append(mul.inputs['Scale'])
            if acc is None: acc = mul.outputs[0]
            else:
                a = nt.nodes.new('ShaderNodeVectorMath'); a.operation = 'ADD'
                nt.links.new(acc, a.inputs[0]); nt.links.new(mul.outputs[0], a.inputs[1]); acc = a.outputs[0]
        nt.links.new(acc, em.inputs['Color'])
        sx, sy = CANVAS[0] / INNER[0], CANVAS[1] / INNER[1]
        self.pic = lib.plane_uv('proj', PIC_W * sx, PIC_H * sy, self.pic_m, (0, WALL_Y + 0.02, PIC_Z))
        # plane_uv faces -Y; turn it to face +Y (the camera). rot 180 about Z keeps it upright and unmirrored.
        self.pic.rotation_euler = (0, 0, math.pi)
        _no_shadow(self.pic)

        # ---- beam: nested faint frustums ----
        self.beams = []; self.beam_strength = []
        soft = bpy.data.images.load(paths[-1])
        for k, (scale, gain) in enumerate(((1.0, 0.45), (0.78, 0.35), (0.52, 0.35))):
            m, nt, em = _additive(f'beam{k}')
            uvp = nt.nodes.new('ShaderNodeUVMap'); uvp.uv_map = 'pic'
            tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = soft; tx.extension = 'EXTEND'
            nt.links.new(uvp.outputs[0], tx.inputs['Vector'])
            mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.inputs['Factor'].default_value = 0.6
            nt.links.new(tx.outputs['Color'], mix.inputs['A']); mix.inputs['B'].default_value = (1.0, 0.72, 0.6, 1)
            nt.links.new(mix.outputs['Result'], em.inputs['Color'])
            uvl = nt.nodes.new('ShaderNodeUVMap'); uvl.uv_map = 'len'
            sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(uvl.outputs[0], sep.inputs[0])
            mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0; mr.inputs['From Max'].default_value = 1
            nt.links.new(sep.outputs['X'], mr.inputs['Value'])
            nt.links.new(mr.outputs[0], em.inputs['Strength'])
            v = [(0, 0, 0)] * 8
            faces = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
            o = lib.mesh_obj(f'beam{k}', v, faces, m, False)
            corner_uv = [(0.08, 0.88), (0.92, 0.88), (0.92, 0.12), (0.08, 0.12)]   # TL TR BR BL (viewer's)
            up = o.data.uv_layers.new(name='pic'); ul = o.data.uv_layers.new(name='len')
            for poly in o.data.polygons:
                for li in poly.loop_indices:
                    vi = o.data.loops[li].vertex_index
                    up.data[li].uv = corner_uv[vi % 4]; ul.data[li].uv = (vi // 4, 0)
            _no_shadow(o)
            self.beams.append((o, scale)); self.beam_strength.append((mr, gain))

        # ---- volumetric haze inside the beam (closed frustum, noisy emissive volume) ----
        vm = bpy.data.materials.new('haze'); nt = vm.node_tree; nt.nodes.clear()
        out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
        em.inputs['Color'].default_value = (1.0, 0.68, 0.55, 1)
        geo = nt.nodes.new('ShaderNodeNewGeometry'); nz = nt.nodes.new('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = 0.8; nz.inputs['Detail'].default_value = 3
        nt.links.new(geo.outputs['Position'], nz.inputs['Vector'])
        mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.4; mr.inputs['From Max'].default_value = 0.65
        nt.links.new(nz.outputs['Fac'], mr.inputs['Value']); nt.links.new(mr.outputs[0], em.inputs['Strength'])
        nt.links.new(em.outputs[0], out.inputs['Volume'])
        faces = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0), (4, 5, 6, 7)]
        self.haze = lib.mesh_obj('haze', [(0, 0, 0)] * 8, faces, vm, False); _no_shadow(self.haze)
        self.haze_mr = mr

        # ---- dust in the beam ----
        self.dust_m = lib.emission('dust', (1.0, 0.8, 0.65), 0.6)
        import bmesh
        me = bpy.data.meshes.new('mote'); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0); bm.to_mesh(me); bm.free()
        me.materials.append(self.dust_m)
        r = random.Random(11); self.dust = []
        for i in range(420):
            o = bpy.data.objects.new('mote', me); lib.link(o); _no_shadow(o)
            self.dust.append((o, r.uniform(0.08, 0.85), r.uniform(-0.45, 0.45), r.uniform(-0.45, 0.45), r.uniform(0, 6.28), r.uniform(0.003, 0.012)))

        # ---- lights ----
        self.key = lib.area((-6, 6, 8), 0, 3.0, (1.0, 0.82, 0.62), (0, -2, 1.5))
        self.fill = lib.area((7, 3, 4), 0, 4.0, (0.8, 0.88, 1.0), (0, -1, 1))
        self.moon = lib.area((-7, -3, 6), 0, 2.0, (0.42, 0.6, 1.0), (0, 0, 1))
        self.top = lib.area((5, 4, 7), 0, 3.0, (0.5, 0.65, 1.0), (0, 0, 1))
        self.spill = lib.area((0, WALL_Y + 0.6, PIC_Z), 0, 6.0, (1.0, 0.56, 0.5), (0, 4, 0.5))
        self.spill.data.shape = 'RECTANGLE'; self.spill.data.size_y = 3.0
        self.side = lib.area((7.5, 2.5, 2.6), 0, 2.0, (1.0, 0.66, 0.42), (0, 0, 1))
        self.back = lib.area((-1.5, 9.0, 4.5), 0, 4.0, (1.0, 0.78, 0.62), (0, 0, 1.2))
        self.glow = lib.area((0, -3.3, 2.0), 0, 0.8, (1.0, 0.6, 0.4), (0, -3.6, 0))
        for l in (self.spill, self.glow, self.side, self.back): l.visible_camera = False
        self.back.visible_glossy = False
        self.spill.visible_glossy = False; self.glow.visible_glossy = False

        self.cam, self.aim = lib.camera((6, 14, 6.5), (0, -4, 2.5), 45, 1.4)
        self.cam.data.dof.focus_object = None

    # ------------------------------------------------------------------
    def apply(self, t, cam, aim, lens=45, focus=None, yaw=0.0, pic=1.0, blur=0.0, beam=1.0, lit=0.0, on=1.0, fstop=1.4, amb=1.0):
        """yaw: box rotation (rad, +turns the lens toward +X). pic/beam: 0..1. blur: 0..4. lit: room lights 0..1.
        on: how much the projector itself glows (seam, lens ring)."""
        self.cam.location = cam; self.aim.location = aim
        c = self.cam.data; c.lens = lens; c.dof.aperture_fstop = fstop
        c.dof.focus_distance = (Vector(focus if focus is not None else aim) - Vector(cam)).length
        self.bx['root'].rotation_euler.z = yaw
        # direction of the lens after yaw, and where it lands on the wall
        d = Vector((math.sin(yaw), -math.cos(yaw), 0))
        ya = max(-0.72, min(0.72, yaw)); px = math.tan(ya) * -WALL_Y; stretch = 1.0 / math.cos(ya)
        self.pic.location = (px, WALL_Y + 0.02, PIC_Z); self.pic.scale = (stretch, 1, 1)
        visible_pic = pic > 0.002
        self.pic.hide_render = self.pic.hide_viewport = not visible_pic
        b = max(0.0, min(blur, len(BLUR) - 1.0))
        for i, w in enumerate(self.weights): w.default_value = max(0.0, 1.0 - abs(b - i))
        self.pic_em.inputs['Strength'].default_value = 1.1 * pic * (1 - 0.04 * b)

        start = d * (props.BOX_L / 2 + 0.3); start.z = props.HOLE_Z
        side = Vector((math.cos(yaw), math.sin(yaw), 0))     # lens-plane +X
        hw, hh = PIC_W * stretch / 2, PIC_H / 2
        for (o, s), (mr, gain) in zip(self.beams, self.beam_strength):
            r = 0.55 * s
            # TL TR BR BL as the viewer (at +Y) sees them: viewer's left is +X
            near = [start + side * (r * sx) + Vector((0, 0, r * sz)) for sx, sz in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
            far = [Vector((px + sx * hw * s, WALL_Y + 0.05, PIC_Z + sz * hh * s)) for sx, sz in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
            for v, p in zip(o.data.vertices, near + far): v.co = p
            o.data.update()
            k = 0.06 * gain * beam
            mr.inputs['To Min'].default_value = k * 1.5; mr.inputs['To Max'].default_value = k * 0.22
            o.hide_render = o.hide_viewport = beam <= 0.002

        near = [start + side * (0.5 * sx) + Vector((0, 0, 0.5 * sz)) for sx, sz in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
        far = [Vector((px + sx * hw * 0.95, WALL_Y + 0.1, PIC_Z + sz * hh * 0.95)) for sx, sz in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
        for v, p in zip(self.haze.data.vertices, near + far): v.co = p
        self.haze.data.update(); self.haze_mr.inputs['To Max'].default_value = 0.055 * beam
        self.haze.hide_render = self.haze.hide_viewport = beam <= 0.05

        for o, v, u, w, ph, size in self.dust:
            v2 = (v + 0.012 * t) % 0.86 + 0.06
            far = Vector((px + (u + 0.03 * math.sin(0.7 * t + ph)) * hw * 2, WALL_Y, PIC_Z + (w + 0.03 * math.cos(0.5 * t + ph)) * hh * 2))
            near = start + side * (u * 0.9) + Vector((0, 0, w * 0.9))
            o.location = near.lerp(far, v2)
            o.scale = (size * (0.6 + 0.4 * math.sin(2.1 * t + ph)),) * 3
            o.hide_render = o.hide_viewport = beam <= 0.3

        self.seam_m_set(0.45 * on)
        lib.bsdf(self.ring_m).inputs['Emission Strength'].default_value = 3.0 * on
        for l in (self.spill, self.glow): l.hide_render = l.hide_viewport = on <= 0.001 and pic <= 0.001
        sharp_gain = 1 - 0.08 * b
        self.spill.location = (px, WALL_Y + 0.6, PIC_Z)
        self.spill.data.energy = 170 * pic * sharp_gain
        gp = d * (props.BOX_L / 2 + 0.9); self.glow.location = (gp.x, gp.y, 2.0)
        self.glow.rotation_euler = (Vector((d.x * 0.5, d.y * 0.5, -1.0))).to_track_quat('-Z', 'Y').to_euler()
        self.glow.data.energy = 45 * on
        self.key.data.energy = 850 * lit; self.fill.data.energy = 280 * lit
        self.moon.data.energy = 40 * amb; self.top.data.energy = 50 * amb
        self.side.data.energy = 38 * on
        self.back.data.energy = 30 * on * amb
        col = lib.lerp((0.002, 0.003, 0.008), (0.2, 0.18, 0.165), lit)
        self.bg.inputs['Color'].default_value = (*col, 1)

    def seam_m_set(self, k):
        lib.bsdf(self.seam_m).inputs['Emission Strength'].default_value = k
        self.seam.hide_render = self.seam.hide_viewport = k <= 0.01


def build():
    return Room()


def centred_aim(cam, dist_y, z, frac=0.0):
    """Aim point dist_y in front of the camera on the line to the picture centre (keeps picture centred).
    frac>0 leans toward the box."""
    x = cam[0] * (1 - dist_y / (cam[1] - WALL_Y)) - frac
    return Vector((x, cam[1] - dist_y, z))


def drift(t, amp=1.0):
    """Small hand-held-free camera drift."""
    return Vector((0.09 * math.sin(0.83 * t + 0.4), 0.05 * math.sin(0.57 * t + 2.0), 0.06 * math.sin(0.71 * t + 1.1))) * amp
