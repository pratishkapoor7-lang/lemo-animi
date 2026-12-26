"""s06 22.70-27.95: glue ring round the hole, lens seats on it; box opens and a brush paints the inside black;
then stray amber rays bounce off the walls and are swallowed by the paint."""
import bpy, math
from mathutils import Vector
import lib, props, s05
from lib import ease, ease_back, lerp, clamp
from s05 import FRONT_Y, HZ, orbit, glow, set_glow, point

W, L, H, T = props.BOX_W, props.BOX_L, props.BOX_H, props.BOX_T
SEAT = Vector((0, FRONT_Y - 0.085, HZ))          # lens centre when seated

def glue_bottle():
    root = lib.empty('gluebottle')
    white = lib.mat('gbody', (0.82, 0.8, 0.74), 0.35, coat=0.3)
    orange = lib.mat('gtip', lib.PALETTE['orange'], 0.35)
    blue = lib.mat('gband', lib.PALETTE['blue'], 0.4)
    lib.lathe('gnozzle', [(0.001, 0), (0.035, 0.0), (0.075, 0.34), (0.15, 0.4), (0.15, 0.52), (0.001, 0.52)], orange, 32, parent=root)
    lib.lathe('gbottle', [(0.001, 0.5), (0.16, 0.52), (0.32, 0.72), (0.34, 0.85), (0.34, 1.75), (0.28, 1.88), (0.001, 1.9)], white, 48, parent=root)
    lib.lathe('glabel', [(0.346, 1.0), (0.346, 1.55)], blue, 48, parent=root)
    return root

def brush():
    """Bristle tip at the origin, handle up +Z, wide along X."""
    root = lib.empty('brush')
    bristle = lib.mat('bristle', (0.03, 0.02, 0.015), 0.4)
    paint = lib.mat('wetpaint', (0.003, 0.003, 0.004), 0.12, coat=0.8)
    steel = lib.mat('ferrule', (0.7, 0.72, 0.75), 0.25, 1.0)
    wood = lib.mat('bwood', (0.75, 0.3, 0.04), 0.3, coat=0.5)
    for i in range(13):
        x = -0.3 + i*0.05
        lib.box('bri', (0.047, 0.13, 0.34), (x, 0, 0.27 + 0.015*math.sin(i*2.3)), bristle, 0.012, root)
        lib.box('tipp', (0.052, 0.135, 0.13), (x, 0, 0.075 + 0.02*math.sin(i*1.7)), paint, 0.025, root)
    lib.box('fer', (0.7, 0.18, 0.28), (0, 0, 0.58), steel, 0.03, root)
    lib.box('neck', (0.32, 0.13, 0.2), (0, 0, 0.8), wood, 0.04, root)
    lib.tube('bh', [(0, 0, 0.85), (0, 0, 2.0)], 0.085, wood, root)
    return root

def reveal(o, axis, size, centre, k, from_hi):
    """Grow a liner slab out of one of its edges."""
    lib.visible(o, k > 0.002)
    k = max(k, 0.002)
    loc = Vector(centre); s = Vector((1, 1, 1)); s[axis] = k
    loc[axis] = centre[axis] + (1 if from_hi else -1) * size/2 * (1 - k)
    o.location = loc; o.scale = s

def ray(name, pts, radius=0.028, strength=1.4):
    """Polyline as separate segments, each with its own material so bounces can die off."""
    segs = []
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        m = glow(f'{name}m{i}', strength)
        segs.append((lib.tube(f'{name}{i}', [tuple(a), tuple(b)], radius, m), m, (Vector(b) - Vector(a)).length))
    return segs

def build():
    lib.workshop(); s05.deep_bench(); lib.world(); lights = lib.studio_lights()
    cam, aim = lib.camera((0, -15, 6), (0, 0, 1), 70)
    bx = props.cardboard_box(hole=True, lid_open=0.0)
    lib.visible(bx['disc'], False); s05.fix_floor(bx)
    lin = bx['liners']
    home = {k: tuple(o.location) for k, o in lin.items()}
    plug = s05.make_plug(bx['walls']['front'])

    lens = props.lens()
    gb = glue_bottle(); br = brush(); br.scale = (1.35,)*3
    RG = props.LENS_R
    ring_pts = [(RG*math.cos(math.pi/2 - math.tau*i/160), FRONT_Y - 0.02, HZ + RG*math.sin(math.pi/2 - math.tau*i/160)) for i in range(161)]
    ring = lib.tube('faceglue', ring_pts, 0.05, lib.mat('faceglue', (0.9, 0.86, 0.75), 0.15, coat=0.6, emit=(0.9, 0.8, 0.55), emit_strength=0.12))
    pm = glow('pulsem', 3.0)
    pulse = lib.tube('pulse', [(math.cos(math.tau*i/96), 0, math.sin(math.tau*i/96)) for i in range(96)], 0.012, pm, cyclic=True)

    # light sources inside the box and the rays they throw
    S = Vector((0, 1.75, 0.85))
    src = lib.lathe('src', [(0.001, -0.12), (0.085, -0.085), (0.12, 0), (0.085, 0.085), (0.001, 0.12)], glow('srcm', 3.0), 24, tuple(S))
    xi = W/2 - T - 0.04
    good = ray('good', [S, (0, FRONT_Y + 0.15, HZ), (0, FRONT_Y - 1.5, HZ)], 0.034, 1.5)
    strays = []
    for i, s in enumerate((1, -1)):
        strays.append(ray(f'a{i}', [S, (s*xi, 0.95, 0.9), (-s*xi, -0.45, 0.8), (s*xi, -1.55, 0.65), (s*0.35, -2.25, 0.4)]))
        strays.append(ray(f'b{i}', [S, (s*xi, -0.15, 0.55), (-s*xi, -1.75, 0.4), (-s*0.5, -2.3, 0.3)]))
    puffm = glow('puffm', 2.0)
    puffs = [[lib.lathe('puff', [(0.001, -0.05), (0.08, 0), (0.001, 0.05)], puffm, 20, tuple(seg_o.data.splines[0].points[0].co[:3]))
              for seg_o, _, _ in r[1:]] for r in strays]

    def update(t):
        # ---- lid ----
        k = ease_back(t, 23.95, 24.65, 0.9) if t > 23.95 else 0.0
        bx['set_lid'](k)
        # ---- the cut-out slides out of the way ----
        away = ease(t, 22.7, 23.3)
        plug.location = s05.PLUG_REST + Vector((-3.6*away, 0, 0))
        plug.rotation_euler = (math.radians(90), 0, 1.4*away)
        lib.visible(plug, t < 23.35)

        # ---- glue ring ----
        g = ease(t, 22.95, 23.6)
        lib.visible(ring, 0.001 < g and t < 24.6)
        ring.data.bevel_factor_end = max(g, 0.001)
        a = math.pi/2 - math.tau*g
        tip = Vector((RG*math.cos(a), FRONT_Y - 0.06, HZ + RG*math.sin(a)))
        inn = ease(t, 22.7, 22.95); out = ease(t, 23.6, 23.9)
        gb.location = tip + Vector((2.6, -1.0, 1.0))*(1 - inn) + Vector((3.0, -1.2, 0.8))*out
        point(gb, (0.78, -0.3, 0.55 + 0.08*math.sin(a)))
        squeeze = 1 - 0.09*math.sin(math.pi*clamp((t - 22.95)/0.65))
        gb.scale = (squeeze, 1, 1)
        lib.visible(gb, t < 23.88)

        # ---- lens flies in and seats ----
        fly = ease(t, 23.5, 24.22)
        park = Vector((0.85 + 0.05*math.sin(t*3), -4.1, 2.95 + 0.07*math.sin(t*4.3)))
        arrive = ease(t, 22.7, 23.15)
        park += Vector((1.6, 0, 0.8)) * (1 - arrive)
        ctrl = Vector((0.1, -4.6, 1.3))
        p = park*(1-fly)**2 + ctrl*2*fly*(1-fly) + SEAT*fly*fly
        press = math.sin(math.pi*clamp((t - 24.2)/0.22))
        lens.location = p + Vector((0, 0.03*press, 0))
        w = 1 - fly
        lens.rotation_euler = (math.radians(-12)*w, math.radians(20)*w*math.sin(t*2), math.radians(-38)*w)
        lens.scale = (1 + 0.035*press, 1, 1 + 0.035*press)
        u = clamp((t - 24.22)/0.4)
        lib.visible(pulse, 0 < u < 1)
        pulse.location = (0, FRONT_Y - 0.3, HZ); pulse.scale = (RG + 0.03 + 0.13*u,)*3
        set_glow(pm, 3.5*(1 - u))

        # ---- painting: back, left, floor, right ----
        kb = ease(t, 24.55, 24.9); kl = ease(t, 24.9, 25.3); kf = ease(t, 25.3, 25.68); kr = ease(t, 25.68, 26.02)
        zlin = H - T - 0.04
        reveal(lin['back'], 2, zlin, home['back'], kb, True)
        reveal(lin['left'], 1, L - 2*T - 0.02, home['left'], kl, True)
        reveal(lin['floor'], 1, L - 2*T - 0.02, home['floor'], kf, True)
        reveal(lin['right'], 1, L - 2*T - 0.02, home['right'], kr, False)
        lib.visible(lin['front'], kf > 0.5)
        yb, yf = L/2 - T, -L/2 + T
        wig = math.sin(t*30)
        def stroke(seg_t):
            if seg_t < 24.9:      # back wall, top to bottom
                return Vector((0.9*wig, yb - 0.1, H - 0.1 - kb*zlin)), Vector((0.1, -0.6, 0.8))
            if seg_t < 25.3:      # left wall, back to front
                return Vector((-W/2 + T + 0.1, yb - kl*(yb - yf), 1.05 + 0.65*wig)), Vector((0.75, -0.1, 0.65))
            if seg_t < 25.68:     # floor, back to front
                return Vector((0.9*wig, yb - kf*(yb - yf), T + 0.06)), Vector((0.15, -0.25, 0.95))
            return Vector((W/2 - T - 0.1, yf + kr*(yb - yf), 1.05 + 0.65*wig)), Vector((-0.75, -0.1, 0.65))
        pos, up = stroke(t)
        for edge in (24.9, 25.3, 25.68):        # glide between surfaces
            if abs(t - edge) < 0.08:
                m = ease(t, edge - 0.08, edge + 0.08)
                p0, u0 = stroke(edge - 0.001); p1, u1 = stroke(edge + 0.001)
                pos = p0.lerp(p1, m) + Vector((0, 0, 0.5*math.sin(math.pi*m))); up = u0.lerp(u1, m)
        inn = ease(t, 24.3, 24.55); out = ease(t, 26.02, 26.35)
        br.location = pos + Vector((1.2, -0.5, 3.5))*(1 - inn) + Vector((1.5, -0.5, 3.8))*out
        point(br, up)
        lib.visible(br, 24.3 < t < 26.3)

        # ---- camera ----
        rise = ease(t, 24.1, 24.75)
        turn = ease(t, 25.15, 25.95)
        top = ease(t, 26.0, 26.5)
        az = lerp(6.5 - 2*ease(t, 22.7, 24.1), lerp(24, -20, turn), rise); az = lerp(az, -7 + 9*ease(t, 26.3, 27.95), top)
        el = lerp(15, lerp(50, 63, top), rise)
        d = lerp(12.8, lerp(18.0, 17.2, top), rise) - 1.0*ease(t, 26.4, 27.95)
        tg = Vector((0, FRONT_Y + 0.2, 0.75)).lerp(Vector((0, -0.35, 0.8)), rise)
        orbit(cam, aim, tg, az, el, d)

        # ---- stray reflections ----
        dim = 1 - 0.45*ease(t, 26.0, 26.4)
        for name, base in (('key', 550), ('fill', 140), ('rim', 420), ('bg', 180)):
            lights[name].data.energy = base*dim
        lib.visible(src, t > 26.1)
        src.scale = (ease_back(t, 26.1, 26.35) if t > 26.1 else 0.001,)*3
        die = ease(t, 26.95, 27.65)

        def grow(o, k):
            lib.visible(o, k > 0.001)
            o.data.bevel_factor_end = max(min(k, 1), 0.001)

        d0 = clamp((t - 26.2)/0.45)
        for j, (o, m, ln) in enumerate(good):
            grow(o, d0*2 - j)
            set_glow(m, 1.35 + 0.8*die)
        for r, pf in zip(strays, puffs):
            # light runs along the path at constant speed
            run = max(t - 26.22, 0)*6.8
            done = 0.0
            for j, (o, m, ln) in enumerate(r):
                grow(o, (run - done)/ln)
                if j == 0:
                    set_glow(m, lerp(1.3, 0.45, die)); o.data.bevel_depth = lerp(0.028, 0.017, die)
                else:
                    fade = ease(t, 26.95 + 0.07*(len(r) - j), 27.3 + 0.07*(len(r) - j))
                    set_glow(m, 1.25*(0.82**j)*(1 - fade))
                    o.data.bevel_depth = 0.026*(1 - 0.85*fade)
                    if fade > 0.985: lib.visible(o, False)
                    hit = run - done            # flash where it strikes, then the paint takes it
                    q = clamp(hit/2.6)
                    lib.visible(pf[j-1], hit > 0 and t < 27.5)
                    pf[j-1].scale = (max(0.05, (1 - 0.55*q) + (0.6*math.sin(math.pi*clamp((t - 26.95 - 0.07*(len(r)-j))/0.4)))),)*3
                done += ln
        set_glow(puffm, 2.0*(1 - ease(t, 27.1, 27.5)) + 0.01)
    return update
