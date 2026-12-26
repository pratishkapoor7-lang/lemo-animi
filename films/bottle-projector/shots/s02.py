"""s02 (2.30-8.00): marker draws two circles on the bottle, knife cuts them, the two domes lift off."""
import math
from mathutils import Vector
import lib, props

DRAW = [(2.42, 3.85), (4.25, 5.75)]      # marker, per circle
CUT = [(6.30, 6.82), (6.95, 7.45)]       # knife, per circle
LIFT = (7.38, 7.98)
CAP_S = props.CIRCLE_R / props.LENS_R

def along(pts, k):
    """Point at fraction k of the arc length (matches bevel_factor_end with SPLINE mapping)."""
    p = [Vector(q) for q in pts]
    seg = [(b - a).length for a, b in zip(p, p[1:])]
    x = lib.clamp(k) * sum(seg)
    for a, b, d in zip(p, p[1:], seg):
        if x <= d: return a.lerp(b, x/d)
        x -= d
    return p[-1]

def point_tool(o, tip, direction):
    """Tools are built along +Z with the tip at the origin."""
    o.location = tip
    o.rotation_euler = Vector(direction).normalized().to_track_quat('Z', 'Y').to_euler()

def marker():
    r = lib.empty('marker')
    black = lib.mat('mk_black', (0.012, 0.012, 0.015), 0.35, coat=0.3)
    grey = lib.mat('mk_grey', (0.35, 0.36, 0.38), 0.3, 0.8)
    body = lib.mat('mk_body', (0.02, 0.022, 0.03), 0.25, coat=0.5)
    band = lib.mat('mk_band', lib.PALETTE['orange'], 0.35, coat=0.3)
    lib.lathe('mk_tip', [(0.001, 0), (0.028, 0.012), (0.04, 0.13)], black, 24, parent=r)
    lib.lathe('mk_neck', [(0.04, 0.12), (0.075, 0.14), (0.095, 0.34), (0.125, 0.36)], grey, 32, parent=r)
    lib.lathe('mk_b', [(0.125, 0.36), (0.135, 0.38), (0.135, 1.5), (0.12, 1.53), (0.001, 1.53)], body, 32, parent=r)
    lib.lathe('mk_band', [(0.138, 0.55), (0.138, 0.85)], band, 32, parent=r)
    lib.lathe('mk_end', [(0.138, 1.3), (0.138, 1.5), (0.12, 1.535), (0.001, 1.54)], band, 32, parent=r)
    return r

def knife():
    r = lib.empty('knife')
    steel = lib.mat('kn_steel', (0.75, 0.78, 0.82), 0.18, 1.0)
    grip = lib.mat('kn_grip', lib.PALETTE['orange'], 0.38, coat=0.3)
    dark = lib.mat('kn_dark', (0.02, 0.02, 0.022), 0.4)
    v = [(0, -0.008, 0), (0.09, -0.008, 0.16), (0.09, -0.008, 0.46), (-0.08, -0.008, 0.46), (-0.08, -0.008, 0.3)]
    n = len(v); v += [(x, 0.008, z) for x, _, z in v]
    f = [tuple(range(n)), tuple(range(n, 2*n))[::-1]] + [(i, i+n, (i+1) % n + n, (i+1) % n) for i in range(n)]
    lib.mesh_obj('kn_blade', v, f, steel, False, r)
    lib.lathe('kn_collar', [(0.001, 0.42), (0.1, 0.43), (0.11, 0.6), (0.001, 0.6)], steel, 24, parent=r)
    lib.lathe('kn_handle', [(0.001, 0.58), (0.125, 0.6), (0.14, 0.8), (0.12, 1.2), (0.135, 1.55), (0.1, 1.66), (0.001, 1.68)], grip, 32, parent=r)
    for z in (0.78, 0.9, 1.02):
        lib.lathe('kn_ring', [(0.142, z), (0.146, z + 0.025), (0.138, z + 0.05)], dark, 32, parent=r)
    return r

def tool_dir(p):
    n = Vector((p.x, p.y, 0)).normalized()
    return n*0.75 + Vector((0.55, -0.15, 0.5))

def build():
    lib.workshop(); lib.world(); lib.studio_lights()
    cam, aim = lib.camera((0, -13, 4), (0, -0.9, 2.2), 70, 0.45)
    # soft strip so the clear bottle shows a clean highlight down its side
    lib.area((-3.2, -2.2, 2.6), 60, 0.7, (0.85, 0.92, 1.0), target=(0, 0, 2.2))
    props.bottle()
    circles = [props.circle_points(i, 120) for i in range(2)]
    ink = lib.mat('ink', (0.006, 0.006, 0.01), 0.3)
    glow = lib.emission('cutglow', lib.PALETTE['accent'], 1.8)
    lines = [lib.tube(f'ink{i}', c, 0.028, ink) for i, c in enumerate(circles)]
    front = lambda c, d: [(x, y - d, z) for x, y, z in c]
    cuts = [lib.tube(f'cut{i}', front(c, 0.022), 0.017, glow) for i, c in enumerate(circles)]
    rim_m = lib.mat('holerim', (0.55, 0.7, 0.82), 0.2)
    holes = [lib.tube(f'hole{i}', front(c, 0.012), 0.012, rim_m) for i, c in enumerate(circles)]
    mk, kn = marker(), knife()
    caps = []
    for i, (cx, cz) in enumerate(props.CIRCLE_CENTRES):
        root = lib.empty(f'piece{i}')
        props.lens_cap(f'cut_cap{i}', -1, lib.clear_plastic(f'domem{i}', (0.78, 0.9, 1.0), 1.0), parent=root)
        edge = [(props.LENS_R*math.cos(math.tau*k/90), -0.012, props.LENS_R*math.sin(math.tau*k/90)) for k in range(90)]
        lib.tube(f'capink{i}', edge, 0.045, ink, root, True)
        rim = lib.tube(f'caprim{i}', [(x*1.07, y, z*1.07) for x, y, z in edge], 0.016, glow, root, True)
        root.scale = (CAP_S,)*3
        caps.append(root)

    def update(t):
        # --- camera: slow push in on the circles, small ease back for the lift ---
        k = lib.ease(t, 2.3, 5.9)
        back = lib.ease(t, 6.9, 7.9)
        dist = lib.lerp(12.8, 8.9, k) + 1.9*back - 0.15*lib.ease(t, 6.0, 7.0)
        az = math.radians(-7 + 11*lib.ease(t, 2.0, 8.3) + 0.6*math.sin(t*1.3))
        target = Vector((0, -0.85, lib.lerp(2.2, 1.68, k)))
        aim.location = target
        cam.location = target + Vector((dist*math.sin(az), -dist*math.cos(az), dist*0.15 + 0.03*math.sin(t*1.7)))

        # --- ink lines ---
        for i, (a, b) in enumerate(DRAW):
            d = lib.ease(t, a, b)*0.35 + lib.clamp((t - a)/(b - a))*0.65
            lines[i].data.bevel_factor_end = d
            lines[i].hide_render = lines[i].hide_viewport = d <= 0.001

        # --- marker ---
        def prog(i):
            a, b = DRAW[i]; return lib.ease(t, a, b)*0.35 + lib.clamp((t - a)/(b - a))*0.65
        start = [Vector(c[0]) for c in circles]
        if t < DRAW[0][1]:
            tip = along(circles[0], prog(0))
            tip = tip + Vector((1.2, -0.9, 0.7))*(1 - lib.ease(t, 2.22, DRAW[0][0]))
        elif t < DRAW[1][0]:
            h = lib.ease(t, DRAW[0][1], DRAW[1][0])
            tip = Vector(circles[0][-1]).lerp(start[1], h) + Vector((0.2, -0.7, 0.15))*math.sin(math.pi*h)
        else:
            tip = along(circles[1], prog(1))
            tip = tip + Vector((2.6, -1.2, 1.6))*lib.ease(t, DRAW[1][1] + 0.05, 6.25)
        point_tool(mk, tip, tool_dir(tip))
        lib.visible(mk, t < 6.22)

        # --- knife and cut lines ---
        for i, (a, b) in enumerate(CUT):
            d = lib.clamp((t - a)/(b - a))
            cuts[i].data.bevel_factor_end = d
            gone = t > LIFT[0] + 0.45
            cuts[i].hide_render = cuts[i].hide_viewport = d <= 0.001 or gone
        if t < CUT[0][1]:
            tip = along(front(circles[0], 0.05), lib.clamp((t - CUT[0][0])/(CUT[0][1] - CUT[0][0])))
            tip = tip + Vector((1.8, -1.2, 1.2))*(1 - lib.ease(t, 5.9, CUT[0][0]))
        elif t < CUT[1][0]:
            h = lib.ease(t, CUT[0][1], CUT[1][0])
            tip = Vector(front(circles[0], 0.05)[-1]).lerp(Vector(front(circles[1], 0.05)[0]), h) + Vector((0, -0.6, 0))*math.sin(math.pi*h)
        else:
            tip = along(front(circles[1], 0.05), lib.clamp((t - CUT[1][0])/(CUT[1][1] - CUT[1][0])))
            tip = tip + Vector((2.8, -1.0, 0.8))*lib.ease(t, CUT[1][1], 7.85)
        point_tool(kn, tip, (0.6, -0.65, 0.48))
        lib.visible(kn, 5.9 < t < 7.82)

        # --- domes lift toward the camera ---
        for i, (cx, cz) in enumerate(props.CIRCLE_CENTRES):
            a = LIFT[0] + 0.07*i
            u = lib.ease(t, a, a + 0.55)
            y0 = props.bottle_front(cx, cz)[1] + props.LENS_H*CAP_S - 0.03
            side = -1 if i == 0 else 1
            caps[i].location = (cx + side*0.2*u, lib.lerp(y0, -3.6, u), cz + (0.45 if i == 0 else -0.15)*u)
            caps[i].rotation_euler = (math.radians(-10)*u, 0, side*math.radians(48)*u)
            holes[i].hide_render = holes[i].hide_viewport = t < a
            lib.visible(caps[i], t >= a)
            if t >= a:
                lines[i].hide_render = lines[i].hide_viewport = True
    return update
