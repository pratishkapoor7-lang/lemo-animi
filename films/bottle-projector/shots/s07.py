"""s07 27.95-35.10: brightness slider to 100%, rotation lock, picture on, phone turned upside down and set
in the black box, then a cutaway: screen -> lens."""
import bpy, math, os
from mathutils import Vector, Matrix
from PIL import Image, ImageDraw, ImageFilter
import lib, props, s05, s06
from lib import ease, ease_back, lerp, clamp
from s05 import FRONT_Y, HZ, orbit, glow, set_glow

W, L, H, T = props.BOX_W, props.BOX_L, props.BOX_H, props.BOX_T
UW, UH = 1296, 618                                   # UI texture
SW, SH = props.PH_W - 0.14, props.PH_H - 0.12        # screen plane
TILES = (190, 495, 801, 1106); TY, TR = 200, 100     # rotation tile = TILES[2]
SX0, SX1, SY = 235, 1180, 445                        # brightness slider

def px(u, v, y=0.0):
    """UI pixel -> phone-local point."""
    return Vector(((u/UW - 0.5)*SW, y, (0.5 - v/UH)*SH))

def make_ui():
    """Quick-settings screens, icons only (no words). Drawn 2x and downsampled."""
    S = 2
    def draw(locked):
        im = Image.new('RGB', (UW*S, UH*S)); d = ImageDraw.Draw(im)
        for y in range(UH*S):
            k = y/(UH*S); d.line([(0, y), (UW*S, y)], fill=(int(16 + 14*k), int(20 + 12*k), int(44 + 22*k)))
        def s(*v): return [x*S for x in v]
        def rr(x0, y0, x1, y1, r, fill): d.rounded_rectangle(s(x0, y0, x1, y1), r*S, fill=fill)
        def circ(cx, cy, r, fill=None, outline=None, w=0): d.ellipse(s(cx-r, cy-r, cx+r, cy+r), fill=fill, outline=outline, width=w*S)
        def line(pts, fill, w):
            d.line([(x*S, y*S) for x, y in pts], fill=fill, width=w*S, joint='curve')
            for x, y in pts: circ(x, y, w/2, fill=fill)
        def arc(cx, cy, r, a0, a1, fill, w): d.arc(s(cx-r, cy-r, cx+r, cy+r), a0, a1, fill=fill, width=w*S)
        white = (235, 238, 245); ink = (30, 22, 12)
        # status bar
        for i in range(4): rr(60 + i*22, 62 - i*8, 74 + i*22, 72, 3, white)
        rr(1150, 42, 1230, 76, 9, white); rr(1232, 50, 1242, 68, 3, white)
        # tiles: wifi, bluetooth, rotation, torch
        fills = [(52, 100, 220), (58, 66, 96), (245, 160, 30) if locked else (58, 66, 96), (58, 66, 96)]
        for x, f in zip(TILES, fills): circ(x, TY, TR, fill=f)
        x = TILES[0]
        for r in (64, 42, 20): arc(x, TY+32, r, 225, 315, white, 13)
        circ(x, TY+32, 9, fill=white)
        x = TILES[1]
        line([(x-28, TY-28), (x+28, TY+28), (x, TY+54), (x, TY-54), (x+28, TY-28), (x-28, TY+28)], white, 10)
        x = TILES[2]; c = ink if locked else white
        for a0 in (20, 200):
            arc(x, TY, 72, a0, a0 + 130, c, 11)
            a = math.radians(a0 + 140); t = math.radians(a0 + 122)
            d.polygon([(S*(x + 72*math.cos(a)), S*(TY + 72*math.sin(a))), (S*(x + 92*math.cos(t)), S*(TY + 92*math.sin(t))),
                       (S*(x + 52*math.cos(t)), S*(TY + 52*math.sin(t)))], fill=c)
        if locked:
            arc(x, TY-12, 24, 180, 360, c, 12); line([(x-18, TY-12), (x-18, TY+6)], c, 12); line([(x+18, TY-12), (x+18, TY+6)], c, 12)
            rr(x-35, TY-2, x+35, TY+46, 9, c); circ(x, TY+20, 8, fill=fills[2])
        else:
            d.rounded_rectangle(s(x-22, TY-37, x+22, TY+37), 9*S, outline=c, width=9*S)
        x = TILES[3]
        d.polygon([(S*a, S*b) for a, b in ((x-30, TY-48), (x+30, TY-48), (x+18, TY-14), (x-18, TY-14))], fill=white)
        rr(x-18, TY-8, x+18, TY+52, 7, white)
        # slider track and suns
        rr(SX0-62, SY-62, SX1+62, SY+62, 62, (50, 58, 88))
        def sun(cx, cy, r, c):
            circ(cx, cy, r, fill=c)
            for i in range(8):
                a = i*math.tau/8
                line([(cx + 1.55*r*math.cos(a), cy + 1.55*r*math.sin(a)), (cx + 2.05*r*math.cos(a), cy + 2.05*r*math.sin(a))], c, max(int(r*0.34), 4))
        sun(93, SY, 24, white)
        return im.resize((UW, UH), Image.LANCZOS)
    paths = []
    for name, locked in (('p_ui_open', False), ('p_ui_locked', True)):
        p = os.path.join(lib.TEX, name + '.png'); tmp = p + f'.{os.getpid()}.png'
        draw(locked).save(tmp); os.replace(tmp, p); paths.append(p)
    return paths

def capsule(name, mat, parent, n=16):
    """Flat horizontal pill whose length can change every frame."""
    v = [(0, 0, 0)]*(2*n)
    o = lib.mesh_obj(name, v, [tuple(range(2*n))], mat, False, parent)
    def set_ends(x0, x1, z, r, y):
        pts = [(x1 + r*math.cos(-math.pi/2 + math.pi*i/(n-1)), y, z + r*math.sin(-math.pi/2 + math.pi*i/(n-1))) for i in range(n)]
        pts += [(x0 + r*math.cos(math.pi/2 + math.pi*i/(n-1)), y, z + r*math.sin(math.pi/2 + math.pi*i/(n-1))) for i in range(n)]
        for vert, p in zip(o.data.vertices, pts): vert.co = p
        o.data.update()
    return o, set_ends

def ring(name, mat, radius, parent=None):
    return lib.tube(name, [(math.cos(math.tau*i/72), 0, math.sin(math.tau*i/72)) for i in range(72)], radius, mat, parent, cyclic=True)

def padlock():
    root = lib.empty('padlock')
    a = lib.PALETTE['accent']
    body = lib.mat('lockbody', a, 0.3, 0.4, emit=a, emit_strength=0.55, coat=0.4)
    steel = lib.mat('lockst', (0.8, 0.82, 0.86), 0.2, 1.0)
    dark = lib.mat('lockdk', (0.02, 0.012, 0.006), 0.6)
    lib.box('lb', (0.5, 0.18, 0.4), (0, 0, 0), body, 0.07, root)
    o = lib.lathe('kh', [(0.001, 0), (0.055, 0), (0.001, 0.012)], dark, 24, (0, -0.096, 0.03), root); o.rotation_euler = (math.pi/2, 0, 0)
    lib.box('kh2', (0.04, 0.012, 0.11), (0, -0.096, -0.045), dark, 0, root)
    sh = lib.empty('shackle', parent=root)
    pts = [(-0.15, 0, 0.1)] + [(-0.15*math.cos(math.pi*i/24), 0, 0.33 + 0.15*math.sin(math.pi*i/24)) for i in range(25)] + [(0.15, 0, 0.1)]
    lib.tube('sh', pts, 0.042, steel, sh)
    return root, sh

def build():
    lib.workshop(); s05.deep_bench(); lib.world(); lights = lib.studio_lights()
    cam, aim = lib.camera((0, -15, 6), (0, 0, 1), 70)
    bx = props.cardboard_box(hole=True, lid_open=1.0)
    root = bx['root']; lib.visible(bx['disc'], False); s05.fix_floor(bx)
    lens = props.lens(parent=root); lens.location = s06.SEAT

    ui_open, ui_locked = make_ui()
    ph = props.phone(); phr = ph['root']; lib.visible(ph['screen'], False)
    scr_y = -props.PH_T/2
    def screen(name, path, strength):
        m = lib.image_mat(name, path, emit=strength, rough=0.15)
        lib.bsdf(m).inputs['Specular IOR Level'].default_value = 0.15
        return lib.plane_uv(name, SW, SH, m, (0, scr_y - 0.004, 0), parent=phr), m
    s_open, m_open = screen('ui_open', ui_open, 1.0)
    s_lock, m_lock = screen('ui_lock', ui_locked, 1.0)
    s_photo, m_photo = screen('photo', os.path.join(lib.TEX, 'photo.png'), 1.4)

    fillm = lib.emission('fill', (1.0, 0.78, 0.4), 1.0)
    fill, set_fill = capsule('sfill', fillm, phr)
    knobm = lib.emission('knob', (1, 0.98, 0.93), 1.2)
    knob, set_knob = capsule('sknob', knobm, phr, 24)
    sun = lib.empty('sunicon', parent=phr); sunm = lib.emission('sunm', (1.0, 0.45, 0.04), 1.0)
    o = lib.lathe('sund', [(0.001, 0), (0.038, 0)], sunm, 32, parent=sun); o.rotation_euler = (math.pi/2, 0, 0)
    for i in range(8):
        a = i*math.tau/8
        lib.tube('sr', [(0.052*math.cos(a), 0, 0.052*math.sin(a)), (0.072*math.cos(a), 0, 0.072*math.sin(a))], 0.008, sunm, sun)
    halom = glow('halom', 2.0); halo = ring('halo', halom, 0.014, phr)
    tapm = glow('tapm', 2.5); tap = ring('tap', tapm, 0.05, phr)
    lock, shackle = padlock()

    # turning arrows
    am = glow('arrowm', 1.6); arcs = lib.empty('arcs'); heads = []; lines = []
    for a0, a1 in ((140, 45), (-40, -135)):
        pts = [(1.37*math.cos(math.radians(a0 + (a1-a0)*i/40)), 0, 1.37*math.sin(math.radians(a0 + (a1-a0)*i/40))) for i in range(41)]
        lines.append(lib.tube('arc', pts, 0.035, am, arcs))
        h = lib.mesh_obj('head', [(0.19, 0, 0), (-0.08, 0, 0.14), (-0.08, 0, -0.14)], [(0, 1, 2)], am, False, arcs)
        heads.append((h, a0, a1))

    # cutaway pieces, in box space
    om = glow('outm', 2.2)
    outline = lib.tube('outline', [(W/2, -L/2, 0.02), (W/2, -L/2, H), (W/2, L/2, H), (W/2, L/2, 0.02), (W/2, -L/2, 0.02)], 0.03, om, root)
    PY = 1.1                                           # phone's resting place inside the box
    PZ = T + 0.022 + props.PH_H/2
    lc = Vector((0, FRONT_Y - 0.09, HZ))
    rays = []
    for i, (x, z) in enumerate(((-0.85, 1.08), (0.85, 1.08), (-0.85, 0.28), (0.85, 0.28))):
        p = Vector((x, PY - props.PH_T/2 - 0.03, z))
        rays.append(lib.tube(f'ray{i}', [tuple(p), tuple(lc), tuple(p + (lc - p)*1.42)], 0.026, glow(f'raym{i}', 1.0), root))
    dots = [lib.lathe('dot', [(0.001, -0.06), (0.06, 0), (0.001, 0.06)], glow('dotm', 2.0), 16, tuple(r.data.splines[0].points[0].co[:3]), root) for r in rays]
    right_wall = [(bx['walls']['right'], H/2), (bx['liners']['right'], H/2)]

    HOVER = Vector((0, -3.3, 3.75)); ABOVE = Vector((0, PY, 3.55)); REST = Vector((0, PY, PZ))

    def update(t):
        # ---- box: turns for the cutaway ----
        turn = ease(t, 33.72, 34.18)
        rz = math.radians(-47)*turn
        root.rotation_euler = (0, 0, rz)
        bx['set_lid'](1.0)

        # ---- phone ----
        enter = ease(t, 27.95, 28.35)
        bob = 1 - ease(t, 32.5, 33.1)
        p = HOVER + Vector((1.1*(1 - enter), 0, 0.9*(1 - enter) + 0.035*math.sin(t*2.4)*bob))
        go = ease(t, 32.45, 33.1); down = ease(t, 33.05, 33.72)
        p = p.lerp(ABOVE, go) + Vector((0, 0, 0.5*math.sin(math.pi*go)))
        p = p.lerp(REST, down)
        flip = ease(t, 31.82, 32.55)
        yaw = (math.radians(-18)*(1 - enter) + math.radians(5)*math.sin(t*1.3)*(1 - ease(t, 31.6, 33.0)))*(1 - go)
        if turn > 0:
            p = Matrix.Rotation(rz, 3, 'Z') @ p; yaw = rz
        phr.location = p
        phr.rotation_euler = (0, math.pi*flip, yaw)

        # ---- screen ----
        v = ease(t, 28.45, 30.05)                      # brightness 0..1
        level = 0.16 + 0.84*v
        flash = math.sin(math.pi*clamp((t - 30.05)/0.3))
        ui_on = t < 31.7; locked = t >= 30.82
        lib.visible(s_open, ui_on and not locked); lib.visible(s_lock, ui_on and locked); lib.visible(s_photo, not ui_on)
        strength = 0.28 + 0.95*level + 0.2*flash
        for m in (m_open, m_lock): lib.bsdf(m).inputs['Emission Strength'].default_value = strength
        lib.bsdf(m_photo).inputs['Emission Strength'].default_value = 1.35 + 0.7*math.sin(math.pi*clamp((t - 31.7)/0.22))
        for o in (fill, knob, sun): lib.visible(o, ui_on)
        ku = lerp(SX0, SX1, level)
        a = px(SX0, SY, scr_y - 0.008); b = px(ku, SY, scr_y - 0.008)
        set_fill(a.x, b.x, a.z, 46/UW*SW, a.y)
        set_knob(b.x, b.x, b.z, 66/UW*SW, scr_y - 0.012)
        set_glow(fillm, 0.45 + 0.75*level); set_glow(knobm, 0.6 + 0.8*level)
        sun.location = px(ku, SY, scr_y - 0.016); sun.rotation_euler.y = v*2.4
        sun.scale = (0.9 + 0.2*level,)*3
        u = clamp((t - 30.05)/0.45)
        lib.visible(halo, 0 < u < 1)
        halo.location = px(ku, SY, scr_y - 0.02); halo.scale = (0.14 + 0.32*u,)*3
        set_glow(halom, 2.5*(1 - u))
        # finger tap on the rotation tile
        q = clamp((t - 30.62)/0.5)
        lib.visible(tap, 0 < q < 1)
        tap.location = px(TILES[2], TY, scr_y - 0.02)
        k = lerp(0.34, 0.11, ease(q, 0, 0.35)) if q < 0.35 else lerp(0.11, 0.34, ease(q, 0.35, 1))
        tap.scale = (k,)*3; set_glow(tapm, 2.5*(1 - ease(q, 0.6, 1)))
        # padlock springs out of the tile and snaps shut
        pop = ease_back(t, 30.84, 31.14) if t > 30.84 else 0.0
        gone = ease(t, 31.52, 31.76)
        lib.visible(lock, 30.84 < t < 31.75)
        tile = p + px(TILES[2], TY, -0.2)
        lock.location = tile.lerp(p + Vector((0.12, -0.35, 1.02)), pop)
        lock.scale = (max(pop*(1 - gone), 0.01),)*3
        lock.rotation_euler = (0, 0, math.radians(14)*math.sin((t - 31.1)*5))
        shackle.location.z = 0.16*(1 - ease(t, 31.12, 31.24))
        # turning arrows
        g = ease(t, 31.76, 32.15); gout = ease(t, 32.5, 32.75)
        lib.visible(arcs, 31.77 < t < 32.75)
        arcs.location = p + Vector((0, -0.25, 0))
        set_glow(am, 1.6*(1 - gout))
        for ln, (h, a0, a1) in zip(lines, heads):
            ln.data.bevel_factor_end = max(g, 0.001); ln.data.bevel_depth = 0.035*(1 - 0.9*gout)
            ang = math.radians(a0 + (a1 - a0)*g)
            h.location = (1.37*math.cos(ang), 0, 1.37*math.sin(ang)); h.rotation_euler = (0, math.pi/2 - ang, 0)
            h.scale = (1 - 0.999*gout,)*3

        # ---- camera ----
        tile_in = ease(t, 30.35, 30.8); back = ease(t, 31.45, 31.95); pull = ease(t, 32.35, 33.2); cut = ease(t, 33.75, 34.3)
        sway = math.sin(t*0.9)
        tg = HOVER + Vector((0, 0, -0.3))
        tg = tg.lerp(HOVER + Vector((0.18, 0, 0.22)), tile_in*(1 - back))
        d = lerp(lerp(10.7, 10.0, ease(t, 28.0, 30.3)), 9.4, tile_in); d = lerp(d, 12.0, back)
        az = 3.0*sway; el = 7.0
        tg = tg.lerp(Vector((0, -0.45, 1.5)), pull); d = lerp(d, 19.0, pull); az = lerp(az, 5, pull); el = lerp(el, 39, pull)
        tg = tg.lerp(Vector((-0.42, -0.45, 0.75)), cut); d = lerp(d, 25.5, cut) - 0.6*ease(t, 34.3, 35.1)
        az = lerp(az, 4 + 3*ease(t, 34.2, 35.1), cut); el = lerp(el, 33, cut)
        orbit(cam, aim, tg, az, el, d)

        # ---- cutaway: the near wall drops away, leaving its outline ----
        drop = ease(t, 34.02, 34.34)
        for o, zc in right_wall:
            o.scale.z = max(1 - drop, 0.002); o.location.z = zc*(1 - drop)
            lib.visible(o, drop < 0.995)
        bx['flaps']['right'].scale = (max(1 - drop, 0.002), 1, 1)
        lib.visible(bx['flaps']['right'], drop < 0.995)
        lib.visible(bx['label'], t < 34.0)
        o1 = ease(t, 33.92, 34.35)
        lib.visible(outline, t > 33.92); outline.data.bevel_factor_end = max(o1, 0.001)
        for i, (r, dot) in enumerate(zip(rays, dots)):
            k = ease(t, 34.24 + 0.05*i, 34.72 + 0.05*i)
            lib.visible(r, k > 0.001); r.data.bevel_factor_end = max(k, 0.001)
            lib.visible(dot, t > 34.22); dot.scale = (ease(t, 34.22, 34.34)*(1 + 0.12*math.sin(t*14 + i)) + 0.01,)*3
        dim = 1 - 0.25*cut
        for name, base in (('key', 550), ('fill', 140), ('rim', 420), ('bg', 180)):
            lights[name].data.energy = base*dim
    return update
