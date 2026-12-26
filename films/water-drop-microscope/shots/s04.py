"""s04 (12-18) toothpick dips in the glass, carries a drop to the main lens, sets it down; push in on the dome."""
import math
from mathutils import Vector, Euler
import lib, props
from s01 import cam_at, drop_mat, lens_drop, ring, DROP_H, PHONE_XY, GLASS_XY
from s03 import wallpaper_tex, REST_BACK_Z

def bez(pts, u):
    p = [Vector(q) for q in pts]
    while len(p) > 1: p = [a.lerp(b, u) for a, b in zip(p, p[1:])]
    return p[0]

def build():
    lib.workshop(); lib.world(); lib.studio_lights()
    cam, aim = lib.camera((0, -12, 6), (0, 0, 1), 70, 0.35)
    p = props.phone(screen_image=wallpaper_tex(), glow=0.8)['root']
    p.location = (*PHONE_XY, REST_BACK_Z)
    g = props.glass_of_water(); g.location = (*GLASS_XY, 0)
    pick = props.toothpick()
    carry = lib.lathe('carry', [(0.001, -0.11)] + [(0.11*math.sin(math.pi*i/16), -0.11*math.cos(math.pi*i/16)) for i in range(1, 12)] + [(0.05, 0.11), (0.001, 0.16)], drop_mat('carrym', 1.4), 40)
    d = lens_drop(p)
    lens = Vector((PHONE_XY[0] + props.LENS_XY[0], PHONE_XY[1] + props.LENS_XY[1], REST_BACK_Z + props.LENS_TOP))
    acc = lib.emission('accm', lib.PALETTE['accent'], 1.8)
    rr = ring('dropring', props.LENS_R + 0.095, 0.0075, acc)
    rr.location = lens + Vector((0, 0, 0.005))
    ripple = ring('ripple', 0.2, 0.012, lib.emission('rip', (0.6, 0.85, 1.0), 1.0))
    ripple.location = (*GLASS_XY, 1.26)
    spec = lib.area(lens + Vector((-1.1, -0.3, 1.0)), 8, 0.35, (0.9, 0.95, 1.0), target=lens)
    back = lib.area(lens + Vector((0.5, 1.2, 0.5)), 10, 0.5, (1.0, 0.75, 0.45), target=lens)
    G = Vector((*GLASS_XY, 0))
    high = G + Vector((0, 0, 2.55)); wet = G + Vector((-0.05, 0, 1.0))
    touch = lens + Vector((0, 0, DROP_H + 0.02))

    def update(t):
        # toothpick tip
        if t < 13.75:
            a = lib.ease(t, 12.15, 12.9); b = lib.ease(t, 13.05, 13.75)
            tip = high.lerp(wet, a) if t < 13.05 else wet.lerp(high, b)
        elif t < 14.95:
            tip = bez([high, high + Vector((-0.5, -0.1, 0.45)), lens + Vector((0.1, 0, 1.45)), lens + Vector((0, 0, 0.85))], lib.ease(t, 13.75, 14.95))
        elif t < 15.95:
            tip = (lens + Vector((0, 0, 0.85))).lerp(touch, lib.ease(t, 14.95, 15.65))
        else:
            tip = bez([touch, lens + Vector((0.15, 0, 0.8)), lens + Vector((2.4, -0.2, 2.6))], lib.ease(t, 15.95, 16.75))
        pick.location = tip
        pick.rotation_euler = (math.radians(12), math.radians(lib.lerp(29, 40, lib.ease(t, 13.8, 15.2))), 0)
        lib.visible(pick, t < 16.7)
        # drop on the tip
        give = lib.ease(t, 15.55, 15.9)
        on = lib.ease(t, 13.15, 13.4)*(1 - give)
        carry.location = tip + Vector((0, 0, -0.07*on))
        carry.scale = (max(on, 0.001),)*3
        lib.visible(carry, on > 0.01)
        # drop on the lens: grows as it leaves the tip, then settles with a wobble
        w = math.sin((t - 15.9)*22)*math.exp(-(t - 15.9)*5) if t > 15.9 else 0.0
        d.scale = (max(give, 0.001)*(1 - 0.08*w), max(give, 0.001)*(1 - 0.08*w), max(give, 0.001)*(1 + 0.25*w))
        lib.visible(d, give > 0.01)
        # ripple where the pick enters / leaves the water
        u = lib.clamp((t - 12.7)/0.9)
        ripple.scale = (1 + 1.6*u,)*3; ripple.data.bevel_depth = 0.012*(1 - u) + 0.0005
        lib.visible(ripple, 12.7 < t < 13.6)
        k = lib.ease_back(t, 16.45, 16.95)
        rr.scale = (1.9 - 0.9*k,)*3
        lib.visible(rr, t > 16.45)
        # camera: glass -> follow the drop -> push in on the dome
        a = lib.ease(t, 13.35, 14.9); b = lib.ease(t, 15.2, 17.4)
        target = Vector((0.8, 1.55, 1.35)).lerp(lens + Vector((0.12, 0, 0.45)), a)
        target = target.lerp(lens + Vector((0, 0, 0.05)), b)
        width = lib.lerp(lib.lerp(3.0, 2.4, a), 1.18, b) - 0.07*lib.ease(t, 17.4, 18.0)
        el = lib.lerp(lib.lerp(22, 25, a), 21, b)
        cam_at(cam, aim, target, width, el, lib.lerp(lib.lerp(-4, -10, a), -20, b) + 4*lib.ease(t, 16.8, 18.0), t, drift=0.6)
        cam.data.dof.aperture_fstop = lib.lerp(0.35, 0.6, b)
    return update
