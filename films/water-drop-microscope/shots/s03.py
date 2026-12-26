"""s03 (7-12) phone lifts, orange case slides off it, phone rolls over and lands camera-side up."""
import math, random
import bpy, bmesh
from mathutils import Vector, Euler
import lib, props
from s01 import cam_at, ring, save_tex, PHONE_XY, GLASS_XY

CASE_BACK = 0.11                       # case thickness behind the phone
REST_UP_Z = props.PT/2 + CASE_BACK     # phone centre, screen up, in its case
REST_BACK_Z = props.PT/2 + 0.004       # phone centre, back up, no case

def wallpaper_tex():
    from PIL import Image, ImageDraw, ImageFilter
    W, H = 520, 1080; r = random.Random(5)
    im = Image.new('RGB', (W, H)); d = ImageDraw.Draw(im)
    for y in range(H):
        u = y/H; d.line((0, y, W, y), fill=(int(12 + 30*u), int(40 + 60*u), int(80 + 40*(1 - u))))
    blob = Image.new('RGB', (W, H), (0, 0, 0)); b = ImageDraw.Draw(blob)
    for x, y, rr, c in ((380, 300, 190, (230, 120, 40)), (120, 640, 240, (20, 150, 150)), (430, 900, 160, (200, 60, 70))):
        b.ellipse((x-rr, y-rr, x+rr, y+rr), fill=c)
    im = Image.blend(im, blob.filter(ImageFilter.GaussianBlur(70)), 0.45)
    ImageDraw.Draw(im).rounded_rectangle((W/2-80, H-40, W/2+80, H-28), 6, fill=(235, 240, 245))
    return save_tex('p_wall.png', im)

def _outline(w, h, r, seg=10):
    pts = []
    for cx, cy, a0 in ((w/2-r, h/2-r, 0), (-w/2+r, h/2-r, 90), (-w/2+r, -h/2+r, 180), (w/2-r, -h/2+r, 270)):
        pts += [(cx + r*math.cos(math.radians(a0 + 90*i/seg)), cy + r*math.sin(math.radians(a0 + 90*i/seg))) for i in range(seg+1)]
    return pts

def make_case():
    """Protective case in the phone's local frame: raised-lip bumper + back plate with a camera cut-out."""
    root = lib.empty('case')
    m = lib.mat('casem', lib.PALETTE['orange'], 0.42, coat=0.25)
    out = _outline(props.PW + 0.16, props.PH + 0.16, 0.29); inn = _outline(props.PW + 0.008, props.PH + 0.008, 0.224)
    n = len(out); z0, z1 = -props.PT/2 - 0.025, props.PT/2 + CASE_BACK
    v = [(x, y, z0) for x, y in out] + [(x, y, z1) for x, y in out] + [(x, y, z0) for x, y in inn] + [(x, y, z1) for x, y in inn]
    f = []
    for i in range(n):
        j = (i + 1) % n
        f += [(i, j, j+n, i+n), (i+2*n, i+3*n, j+3*n, j+2*n), (i+n, j+n, j+3*n, i+3*n), (i, i+2*n, j+2*n, j)]
    o = lib.mesh_obj('caseside', v, f, m, False, root)
    md = o.modifiers.new('bev', 'BEVEL'); md.width = 0.035; md.segments = 3; md.limit_method = 'ANGLE'
    back = props._rounded('caseback', props.PW + 0.02, props.PH + 0.02, CASE_BACK - 0.012, 0.23, m, (0, 0, props.PT/2 + 0.012 + (CASE_BACK - 0.012)/2), root)
    cut = props._rounded('casecut', 0.83, 1.08, 0.5, 0.22, m, (props.LENS_XY[0], props.LENS_XY[1] - 0.22, props.PT/2 + 0.05), root)
    cut.modifiers.clear(); cut.hide_render = True; cut.display_type = 'WIRE'
    bo = back.modifiers.new('hole', 'BOOLEAN'); bo.operation = 'DIFFERENCE'; bo.object = cut; bo.solver = 'EXACT'
    # a few moulded grip ribs
    dark = lib.mat('casedark', (0.35, 0.07, 0.008), 0.5)
    for s in (-1, 1):
        for k in range(6):
            lib.box('rib', (0.02, 0.09, 0.1), (s*(props.PW/2 + 0.082), -0.6 + k*0.17, 0.02), dark, 0.006, root)
    return root

def build():
    lib.workshop(); lib.world(); lib.studio_lights()
    cam, aim = lib.camera((0, -12, 6), (0, 0, 1), 62, 0.28)
    p = props.phone(screen_image=wallpaper_tex(), glow=0.8)['root']
    case = make_case()
    g = props.glass_of_water(); g.location = (*GLASS_XY, 0)
    acc = lib.emission('accm', lib.PALETTE['accent'], 2.5)
    lr = ring('lensring', props.LENS_R + 0.14, 0.018, acc)
    lr2 = ring('lensring2', props.LENS_R + 0.14, 0.012, acc)
    R = 1.3                                        # roll arrow around the phone's long axis
    arc = [(R*math.cos(a), 0, R*math.sin(a)) for a in (math.radians(20 + 140*i/40) for i in range(41))]
    aroot = lib.empty('arrowroot', (PHONE_XY[0], -1.0, 1.55))
    at = lib.tube('arc', arc, 0.028, acc, parent=aroot)
    head = lib.mesh_obj('head', [(-0.14, 0, 0), (0.14, 0, 0), (0, 0, -0.24)], [(0, 1, 2)], acc, False, aroot)
    a_end = math.radians(160)
    head.location = arc[-1]; head.rotation_euler = (0, -a_end, 0)

    def update(t):
        lift = lib.ease(t, 7.25, 8.05)
        land = lib.ease(t, 10.45, 11.1)
        flip = lib.ease(t, 9.35, 10.55)
        bounce = 0.07*math.sin(math.pi*lib.clamp((t - 11.1)/0.28))
        z = lib.lerp(lib.lerp(REST_UP_Z, 1.55, lift), REST_BACK_Z, land) + bounce
        loc = Vector((PHONE_XY[0], PHONE_XY[1], z))
        rot = Euler((math.radians(6)*lift*(1 - land), math.pi*(1 - flip), 0))
        p.location = loc; p.rotation_euler = rot
        # case: pulls straight off the back, then swings away and lies down behind-left
        off = lib.ease(t, 8.05, 8.65); away = lib.ease(t, 8.6, 9.45)
        if t > 8.05: rot_c = Euler((rot.x if t < 8.6 else math.radians(6)*(1 - away), math.pi, math.radians(24)*away))
        else: rot_c = rot
        M = rot_c.to_matrix()
        a = loc + M @ Vector((0, 0, 0.62*off))
        rest = Vector((-2.1, 2.3, REST_UP_Z))
        if t > 8.6: a = Vector((PHONE_XY[0], PHONE_XY[1], 1.55)) + M @ Vector((0, 0, 0.62))
        q = a.lerp(rest, away); q.z += 0.25*math.sin(math.pi*away)
        case.location = q
        case.rotation_euler = rot_c
        # arrow during the roll
        k = lib.ease(t, 9.1, 9.6)
        at.data.bevel_factor_end = k
        lib.visible(aroot, 9.1 < t < 10.7)
        head.hide_render = head.hide_viewport = not (9.55 < t < 10.7)
        # ring on the main camera lens: "camera facing up"
        lpos = loc + Vector((props.LENS_XY[0], props.LENS_XY[1], props.LENS_TOP + 0.03))
        for o, a0 in ((lr, 11.05), (lr2, 11.35)):
            s = 1.7 - 0.7*lib.ease_back(t, a0, a0 + 0.4)
            if o is lr2:
                u = lib.clamp((t - a0)/0.6); s = 1.0 + 0.7*u; o.data.bevel_depth = 0.012*(1 - u) + 0.0005
            o.location = lpos; o.scale = (s,)*3
            lib.visible(o, t > a0 and not (o is lr2 and t > a0 + 0.6))
        # camera
        k = lib.ease(t, 7.0, 9.0); c = lib.ease(t, 10.5, 11.7)
        target = Vector((-0.6, 0.1, 0.6)).lerp(Vector((-0.65, 0.3, 1.1)), k)
        target = target.lerp(Vector((-0.8, 0.55, 0.3)), c)
        width = lib.lerp(lib.lerp(3.4, 4.5, k), 2.75, c)
        el = lib.lerp(lib.lerp(36, 27, k), 40, c)
        cam_at(cam, aim, target, width, el, lib.lerp(-12, 8, lib.ease(t, 7.0, 12.0)), t)
    return update
