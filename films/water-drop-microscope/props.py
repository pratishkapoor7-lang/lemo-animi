"""Shared props for the water-drop microscope film. Use these so shots match. 1 unit = about 10 cm
(phone is enlarged for readability)."""
import bpy, bmesh, math, os
from mathutils import Vector
import lib

PW, PH, PT = 1.7, 3.4, 0.18          # phone lies flat: width X, length Y, thickness Z
LENS_XY = (-0.45, 1.15)              # main camera lens centre (local, on the back)
LENS_R = 0.2
LENS_TOP = PT/2 + 0.085              # z of the lens glass when the back faces up

def _rounded(name, w, h, t, r, mat, loc=(0, 0, 0), parent=None, seg=12):
    """Rounded-corner slab (corner radius r) in XY, thickness t."""
    pts = []
    for cx, cy, a0 in ((w/2-r, h/2-r, 0), (-w/2+r, h/2-r, 90), (-w/2+r, -h/2+r, 180), (w/2-r, -h/2+r, 270)):
        pts += [(cx + r*math.cos(math.radians(a0 + 90*i/seg)), cy + r*math.sin(math.radians(a0 + 90*i/seg))) for i in range(seg+1)]
    n = len(pts)
    v = [(x, y, -t/2) for x, y in pts] + [(x, y, t/2) for x, y in pts]
    f = [tuple(range(n))[::-1], tuple(range(n, 2*n))] + [(i, (i+1) % n, (i+1) % n + n, i+n) for i in range(n)]
    o = lib.mesh_obj(name, v, f, mat, False, parent); o.location = loc
    md = o.modifiers.new('bev', 'BEVEL'); md.width = min(0.03, t*0.3); md.segments = 3; md.limit_method = 'ANGLE'
    return o

def phone(parent=None, screen_image=None, glow=1.5):
    """Phone, origin at its centre, BACK (cameras) faces +Z, screen faces -Z. Rotate about Y by pi to flip it.
    Returns dict root, lens (glass dome obj), screen_mat."""
    root = lib.empty('phone', parent=parent)
    frame = lib.mat('pframe', (0.35, 0.37, 0.4), 0.25, 1.0)
    back = lib.mat('pback', (0.02, 0.07, 0.09), 0.3, 0.3, coat=0.6)
    _rounded('pbody', PW, PH, PT, 0.22, frame, parent=root)
    _rounded('pbackglass', PW-0.07, PH-0.07, 0.01, 0.19, back, (0, 0, PT/2+0.003), root)
    _rounded('bump', 0.75, 1.0, 0.06, 0.18, back, (LENS_XY[0], LENS_XY[1]-0.22, PT/2+0.032), root)
    ring = lib.mat('pring', (0.55, 0.57, 0.6), 0.18, 1.0); glass = lib.mat('plens', (0.004, 0.006, 0.012), 0.02, coat=1.0)
    lens = None
    for i, (dy, r) in enumerate(((0.0, LENS_R), (-0.46, 0.16))):
        x, y = LENS_XY[0], LENS_XY[1] + dy; z = PT/2 + 0.058
        lib.lathe('lring', [(r+0.045, 0), (r+0.04, 0.035), (r, 0.035), (r, 0.015)], ring, 48, (x, y, z), root)
        g = lib.lathe('lglass', [(r, 0.018), (r*0.7, 0.026), (0.001, 0.03)], glass, 48, (x, y, z), root)
        lib.lathe('iris', [(r*0.42, 0.031), (r*0.3, 0.032)], lib.mat('iris', (0.04, 0.05, 0.14), 0.1, 0.8), 48, (x, y, z), root)
        if i == 0: lens = g
    lib.lathe('flash', [(0.07, 0), (0.001, 0.012)], lib.mat('flash', (0.85, 0.75, 0.45), 0.3), 32, (LENS_XY[0]+0.2, LENS_XY[1]-0.69, PT/2+0.064), root)
    sm = lib.image_mat('scr', screen_image, emit=glow, rough=0.1) if screen_image else lib.mat('scroff', (0.004, 0.005, 0.008), 0.08, coat=1.0)
    w, h = PW-0.14, PH-0.16; z = -PT/2 - 0.004
    scr = lib.mesh_obj('screen', [(w/2, -h/2, z), (-w/2, -h/2, z), (-w/2, h/2, z), (w/2, h/2, z)], [(0, 1, 2, 3)], sm, False, root)
    uv = scr.data.uv_layers.new()
    for li, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]): uv.data[li].uv = c
    return dict(root=root, lens=lens, screen=scr, screen_mat=sm)

def drop(r=0.15, h=0.09, parent=None, name='drop'):
    """Water dome with its flat base at z=0, bulging to +Z. Animate with scale; flip with rotation or scale.z=-1."""
    prof = [(r*math.cos(a), h*math.sin(a)) for a in [math.pi/2*i/16 for i in range(16)]] + [(0.001, h)]
    m = lib.mat(name+'w', (0.9, 0.97, 1.0), 0.0, transmission=1.0, ior=1.33)
    return lib.lathe(name, prof, m, 64, parent=parent, cap=False)

def glass_of_water(parent=None):
    """Tumbler ~1.9 tall with water, standing at origin."""
    root = lib.empty('glassroot', parent=parent)
    lib.lathe('tumbler', [(0.001, 0.03), (0.6, 0.0), (0.64, 0.08), (0.78, 1.9), (0.74, 1.9), (0.6, 0.14), (0.001, 0.14)], lib.clear_plastic('tumblerm'), 72, parent=root)
    lib.lathe('gwater', [(0.001, 0.15), (0.59, 0.15), (0.69, 1.25), (0.001, 1.25)], lib.water('gw'), 72, parent=root)
    return root

def toothpick(parent=None):
    """Toothpick along +Z, tip at origin."""
    wood = lib.noisy('pickwood', (0.55, 0.36, 0.16), (0.7, 0.5, 0.26), scale=(8, 8, 1), noise=3, rough=0.6)
    return lib.lathe('pick', [(0.001, 0), (0.035, 0.3), (0.045, 1.5), (0.035, 2.1), (0.001, 2.25)], wood, 20, parent=parent)

def coin(parent=None, r=0.7):
    """Plain brass coin lying flat, top at z=0.12. Original design (a star), no real currency."""
    root = lib.empty('coin', parent=parent)
    brass = lib.mat('coinm', (0.78, 0.53, 0.2), 0.3, 1.0)
    lib.lathe('cbody', [(0.001, 0), (r, 0), (r, 0.12), (r*0.9, 0.12), (r*0.87, 0.09), (0.001, 0.09)], brass, 96, parent=root)
    pts = [((r*0.55 if i % 2 == 0 else r*0.23)*math.cos(math.pi/2 + i*math.pi/5), (r*0.55 if i % 2 == 0 else r*0.23)*math.sin(math.pi/2 + i*math.pi/5), 0.1) for i in range(10)]
    lib.tube('star', pts, 0.025, brass, parent=root, cyclic=True)
    for i in range(24):
        a = i*math.tau/24; lib.lathe('dot', [(0.022, 0), (0.001, 0.015)], brass, 12, (r*0.75*math.cos(a), r*0.75*math.sin(a), 0.09), root)
    return root

def leaf(parent=None, length=2.6, seed=3):
    """Green leaf lying flat along Y with raised veins, stem at -Y."""
    import random
    root = lib.empty('leafroot', parent=parent); r = random.Random(seed)
    green = lib.noisy('leafm', (0.03, 0.16, 0.025), (0.09, 0.3, 0.04), noise=5, rough=0.5, bump=0.3)
    vein = lib.mat('veinm', (0.3, 0.45, 0.09), 0.5)
    n = 40; half = lambda u: 0.42*length*math.sin(math.pi*min(u, 0.999)**0.8)**0.9 + 0.001
    v = []
    for i in range(n+1):
        u = i/n; y = (u-0.5)*length; w = half(u)
        v += [(-w, y, 0.05 + 0.08*(w/length)*2), (0, y, 0.03), (w, y, 0.05 + 0.08*(w/length)*2)]
    f = [q for i in range(n) for q in ((3*i, 3*i+1, 3*i+4, 3*i+3), (3*i+1, 3*i+2, 3*i+5, 3*i+4))]
    lib.mesh_obj('blade', v, f, green, True, root)
    lib.tube('midrib', [(0, -length*0.66, 0.04), (0, length*0.45, 0.045)], 0.025, vein, parent=root)
    for k in range(1, 8):
        u = k/9
        for s in (-1, 1):
            u2 = min(u+0.16, 0.95)
            lib.tube('v', [(0, (u-0.5)*length, 0.045), (s*half(u2)*0.5, ((u+u2)/2-0.52)*length, 0.075), (s*half(u2)*0.85, (u2-0.5)*length, 0.1)], 0.01, vein, parent=root)
    return root
