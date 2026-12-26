"""s02 (3-7) phone (in its case, screen up) lands on the desk beside a glass; one drop rises out and is ringed."""
import math
from mathutils import Vector
import lib, props
from s01 import cam_at, drop_mat, ring, PHONE_XY, GLASS_XY
from s03 import make_case, wallpaper_tex, REST_UP_Z

def teardrop(r=0.24):
    prof = [(0.001, -r)] + [(r*math.sin(math.pi*i/20), -r*math.cos(math.pi*i/20)) for i in range(1, 12)]
    prof += [(r*0.82, r*0.45), (r*0.55, r*0.9), (r*0.28, r*1.35), (0.001, r*1.75)]
    return lib.lathe('tear', prof, drop_mat('tearm', 1.3), 48)

def build():
    lib.workshop(); lib.world(); lib.studio_lights()
    cam, aim = lib.camera((0, -12, 6), (0, 0, 1), 62, 0.3)
    p = props.phone(screen_image=wallpaper_tex(), glow=0.8)['root']
    case = make_case()
    g = props.glass_of_water(); g.location = (*GLASS_XY, 0)
    d = teardrop()
    acc = lib.emission('accm', lib.PALETTE['accent'], 2.5)
    halo = ring('halo', 0.46, 0.022, acc, plane='XZ')
    halo2 = ring('halo2', 0.46, 0.012, acc, plane='XZ')
    lib.area((2.8, 0.2, 3.2), 45, 0.8, (0.6, 0.85, 1.0), target=(*GLASS_XY, 2.3))
    def update(t):
        land = lib.ease(t, 3.0, 3.75)
        z = REST_UP_Z + 1.3*(1 - land) + 0.05*math.sin(math.pi*lib.clamp((t - 3.75)/0.25))
        loc = Vector((PHONE_XY[0] - 0.5*(1 - land), PHONE_XY[1], z))
        rot = (0, math.pi + math.radians(14)*(1 - land), 0)
        p.location = case.location = loc; p.rotation_euler = case.rotation_euler = rot
        # drop lifts out of the glass
        up = lib.ease(t, 4.6, 5.7)
        dz = lib.lerp(1.0, 2.7, up) + 0.06*math.sin((t - 5.7)*3.2)*lib.ease(t, 5.7, 6.0)
        d.location = (*GLASS_XY, dz)
        st = lib.ease(t, 4.6, 5.0)
        stretch = 1 + 0.3*math.sin(math.pi*up)
        d.scale = (st/stretch**0.5, st/stretch**0.5, st*stretch) if st > 0 else (0.001,)*3
        lib.visible(d, t > 4.6)
        for o, a, pulse in ((halo, 5.55, 0.0), (halo2, 5.9, 1.0)):
            k = lib.ease(t, a, a + 0.45)
            s = lib.ease_back(t, a, a + 0.45)
            if pulse:
                u = ((t - a)/0.9) % 1.0
                s = 1.0 + 0.45*u; o.data.bevel_depth = 0.012*(1 - u) + 0.001
            o.location = (GLASS_XY[0], GLASS_XY[1], dz + 0.08); o.scale = (max(s, 0.001),)*3
            lib.visible(o, t > a and k > 0)
        k = lib.ease(t, 3.0, 7.0)
        focus = lib.ease(t, 4.7, 5.9)
        target = Vector((-0.05, 0.35, 0.25)).lerp(Vector((0.05, 0.6, 0.85)), focus)
        cam_at(cam, aim, target, lib.lerp(4.85, 4.4, k), lib.lerp(31, 24, focus), lib.lerp(-8, 1, k), t)
    return update
