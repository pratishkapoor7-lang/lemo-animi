"""Hero props. Every shot that shows the lens, bottle, box or phone MUST use these so they match across cuts."""
import bpy, bmesh, math, os
from mathutils import Vector
import lib

LENS_R, LENS_H = 0.9, 0.26          # disc radius, bulge of each cap

def _cap_z(rho): return LENS_H * (1 - (rho / LENS_R) ** 2)

def lens_cap(name, sign, mat=None, parent=None, rings=16, seg=72):
    """One cut-out dome. Disc lies in XZ, bulges toward sign*Y (sign=-1 faces the camera). Origin = disc centre."""
    mat = mat or lib.clear_plastic(name + 'm', reflect=1.0)
    v = [(0, sign * LENS_H, 0)]; f = []
    for i in range(1, rings + 1):
        rho = LENS_R * i / rings
        v += [(rho * math.cos(2*math.pi*k/seg), sign * _cap_z(rho), rho * math.sin(2*math.pi*k/seg)) for k in range(seg)]
    for k in range(seg): f.append((0, 1 + (k+1) % seg, 1 + k))
    for i in range(rings - 1):
        a, b = 1 + i*seg, 1 + (i+1)*seg
        for k in range(seg): f.append((a+k, a+(k+1) % seg, b+(k+1) % seg, b+k))
    o = lib.mesh_obj(name, v, f, mat, True, parent)
    edge = [(LENS_R*math.cos(2*math.pi*k/seg), 0, LENS_R*math.sin(2*math.pi*k/seg)) for k in range(seg)]
    lib.tube(name + 'edge', edge, 0.012, lib.mat(name+'edgem', (0.75, 0.88, 1.0), 0.15), parent=o, cyclic=True)
    return o

GAP = 0.09   # half-angle (rad) of the filling gap at the top

def glue_ring(parent=None, gap=True, radius=0.075):
    """White glue bead round the rim, starting just right of the top and going clockwise (seen from camera).
    Animate o.data.bevel_factor_end 0..1. gap=False gives the closed ring."""
    g = GAP if gap else 0.0
    a0, a1 = math.pi/2 - g, math.pi/2 - 2*math.pi + g
    pts = [(LENS_R*math.cos(a0 + (a1-a0)*i/160), 0, LENS_R*math.sin(a0 + (a1-a0)*i/160)) for i in range(161)]
    return lib.tube('glue', pts, radius, lib.mat('gluem', (0.85, 0.82, 0.74), 0.25, coat=0.5), parent=parent)

def water_volume(parent=None):
    """Water between the caps. Returns (obj, set_level(k)) with k 0..1; hidden at k=0."""
    rings, seg = 16, 72; base = []; f = []; R = LENS_R * 0.975
    for sign in (-1, 1):
        off = len(base); base.append((0, sign*LENS_H*0.93, 0))
        for i in range(1, rings+1):
            rho = R*i/rings
            base += [(rho*math.cos(2*math.pi*k/seg), sign*_cap_z(LENS_R*i/rings)*0.93 + sign*0.004, rho*math.sin(2*math.pi*k/seg)) for k in range(seg)]
        for k in range(seg):
            t = (off, off+1+(k+1) % seg, off+1+k); f.append(t if sign < 0 else t[::-1])
        for i in range(rings-1):
            a, b = off+1+i*seg, off+1+(i+1)*seg
            for k in range(seg):
                q = (a+k, a+(k+1) % seg, b+(k+1) % seg, b+k); f.append(q if sign < 0 else q[::-1])
    n = 1 + rings*seg; a, b = 1+(rings-1)*seg, n+1+(rings-1)*seg
    for k in range(seg): f.append((a+k, a+(k+1) % seg, b+(k+1) % seg, b+k))
    o = lib.mesh_obj('water', base, f, lib.water(), True, parent)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); o.data.update()
    def set_level(k):
        o.hide_render = o.hide_viewport = k <= 0.001
        top = -R + 2*R*min(k, 1.0)
        for v, p in zip(o.data.vertices, base): v.co = (p[0], p[1], min(p[2], top))
        o.data.update()
    set_level(1.0)
    return o, set_level

def lens(name='lens', filled=True, parent=None):
    """Finished lens (two caps, closed glue ring, water). Returns root empty; axis = Y."""
    root = lib.empty(name, parent=parent)
    lens_cap(name+'f', -1, parent=root); lens_cap(name+'b', 1, parent=root); glue_ring(root, gap=False)
    if filled: water_volume(root)
    return root

BOTTLE_PROFILE = [(0.001, 0.05), (1.05, 0.0), (1.18, 0.14), (1.18, 0.55), (1.13, 0.65), (1.18, 0.75), (1.13, 0.85), (1.18, 0.95),
                  (1.18, 2.7), (1.14, 3.1), (1.0, 3.5), (0.72, 3.88), (0.45, 4.12), (0.36, 4.26), (0.36, 4.62), (0.42, 4.65), (0.36, 4.7)]
CIRCLE_CENTRES = [(-0.42, 2.45), (0.46, 1.55)]   # (x, z) of the two cut circles on the front face
CIRCLE_R = 0.52

def bottle_front(x, z):
    """Point on the bottle's camera-facing surface, slightly proud of it (for marker lines / cut lines)."""
    r = 1.18
    for (r0, z0), (r1, z1) in zip(BOTTLE_PROFILE, BOTTLE_PROFILE[1:]):
        if z0 <= z <= z1 and z1 > z0: r = r0 + (r1-r0)*(z-z0)/(z1-z0)
    return (x, -math.sqrt(max(r*r - x*x, 0.02)) - 0.02, z)

def circle_points(i, n=90):
    cx, cz = CIRCLE_CENTRES[i]
    return [bottle_front(cx + CIRCLE_R*math.cos(math.pi/2 - 2*math.pi*k/n), cz + CIRCLE_R*math.sin(math.pi/2 - 2*math.pi*k/n)) for k in range(n+1)]

def bottle(parent=None, cap=True):
    """Clear water bottle standing at origin, height ~4.9."""
    root = lib.empty('bottle', parent=parent)
    lib.lathe('pet', BOTTLE_PROFILE, lib.clear_plastic('petm'), 96, parent=root)
    if cap:
        blue = lib.mat('capm', lib.PALETTE['blue'], 0.35)
        lib.lathe('cap', [(0.45, 4.6), (0.47, 4.63), (0.47, 5.0), (0.43, 5.04), (0.001, 5.04)], blue, 64, parent=root)
        for i in range(36):
            a = i*math.tau/36
            lib.box('rib', (0.03, 0.03, 0.34), (0.47*math.cos(a), 0.47*math.sin(a), 4.81), blue, 0, root, (0, 0, a))
    return root

# ---------- cardboard box ----------
BOX_W, BOX_L, BOX_H, BOX_T = 2.8, 5.0, 2.1, 0.08
HOLE_R, HOLE_Z = 0.8, 1.05          # hole in the front (-Y) end, centre height

def _panel_with_hole(name, w, h, t, r, hz, mat, parent):
    """Upright XZ panel (bottom at z=0) with a round hole centred at height hz."""
    seg = 96; v = []; f = []
    def edge(a):
        c, s = math.cos(a), math.sin(a); ks = []
        if c > 1e-6: ks.append((w/2)/c)
        if c < -1e-6: ks.append((-w/2)/c)
        if s > 1e-6: ks.append((h-hz)/s)
        if s < -1e-6: ks.append((-hz)/s)
        k = min(ks); return (k*c, hz + k*s)
    for y in (-t/2, t/2):
        for i in range(seg):
            a = math.tau*i/seg; v.append((r*math.cos(a), y, hz + r*math.sin(a)))
        for i in range(seg):
            x, z = edge(math.tau*i/seg); v.append((x, y, z))
    for i in range(seg):
        j = (i+1) % seg
        for off, flip in ((0, False), (2*seg, True)):
            q = (off+i, off+seg+i, off+seg+j, off+j); f.append(q[::-1] if flip else q)
        f.append((i, j, 2*seg+j, 2*seg+i)); f.append((seg+i, 3*seg+i, 3*seg+j, seg+j))
    return lib.mesh_obj(name, v, f, mat, False, parent)

def brand_badge(loc, rot, width, parent):
    """Amber rounded plate with the channel name in heavy dark type; faces local +Z."""
    w, h, r = width, width * 0.27, width * 0.06
    pts = []
    for cx, cy, a0 in ((w/2 - r, h/2 - r, 0), (-w/2 + r, h/2 - r, 90), (-w/2 + r, -h/2 + r, 180), (w/2 - r, -h/2 + r, 270)):
        pts += [(cx + r * math.cos(math.radians(a0 + k)), cy + r * math.sin(math.radians(a0 + k)), 0) for k in range(0, 91, 15)]
    amber = lib.mat('brand_amber', (1.0, 0.45, 0.03), 0.45); ink = lib.mat('brand_ink', (0.008, 0.006, 0.004), 0.6)
    bsdf = amber.node_tree.nodes['Principled BSDF']          # a faint glow keeps it readable in the dark shots
    bsdf.inputs['Emission Color'].default_value = (1.0, 0.45, 0.03, 1); bsdf.inputs['Emission Strength'].default_value = 0.06
    plate = lib.mesh_obj('brandplate', pts, [tuple(range(len(pts)))], amber, False, parent)
    plate.location = loc; plate.rotation_euler = rot
    t = lib.text('TezFilmz', w * 0.2, (0, 0, 0.004), ink, (0, 0, 0), plate)
    path = '/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf'
    if os.path.exists(path): t.data.font = bpy.data.fonts.load(path, check_existing=True)
    return plate

def cardboard_box(hole=True, lid_open=1.0, parent=None):
    """Box centred on the origin, floor at z=0, long axis Y, lens end at -Y.
    Returns dict: root, walls {'front','back','left','right','floor'}, liners (black paint, same keys),
    flaps (hinge empties) + set_lid(k) (0 closed, 1 open), disc (cut-out plug, hide once cut), label."""
    root = lib.empty('boxroot', parent=parent)
    card = lib.cardboard(); inner = lib.cardboard('cardin', 0.85)
    black = lib.mat('blackpaint', (0.004, 0.004, 0.005), 0.75)
    W, L, H, T = BOX_W, BOX_L, BOX_H, BOX_T
    walls = {}
    walls['floor'] = lib.box('floor', (W - 0.012, L - 0.012, T), (0, 0, T/2), card, 0.01, root)
    for k, x in (('left', -W/2 + T/2), ('right', W/2 - T/2)):
        walls[k] = lib.box(k, (T, L, H), (x, 0, H/2), card, 0.012, root)
    walls['back'] = lib.box('back', (W - 2*T, T, H), (0, L/2 - T/2, H/2), card, 0.012, root)
    if hole:
        walls['front'] = _panel_with_hole('front', W - 2*T, H, T, HOLE_R, HOLE_Z, card, root)
    else:
        walls['front'] = lib.box('front', (W - 2*T, T, H), (0, 0, H/2), card, 0.012, root)
    walls['front'].location.y = -L/2 + T/2
    disc = lib.lathe('plug', [(0.001, -T/2), (HOLE_R*0.985, -T/2), (HOLE_R*0.985, T/2), (0.001, T/2)], card, 72, (0, -L/2 + T/2, HOLE_Z), root)
    disc.rotation_euler = (math.pi/2, 0, 0); disc.hide_render = disc.hide_viewport = True
    liners = {}
    liners['floor'] = lib.box('l_floor', (W-2*T-0.02, L-2*T-0.02, 0.012), (0, 0, T+0.008), black, 0, root)
    liners['left'] = lib.box('l_left', (0.012, L-2*T-0.02, H-T-0.04), (-W/2+T+0.008, 0, H/2), black, 0, root)
    liners['right'] = lib.box('l_right', (0.012, L-2*T-0.02, H-T-0.04), (W/2-T-0.008, 0, H/2), black, 0, root)
    liners['back'] = lib.box('l_back', (W-2*T-0.02, 0.012, H-T-0.04), (0, L/2-T-0.008, H/2), black, 0, root)
    fr = _panel_with_hole('l_front', W-2*T-0.02, H-0.04, 0.012, HOLE_R+0.01, HOLE_Z, black, root) if hole else \
         lib.box('l_front', (W-2*T-0.02, 0.012, H-T-0.04), (0, 0, H/2), black, 0, root)
    fr.location.y = -L/2 + T + 0.008; liners['front'] = fr
    flaps = {}
    for k, x, d in (('left', -W/2, 1), ('right', W/2, -1)):
        h = lib.empty('hinge'+k, (x, 0, H + 0.02), root)
        lib.box('flap'+k, (W/2 - 0.01, L, T*0.8), (d*(W/4 - 0.005), 0, 0), card, 0.01, h)
        flaps[k] = h
    def set_lid(k):
        flaps['left'].rotation_euler.y = -math.radians(205)*k
        flaps['right'].rotation_euler.y = math.radians(205)*k
    set_lid(lid_open)
    ink = lib.mat('ink2', (0.02, 0.012, 0.006), 0.8)
    # TezFilmz brand badges: both sides and the closed end (the lens ring fills the front)
    q = math.pi/2
    label = brand_badge((W/2 + 0.004, 0.0, 1.05), (q, 0, q), 2.5, root)
    brand_badge((-W/2 - 0.004, 0.0, 1.05), (q, 0, -q), 2.5, root)
    brand_badge((0, L/2 + 0.004, 1.05), (q, 0, math.pi), 2.3, root)
    return dict(root=root, walls=walls, liners=liners, flaps=flaps, set_lid=set_lid, disc=disc, label=label)

# ---------- phone ----------
PH_W, PH_H, PH_T = 2.3, 1.15, 0.13     # landscape

def phone(screen_image=None, glow=1.6, parent=None):
    """Landscape phone, screen facing -Y, origin at centre. Returns dict root, screen, screen_mat.
    Default picture is tex/photo_flip.png (upside down, as it sits in the box)."""
    root = lib.empty('phone', parent=parent)
    body = lib.mat('phonebody', (0.012, 0.013, 0.018), 0.22, 0.6, coat=0.4)
    b = lib.box('pbody', (PH_W, PH_T, PH_H), (0, 0, 0), body, 0.06, root)
    sm = lib.image_mat('scr', screen_image or os.path.join(lib.TEX, 'photo_flip.png'), emit=glow, rough=0.12)
    scr = lib.plane_uv('screen', PH_W - 0.14, PH_H - 0.12, sm, (0, -PH_T/2 - 0.004, 0), parent=root)
    return dict(root=root, body=b, screen=scr, screen_mat=sm)

def screen_strength(ph, k):
    lib.bsdf(ph['screen_mat']).inputs['Emission Strength'].default_value = k
