"""s06 (24-30) phone lowers to hover just above a coin; low view with amber gap marker; crane up; tap ring; viewfinder pulls into focus."""
import math, random
import bpy
from mathutils import Vector
import lib, props
from s01 import cam_at, lens_drop, ring, save_tex

COIN = Vector((-0.3, -0.9, 0))
COIN_TOP = 0.12
GAP = 0.24                                  # coin face -> lens glass
TILT = math.radians(14)                     # far end of the phone raised toward the viewer

def viewfinder_tex():
    """Camera app showing the coin hugely magnified; sharp and blurred versions, pre-turned 180 deg
    because the phone lies with its top toward the camera."""
    from PIL import Image, ImageDraw, ImageFilter
    W, H = 520, 1080; r = random.Random(4)
    im = Image.new('RGB', (W, H), (70, 40, 14)); d = ImageDraw.Draw(im)
    cx, cy, R = W/2, H*0.47, 390
    d.ellipse((cx-R, cy-R, cx+R, cy+R), fill=(196, 140, 52), outline=(255, 222, 130), width=18)
    d.ellipse((cx-R*0.86, cy-R*0.86, cx+R*0.86, cy+R*0.86), fill=(168, 112, 38), outline=(120, 76, 24), width=8)
    for _ in range(1500):                     # wear marks only the "microscope" shows
        a = r.uniform(0, math.tau); q = R*math.sqrt(r.random())
        x, y = cx + q*math.cos(a), cy + q*math.sin(a); b = r.uniform(-0.5, 0.5); L = r.uniform(4, 30)
        col = r.choice(((226, 176, 84), (126, 82, 28), (245, 206, 116), (146, 96, 32)))
        d.line((x, y, x + L*math.cos(b), y + L*math.sin(b)), fill=col, width=r.choice((1, 2, 2, 3)))
    star = [(cx + (240 if i % 2 == 0 else 100)*math.cos(-math.pi/2 + i*math.pi/5),
             cy + (240 if i % 2 == 0 else 100)*math.sin(-math.pi/2 + i*math.pi/5)) for i in range(10)]
    d.polygon([(x+12, y+14) for x, y in star], fill=(94, 58, 16))
    d.polygon(star, fill=(232, 180, 76), outline=(255, 232, 156))
    for i in range(10):
        d.line((cx, cy, *star[i]), fill=(255, 226, 140) if i % 2 == 0 else (150, 100, 34), width=7)
    for i in range(24):
        a = i*math.tau/24; x, y = cx + R*0.73*math.cos(a), cy + R*0.73*math.sin(a)
        d.ellipse((x-17, y-14, x+21, y+24), fill=(100, 62, 18)); d.ellipse((x-19, y-19, x+19, y+19), fill=(248, 206, 112))
        d.ellipse((x-9, y-11, x+3, y+1), fill=(255, 246, 196))
    blur = im.filter(ImageFilter.GaussianBlur(20))
    out = []
    for name, src in (('p_vf_sharp.png', im), ('p_vf_blur.png', blur)):
        s = src.copy(); g = ImageDraw.Draw(s)
        g.rectangle((0, 0, W, 90), fill=(8, 8, 10)); g.rectangle((0, H-190, W, H), fill=(8, 8, 10))
        g.ellipse((W/2-60, H-155, W/2+60, H-35), outline=(255, 255, 255), width=9)
        g.ellipse((W/2-44, H-139, W/2+44, H-51), fill=(255, 255, 255))
        out.append(save_tex(name, s.rotate(180)))
    return out

def build():
    lib.workshop(); lib.world(); lib.studio_lights()
    cam, aim = lib.camera((0, -12, 4), (0, 0, 0.5), 70, 0.4)
    coin = props.coin(); coin.location = COIN
    sharp, blur = viewfinder_tex()
    rig = lib.empty('rig')
    ph = props.phone(parent=rig, screen_image=blur, glow=1.0)
    root = ph['root']
    nt = ph['screen_mat'].node_tree
    a_tx = next(n for n in nt.nodes if n.type == 'TEX_IMAGE')
    b_tx = nt.nodes.new('ShaderNodeTexImage'); b_tx.image = bpy.data.images.load(sharp); b_tx.extension = 'CLIP'
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    nt.links.new(a_tx.outputs['Color'], mx.inputs[6]); nt.links.new(b_tx.outputs['Color'], mx.inputs[7])
    nt.links.new(mx.outputs[2], lib.bsdf(ph['screen_mat']).inputs['Emission Color'])
    # flip to screen-up with the camera end at the front; lens glass sits at the rig origin
    root.rotation_euler = (0, math.pi, math.pi)
    root.location = (-props.LENS_XY[0], props.LENS_XY[1], props.LENS_TOP)
    lens_drop(root, glint_y=1)
    acc = lib.emission('accm', lib.PALETTE['accent'], 2.6)
    taps, mats = [], []
    for i in range(2):
        m = lib.emission(f'tap{i}', lib.PALETTE['accent'], 3.0); mats.append(m)
        o = ring('tap', 0.26, 0.018, m, parent=root); o.location = (0, 0.3, -props.PT/2 - 0.016); taps.append(o)
    dot = lib.lathe('tapdot', [(0.08, 0), (0.001, 0.004)], lib.emission('tapd', (1.0, 0.8, 0.45), 2.0), 32, parent=root)
    dot.location = (0, 0.3, -props.PT/2 - 0.012); dot.rotation_euler = (math.pi, 0, 0)
    # gap marker: a dimension line beside the phone, over the coin's edge
    mk = lib.empty('marker', (COIN.x - 0.6, COIN.y - 0.08, COIN_TOP))
    bar = lib.tube('mbar', [(0, 0, 0), (0, 0, GAP)], 0.014, acc, parent=mk)
    lo = lib.tube('mlo', [(-0.11, 0, 0), (0.11, 0, 0)], 0.014, acc, parent=mk)
    hi = lib.tube('mhi', [(-0.11, 0, 0), (0.11, 0, 0)], 0.014, acc, parent=mk)
    hi.location.z = GAP
    lead = lib.tube('mlead', [(0.11, 0, GAP), (0.3, 0.0, GAP)], 0.006, acc, parent=mk)
    lib.area((COIN.x - 1.4, COIN.y - 0.8, 0.9), 14, 0.5, (1.0, 0.9, 0.7), target=COIN)

    def update(t):
        come = lib.ease(t, 24.0, 25.2)
        hover = 0.008*math.sin((t - 25.2)*2.6)*lib.ease(t, 25.2, 25.6)
        rig.location = (COIN.x, COIN.y, COIN_TOP + GAP + 0.85*(1 - come) + hover)
        rig.rotation_euler = (TILT + math.radians(8)*(1 - come), math.radians(-6)*(1 - come), 0)
        # marker draws once the phone has settled
        k = lib.ease(t, 25.25, 25.75)
        bar.data.bevel_factor_end = k
        s = lib.ease_back(t, 25.55, 25.95)
        lo.scale = (max(lib.ease(t, 25.2, 25.45), 0.001), 1, 1); hi.scale = (max(s, 0.001), 1, 1)
        lib.visible(mk, t > 25.2)
        hi.hide_render = hi.hide_viewport = lead.hide_render = lead.hide_viewport = t <= 25.55
        # tap: dot presses, two rings spread and fade
        for i, o in enumerate(taps):
            a = 26.75 + 0.22*i
            u = lib.clamp((t - a)/0.75)
            o.scale = (0.3 + 1.5*u,)*3
            lib.bsdf(mats[i]).inputs['Emission Strength'].default_value = 3.0*(1 - 0.7*u)
            o.data.bevel_depth = 0.022*(1 - u) + 0.003
            lib.visible(o, a < t < a + 0.75)
        ds = math.sin(math.pi*lib.clamp((t - 26.65)/0.4))
        dot.scale = (max(ds, 0.001),)*3; lib.visible(dot, 26.65 < t < 27.05)
        # autofocus: hunts, then locks sharp
        f = lib.ease(t, 27.1, 27.85)
        hunt = 0.3*math.sin(math.pi*lib.clamp((t - 27.85)/0.45))
        mx.inputs[0].default_value = lib.clamp(f - hunt)
        # camera: low side view of the gap and hanging drop, then crane up to the screen for the tap
        a = lib.ease(t, 24.0, 25.3); b = lib.ease(t, 25.95, 26.8); c = lib.ease(t, 27.2, 30.0)
        target = Vector((0.0, -0.2, 0.85)).lerp(Vector((-0.2, -0.65, 0.45)), a).lerp(Vector((0.03, -0.3, 0.55)), b)
        width = lib.lerp(lib.lerp(3.8, 2.45, a), 2.9, b) - 0.25*c
        el = lib.lerp(lib.lerp(10, 4.5, a), 31, b)
        az = lib.lerp(lib.lerp(-48, -56, a), -20, b) + 6*c
        cam_at(cam, aim, target, width, el, az, t, drift=0.6)
        cam.data.dof.aperture_fstop = 0.55
    return update
