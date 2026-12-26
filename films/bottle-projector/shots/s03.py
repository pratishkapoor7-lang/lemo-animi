"""s03 (8.00-12.95): caps turn curves outward, close into a lens, glue bead round the rim, push in on the gap."""
import math
from mathutils import Vector
import lib, props
from s02 import point_tool

C = Vector((0, 0, 2.3))          # centre of the floating lens (s04 uses the same)
TAN = 18 / 70                    # half frame height per unit distance, 70 mm lens
BEAD = (9.95, 11.28)
A0, A1 = math.pi/2 - props.GAP, math.pi/2 - 2*math.pi + props.GAP

def cam_set(cam, aim, target, halfw, az, t, lift=0.07):
    """Frame `halfw` units either side of target, with a slight permanent drift."""
    d = halfw * 16/9 / TAN
    az += 0.012*math.sin(t*1.35)
    aim.location = target
    cam.location = Vector(target) + Vector((d*math.sin(az), -d*math.cos(az), d*lift + 0.015*math.sin(t*1.9)))

def cap_material(name):
    return lib.clear_plastic(name, (0.74, 0.88, 1.0), 1.0)

def glue_bottle():
    """Tip at origin, body along +Z."""
    r = lib.empty('gluebottle')
    white = lib.mat('gb_white', (0.78, 0.75, 0.68), 0.3, coat=0.4)
    orange = lib.mat('gb_orange', lib.PALETTE['orange'], 0.35, coat=0.3)
    lib.lathe('gb_nozzle', [(0.001, 0), (0.028, 0.01), (0.05, 0.25), (0.12, 0.45)], orange, 32, parent=r)
    lib.lathe('gb_collar', [(0.12, 0.44), (0.2, 0.46), (0.2, 0.66), (0.13, 0.68)], orange, 32, parent=r)
    lib.lathe('gb_body', [(0.13, 0.66), (0.3, 0.82), (0.33, 0.95), (0.33, 1.78), (0.28, 1.88), (0.001, 1.9)], white, 40, parent=r)
    lib.lathe('gb_label', [(0.333, 1.05), (0.333, 1.55)], lib.mat('gb_label', lib.PALETTE['blue'], 0.4), 40, parent=r)
    r.scale = (0.72,)*3
    return r

def rim(angle, y=-0.07):
    return C + Vector((props.LENS_R*math.cos(angle), y, props.LENS_R*math.sin(angle)))

def nozzle_dir(angle):
    return Vector((math.cos(angle), 0, math.sin(angle)))*0.75 + Vector((0.2, -0.65, 0.12))

def build():
    lib.workshop(); lib.world(); lib.studio_lights()
    cam, aim = lib.camera((0, -12, 3), C, 70, 0.45)
    lib.area((-2.5, -2.0, 3.8), 50, 0.6, (0.85, 0.92, 1.0), target=C)
    root = lib.empty('pair', C)
    holders, caps = [], []
    for i, sign in enumerate((-1, 1)):
        h = lib.empty(f'hold{i}', parent=root)
        c = props.lens_cap(f'pc{i}', sign, cap_material(f'pcm{i}'), parent=h)
        holders.append(h); caps.append(c)
    curve_m = lib.emission('curve', lib.PALETTE['accent'], 1.6)
    curves = []
    for i, sign in enumerate((-1, 1)):      # amber profile line so the curved side reads at a glance
        pts = [(0, sign*(props._cap_z(abs(z)) + 0.012), z) for z in (props.LENS_R*(j/20 - 1) for j in range(41))]
        curves.append(lib.tube(f'curve{i}', pts, 0.022, curve_m, parent=caps[i]))
    accent = lib.emission('acc', lib.PALETTE['accent'], 1.5)
    out = [lib.arrow(f'out{i}', accent, 0.8) for i in range(2)]
    gap = [lib.arrow(f'gap{i}', accent, 0.8) for i in range(2)]
    bead = props.glue_ring(gap=True)
    bead.location = C
    bottle = glue_bottle()

    def update(t):
        # --- caps: float in, turn the curves outward, close ---
        arrive = lib.ease(t, 7.8, 8.55)
        flip = lib.ease(t, 8.45, 9.35)
        close = lib.ease(t, 9.5, 9.95)
        face = lib.ease(t, 9.45, 10.1)
        yaw = math.radians(60)*(1 - face) + math.radians(9)*(face - lib.ease(t, 10.7, 11.5))
        root.rotation_euler = (0, 0, yaw)
        for i, side in enumerate((-1, 1)):
            d = (lib.lerp(1.55, 0.92, arrive))*(1 - close)
            bob = 0.05*math.sin(t*2.6 + i*2.4)*(1 - close)
            holders[i].location = (0, side*d, bob)
            holders[i].rotation_euler = (0, 0, math.pi*(1 - flip))

        for c in curves:
            grow = lib.ease(t, 8.15, 8.55)*(1 - lib.ease(t, 9.55, 9.85))
            c.data.bevel_factor_end = grow
            c.hide_render = c.hide_viewport = grow <= 0.001

        # --- 'outward' arrows above the two caps ---
        pop = lib.ease_back(t, 9.0, 9.3)*(1 - lib.ease(t, 9.55, 9.8))
        for i, side in enumerate((-1, 1)):
            a = out[i]
            a.location = C + Vector((side*(1.12 + 0.07*math.sin(t*7)), -0.2, 1.3))
            a.rotation_euler = (0, 0 if side > 0 else math.pi, 0)
            a.scale = (max(pop, 0.001),)*3
            lib.visible(a, pop > 0.01)

        # --- glue bead and bottle ---
        k = lib.clamp((t - BEAD[0])/(BEAD[1] - BEAD[0]))
        bead.data.bevel_factor_end = k
        bead.hide_render = bead.hide_viewport = k <= 0.001
        ang = lib.lerp(A0, A1, k)
        tip = rim(ang, -0.085)
        tip += Vector((1.7, -1.2, 1.3))*(1 - lib.ease(t, 9.55, BEAD[0]))
        tip += Vector((0.5, -1.5, 3.4))*lib.ease(t, BEAD[1] + 0.02, 11.75)
        point_tool(bottle, tip, nozzle_dir(ang))
        lib.visible(bottle, 9.55 < t < 11.7)

        # --- arrows at the gap ---
        pop = lib.ease_back(t, 11.55, 11.95)
        pulse = 0.04*(0.5 - 0.5*math.cos((t - 11.95)*6.5))
        top = C + Vector((0, -0.12, props.LENS_R))
        for i, ang2 in enumerate((math.radians(45), math.radians(135))):
            direction = Vector((math.cos(ang2), 0, -math.sin(ang2)))     # arrow +X after rotating about Y
            g = gap[i]
            g.location = top - direction*(0.15 + pulse)
            g.rotation_euler = (0, ang2, 0)
            g.scale = (max(0.55*pop, 0.001),)*3
            lib.visible(g, pop > 0.01)

        # --- camera ---
        wide = lib.lerp(1.95, 1.75, lib.ease(t, 8.0, 9.2))
        ring = lib.lerp(wide, 1.45, lib.ease(t, 9.5, 11.0))
        push = lib.ease(t, 11.2, 12.35)
        halfw = lib.lerp(ring, 0.72, push) - 0.04*lib.ease(t, 12.3, 12.95)
        target = (C + Vector((0, 0, -0.12))).lerp(C + Vector((0, 0, 0.78)), push)
        cam_set(cam, aim, target, halfw, math.radians(4)*(1 - 2*lib.ease(t, 8.0, 11.2))*(1 - push), t)
    return update
