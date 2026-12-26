"""s05 (18-24) phone rises and rolls over slowly; the drop stays and ends up hanging under the lens; low angle."""
import math
from mathutils import Vector, Euler
import lib, props
from s01 import cam_at, lens_drop, ring, PHONE_XY, GLASS_XY, DROP_H
from s03 import wallpaper_tex, REST_BACK_Z

HI = 1.9

def build():
    lib.workshop(); lib.world(); lib.studio_lights()
    cam, aim = lib.camera((0, -12, 6), (0, 0, 1), 70, 0.35)
    p = props.phone(screen_image=wallpaper_tex(), glow=0.8)['root']
    g = props.glass_of_water(); g.location = (GLASS_XY[0] + 1.5, GLASS_XY[1] + 0.6, 0)
    d = lens_drop(p)
    acc = lib.emission('accm', lib.PALETTE['accent'], 2.0)
    rr = ring('dropring', props.LENS_R + 0.085, 0.007, acc)
    R = 1.3
    aroot = lib.empty('arrowroot', (PHONE_XY[0], -0.9, HI))
    arc = [(R*math.cos(a), 0, R*math.sin(a)) for a in (math.radians(20 + 140*i/40) for i in range(41))]
    at = lib.tube('arc', arc, 0.025, acc, parent=aroot)
    head = lib.mesh_obj('head', [(-0.13, 0, 0), (0.13, 0, 0), (0, 0, -0.23)], [(0, 1, 2)], acc, False, aroot)
    head.location = arc[-1]; head.rotation_euler = (0, -math.radians(160), 0)
    # lights that pick out the hanging drop from below / behind
    under = lib.area((-2.4, -2.0, 0.5), 25, 0.8, (0.8, 0.9, 1.0), target=(-1.15, -1.15, 1.65))
    behind = lib.area((-0.2, 0.2, 1.1), 14, 0.5, (1.0, 0.72, 0.4), target=(-1.15, -1.15, 1.65))

    def update(t):
        lift = lib.ease(t, 18.35, 19.5)
        flip = lib.ease(t, 19.5, 21.5)          # slow roll about the long axis
        yaw = lib.ease(t, 21.35, 22.75)         # then swing the lens end to the front
        z = lib.lerp(REST_BACK_Z, HI, lift) + 0.012*math.sin(t*2.1)*lift
        loc = Vector((PHONE_XY[0], PHONE_XY[1], z))
        rot = Euler((0, math.pi*flip, math.pi*yaw), 'XYZ')
        p.location = loc; p.rotation_euler = rot
        M = rot.to_matrix()
        base = loc + M @ Vector((*props.LENS_XY, props.LENS_TOP))
        # drop jiggles gently and sags once it hangs
        w = math.sin(t*9)*0.05*lib.ease(t, 19.5, 20.0)*(1 - 0.6*lib.ease(t, 22.6, 23.6))
        sag = 1 + 0.16*lib.ease(t, 20.4, 21.8)
        d.scale = (1 - w*0.5, 1 - w*0.5, sag + w)
        rr.location = base; rr.rotation_euler = rot
        k = lib.ease(t, 22.7, 23.2)
        rr.scale = (1.8 - 0.8*k,)*3
        lib.visible(rr, t > 22.7)
        at.data.bevel_factor_end = lib.ease(t, 19.3, 20.0)
        lib.visible(aroot, 19.3 < t < 21.2)
        head.hide_render = head.hide_viewport = not (19.95 < t < 21.2)
        # camera: dome -> wide for the roll -> low side angle on the hanging drop
        a = lib.ease(t, 18.1, 19.6); b = lib.ease(t, 21.5, 23.4)
        start = Vector((PHONE_XY[0] + props.LENS_XY[0], PHONE_XY[1] + props.LENS_XY[1], REST_BACK_Z + 0.2))
        target = start.lerp(Vector((PHONE_XY[0], 0.1, 1.6)), a)
        target = target.lerp(base + Vector((0.04, 0, -0.1)), b)
        width = lib.lerp(lib.lerp(1.8, 4.0, a), 1.35, b) - 0.08*lib.ease(t, 23.2, 24.0)
        el = lib.lerp(lib.lerp(28, 21, a), -4.0, b)
        az = lib.lerp(lib.lerp(-12, 8, a), -30, b) + 5*lib.ease(t, 23.0, 24.0)
        cam_at(cam, aim, target, width, el, az, t, drift=0.5)
        cam.data.dof.aperture_fstop = lib.lerp(0.35, 0.55, b)
    return update
