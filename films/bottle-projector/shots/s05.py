"""s05 18.80-22.70: the cardboard box drops onto the bench, then a craft knife cuts the round hole.
Also holds the small helpers shared by s06 and s07."""
import bpy, math
from mathutils import Vector, Matrix
import lib, props
from lib import ease, lerp, clamp

FRONT_Y = -props.BOX_L / 2          # outer face of the lens end
HZ, R = props.HOLE_Z, props.HOLE_R

# ---------- shared helpers ----------
def orbit(cam, aim, target, az, el, d):
    """az: degrees from the -Y axis toward +X; el: elevation in degrees."""
    a, e = math.radians(az), math.radians(el); tg = Vector(target)
    aim.location = tg
    cam.location = tg + Vector((math.sin(a)*math.cos(e), -math.cos(a)*math.cos(e), math.sin(e))) * d

def glow(name, strength=2.5):
    return lib.emission(name, lib.PALETTE['accent'], strength)

def set_glow(m, k): lib.bsdf(m).inputs['Emission Strength'].default_value = k

def point(o, direction):
    """Aim the object's local +Z along direction."""
    o.rotation_euler = Vector(direction).normalized().to_track_quat('Z', 'Y').to_euler()

def fix_floor(bx):
    """The kit's floor slab is coplanar with the wall faces and renders black there: tuck it in a hair."""
    bx['walls']['floor'].scale = (1 - 0.012/props.BOX_W, 1 - 0.012/props.BOX_L, 1)

def make_plug(front_panel):
    """Cut-out disc in the front panel's own object space, so the card grain matches until it comes away."""
    n, T = 96, props.BOX_T
    v = [(R*math.cos(math.tau*i/n), y, HZ + R*math.sin(math.tau*i/n)) for y in (-T/2, T/2) for i in range(n)]
    f = [tuple(range(n)), tuple(range(n, 2*n))[::-1]] + [(i, n+i, n+(i+1) % n, (i+1) % n) for i in range(n)]
    piv = lib.empty('plugpivot')
    o = lib.mesh_obj('plugdisc', v, f, front_panel.data.materials[0], False, piv)
    o.location = (0, 0, -HZ)
    return piv

PLUG_HOME = Vector((0, FRONT_Y + props.BOX_T/2, HZ))
PLUG_REST = Vector((-0.25, FRONT_Y - 1.25, props.BOX_T/2 + 0.005))

def knife():
    root = lib.empty('knife')
    steel = lib.mat('ksteel', (0.72, 0.74, 0.78), 0.22, 1.0)
    orange = lib.mat('kgrip', lib.PALETTE['orange'], 0.35, coat=0.4)
    dark = lib.mat('kdark', (0.015, 0.015, 0.018), 0.45)
    pts = [(0, 0), (0.085, 0.2), (0.085, 0.5), (-0.085, 0.5), (-0.085, 0.09)]
    n = len(pts)
    v = [(x, y, z) for y in (-0.012, 0.012) for x, z in pts]
    f = [tuple(range(n)), tuple(range(n, 2*n))[::-1]] + [(i, n+i, n+(i+1) % n, (i+1) % n) for i in range(n)]
    lib.mesh_obj('kblade', v, f, steel, False, root)
    lib.box('kcollar', (0.22, 0.12, 0.2), (0, 0, 0.55), steel, 0.02, root)
    lib.box('khandle', (0.27, 0.17, 1.35), (0, 0, 1.3), orange, 0.07, root)
    for i in range(5): lib.box('krib', (0.28, 0.185, 0.04), (0, 0, 0.9 + i*0.11), dark, 0.008, root)
    lib.box('kcap', (0.29, 0.19, 0.2), (0, 0, 2.05), dark, 0.05, root)
    lib.box('kslide', (0.09, 0.07, 0.2), (0, -0.11, 1.65), dark, 0.02, root)
    return root

def circle(a, r=R, y=FRONT_Y):
    return Vector((r*math.cos(a), y, HZ + r*math.sin(a)))

def set_radius(o, r):
    o.data.bevel_depth = r

def deep_bench():
    """Same bench top, run further toward the camera so the void under its front edge never shows."""
    import bpy
    old = bpy.data.objects['bench']; m = old.data.materials[0]
    bpy.data.objects.remove(old)
    lib.box('bench', (30, 36, 0.5), (0, -12.5, -0.25), m, 0.04)

# ---------- shot ----------
def build():
    lib.workshop(); deep_bench(); lib.world(); lib.studio_lights()
    cam, aim = lib.camera((0, -15, 6), (0, 0, 1), 70)
    bx = props.cardboard_box(hole=True, lid_open=0.0)
    for o in bx['liners'].values(): lib.visible(o, False)
    lib.visible(bx['disc'], False); fix_floor(bx)
    plug = make_plug(bx['walls']['front'])
    kn = knife()
    gm = glow('cutglow', 3.0)
    line = lib.tube('cutline', [tuple(circle(math.pi/2 - math.tau*i/160, R, FRONT_Y - 0.012)) for i in range(161)], 0.026, gm)
    spark = lib.lathe('spark', [(0.001, -0.07), (0.05, -0.04), (0.07, 0), (0.05, 0.04), (0.001, 0.07)], glow('sparkm', 7.0), 16)
    root = bx['root']

    def update(t):
        # drop, two bounces, a little squash
        if t < 19.35:
            u = clamp((t - 18.8) / 0.55); z = 2.6 * (1 - u*u)
        elif t < 19.8:
            u = (t - 19.35) / 0.45; z = 0.42 * 4*u*(1-u)
        elif t < 20.05:
            u = (t - 19.8) / 0.25; z = 0.1 * 4*u*(1-u)
        else:
            z = 0.0
        sq = 0.0
        for hit, amp in ((19.35, 0.07), (19.8, 0.03)):
            if hit <= t < hit + 0.16: sq = amp * math.sin(math.pi*(t - hit)/0.16)
        k = 1 - ease(t, 18.8, 19.9)
        root.location = (-0.9*k, 0, z)
        root.rotation_euler = (math.radians(5)*k*math.cos(9*(t - 19.35)), math.radians(-7)*k*k, math.radians(-10)*k)
        root.scale = (1 + sq*0.5, 1 + sq*0.5, 1 - sq)

        # camera: three-quarter view, then round to the lens end
        c = ease(t, 19.9, 20.85)
        push = ease(t, 20.85, 22.7)
        az = lerp(34, 9, c) - 2.5*push + 3*(1 - ease(t, 18.8, 20.0))
        el = lerp(27, 15, c)
        d = lerp(21.5, 13.6, c) - 0.8*push
        tg = Vector((0, 0, 0.95)).lerp(Vector((0, FRONT_Y + 0.2, 0.75)), c)
        orbit(cam, aim, tg, az, el, d)

        # knife
        p = clamp((t - 20.65) / 1.5); p = p*0.65 + 0.35*p*p*(3 - 2*p)
        a = math.pi/2 - math.tau*p
        tip = circle(a, R, FRONT_Y - 0.004)
        direction = Vector((0.62, -0.62, 0.45 + 0.12*math.sin(a)))
        inn = ease(t, 20.25, 20.65); out = ease(t, 22.15, 22.5)
        off = Vector((2.2, -1.6, 2.2))
        kn.location = tip + off*(1 - inn) + off*out
        point(kn, direction + Vector((0.02*math.sin(t*23), 0, 0.02*math.cos(t*19))))
        lib.visible(kn, 20.25 < t < 22.48)

        # accent line follows the blade, thins away once the plug is out
        lib.visible(line, t > 20.66)
        line.data.bevel_factor_end = max(p, 0.001)
        set_radius(line, 0.026 * (1 - 0.999*ease(t, 22.4, 22.68)))
        lib.visible(spark, 20.66 < t < 22.15)
        spark.location = circle(a, R, FRONT_Y - 0.03)
        spark.scale = (0.85 + 0.3*math.sin(t*40),)*3

        # plug: push out, tip over, land on the bench
        push_out = ease(t, 22.15, 22.27); fall = clamp((t - 22.25) / 0.4)
        start = PLUG_HOME + Vector((0, -0.14*push_out, 0))
        plug.location = Vector((lerp(start.x, PLUG_REST.x, fall), lerp(start.y, PLUG_REST.y, ease(fall, 0, 1)),
                                lerp(start.z, PLUG_REST.z, fall*fall)))
        if fall > 0:
            plug.rotation_euler = (math.radians(90)*fall**1.5, math.radians(14)*math.sin(math.pi*fall), 0)
            plug.scale = (1, 1, 1)
        else:               # still part of the box: ride along with the drop
            root_m = Matrix.LocRotScale(root.location, root.rotation_euler, root.scale) @ Matrix.Translation(start)
            plug.location, plug.rotation_euler, plug.scale = root_m.to_translation(), root_m.to_euler(), root_m.to_scale()
    return update
