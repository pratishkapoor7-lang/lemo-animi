"""s04 (12.95-18.80): syringe fills the lens through the gap, gap is sealed, hero turn of the finished lens."""
import math, os
import bmesh
from mathutils import Vector
import lib, props
from s02 import point_tool
from s03 import C, A0, cam_set, cap_material, glue_bottle, nozzle_dir

FILL = (14.15, 15.70)
SEAL = (16.14, 16.48)
TILT = math.radians(11)
AXIS = Vector((math.sin(TILT), 0, math.cos(TILT)))     # syringe axis, needle tip -> thumb rest

def syringe():
    """Needle tip at origin, +Z up. Returns (root, set_plunger(k)) with k 0 = full, 1 = empty."""
    r = lib.empty('syringe')
    steel = lib.mat('sy_steel', (0.75, 0.78, 0.82), 0.2, 1.0)
    hub = lib.mat('sy_hub', lib.PALETTE['orange'], 0.35, coat=0.3)
    white = lib.mat('sy_white', (0.78, 0.76, 0.72), 0.35)
    black = lib.mat('sy_black', (0.008, 0.008, 0.01), 0.45)
    liquid = lib.mat('sy_water', (0.06, 0.42, 0.9), 0.15, emit=(0.02, 0.2, 0.6), emit_strength=0.35)
    lib.lathe('sy_needle', [(0.001, 0), (0.022, 0.05), (0.022, 0.62)], steel, 16, parent=r)
    lib.lathe('sy_hubm', [(0.03, 0.56), (0.08, 0.62), (0.09, 0.82), (0.14, 0.86)], hub, 24, parent=r)
    z0, z1 = 0.86, 2.0; R = 0.24
    lib.lathe('sy_barrel', [(0.1, z0 - 0.02), (R, z0), (R, z1), (R + 0.03, z1 + 0.02)], lib.clear_plastic('sy_pet'), 40, parent=r)
    lib.lathe('sy_lip', [(R, z1), (R + 0.04, z1), (R + 0.04, z1 + 0.05), (R, z1 + 0.05)], white, 40, parent=r)
    lib.box('sy_flange', (0.86, 0.2, 0.06), (0, 0, z1 + 0.05), white, 0.025, r)
    for i in range(10):          # graduation ticks on the camera side
        z = z0 + 0.1 + i*0.1; half = 0.42 if i % 4 == 0 else 0.24
        pts = [((R + 0.004)*math.sin(a), -(R + 0.004)*math.cos(a), z) for a in (half*(j/4 - 1) - 0.25 for j in range(9))]
        lib.tube('sy_tick', pts, 0.008, black, r, res=2)
    water = lib.lathe('sy_fill', [(0.001, 0), (R - 0.035, 0), (R - 0.035, 1.0), (0.001, 1.0)], liquid, 32, (0, 0, z0 + 0.04), r)
    piston = lib.empty('sy_piston', parent=r)
    lib.lathe('sy_stopper', [(0.001, 0), (R - 0.02, 0.0), (R - 0.015, 0.14), (0.001, 0.14)], black, 32, parent=piston)
    lib.lathe('sy_rod', [(0.001, 0.12), (0.07, 0.12), (0.07, 1.35), (0.001, 1.35)], white, 20, parent=piston)
    lib.lathe('sy_thumb', [(0.001, 1.35), (0.25, 1.35), (0.27, 1.42), (0.001, 1.46)], hub, 32, parent=piston)
    def set_plunger(k):
        length = lib.lerp(0.85, 0.04, k)
        water.scale = (1, 1, length)
        piston.location.z = z0 + 0.04 + length
    set_plunger(0)
    return r, set_plunger

def photo_card():
    """Framed sunset print; stands behind the lens so the magnification is obvious."""
    r = lib.empty('card')
    pm = lib.image_mat('cardpic', os.path.join(lib.TEX, 'photo.png'), emit=0.85, rough=0.5)
    lib.plane_uv('pic', 2.7, 1.35, pm, (0, -0.03, 0), parent=r)
    lib.box('mount', (2.9, 0.04, 1.55), (0, 0.0, 0), lib.mat('mount', (0.75, 0.7, 0.6), 0.6), 0.015, r)
    r.scale = (0.88,)*3
    return r

def build():
    lib.workshop(); lib.world(); lib.studio_lights()
    cam, aim = lib.camera((0, -12, 3), C, 70, 0.45)
    lib.area((-2.5, -2.0, 3.8), 50, 0.6, (0.85, 0.92, 1.0), target=C)
    root = lib.empty('lens', C)
    for i, sign in enumerate((-1, 1)):
        props.lens_cap(f'lc{i}', sign, cap_material(f'lcm{i}'), parent=root)
    bead = props.glue_ring(root, gap=True)
    seal = lib.tube('seal', [(props.LENS_R*math.cos(a), 0, props.LENS_R*math.sin(a)) for a in
                             (math.pi/2 + (props.GAP + 0.015)*(1 - j/6) for j in range(13))],
                    0.079, bead.data.materials[0], parent=root)
    water, set_level = props.water_volume(root)
    # props.water_volume winds its faces inward, which makes it a diverging lens: point the normals out
    bm = bmesh.new(); bm.from_mesh(water.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(water.data); bm.free()
    wm = lib.bsdf(water.data.materials[0])
    line = lib.tube('waterline', [(0, 0, 0), (1, 0, 0)], 0.016, lib.emission('wl', (0.35, 0.75, 1.0), 1.3))
    syr, set_plunger = syringe()
    bottle = glue_bottle()
    card = photo_card()
    top = C + Vector((0, 0, props.LENS_R))
    R = props.LENS_R*0.975

    def update(t):
        # --- syringe ---
        come = lib.ease(t, 12.95, 14.0)
        leave = lib.ease(t, 15.75, 16.2)
        tip = top + Vector((0, 0, -0.3)) + AXIS*(2.8*(1 - come) + 0.7*lib.ease(t, 15.72, 15.95)) + Vector((2.6, -0.4, 1.2))*leave
        point_tool(syr, tip, AXIS)
        fill = lib.clamp((t - FILL[0])/(FILL[1] - FILL[0]))
        fill = 0.3*fill + 0.7*fill*fill*(3 - 2*fill)
        set_plunger(fill)
        lib.visible(syr, 13.0 < t < 16.2)

        # --- water rising in the lens ---
        set_level(fill)
        hero = lib.ease(t, 16.6, 17.1)
        wm.inputs['Base Color'].default_value = (*lib.lerp((0.45, 0.76, 1.0), (0.9, 0.97, 1.0), hero), 1)
        z = -R + 2*R*fill
        half = math.sqrt(max(R*R - z*z, 0.0))
        show = 0.001 < fill < 0.985
        line.hide_render = line.hide_viewport = not show
        for p, x in zip(line.data.splines[0].points, (-half, half)):
            p.co = (C.x + x, C.y - 0.02 - props._cap_z(min(abs(z), props.LENS_R)) , C.z + z + 0.008*math.sin(t*21 + x*5), 1)

        # --- glue dab seals the gap ---
        s = lib.clamp((t - SEAL[0])/(SEAL[1] - SEAL[0]))
        seal.data.bevel_factor_end = s
        seal.hide_render = seal.hide_viewport = s <= 0.001
        ang = math.pi/2 + props.GAP*(1 - 2*s)
        nt = C + Vector((props.LENS_R*math.cos(ang), -0.085, props.LENS_R*math.sin(ang)))
        nt += Vector((-1.8, -0.8, 1.6))*(1 - lib.ease(t, 15.85, SEAL[0])) + Vector((-1.9, -1.0, 1.9))*lib.ease(t, SEAL[1] + 0.02, 16.85)
        point_tool(bottle, nt, nozzle_dir(math.radians(112)))
        lib.visible(bottle, 15.85 < t < 16.82)

        # --- finished lens turns; photo slides in behind it ---
        turn = lib.ease(t, 16.75, 17.5)
        sweep = lib.ease(t, 16.85, 18.9)
        root.rotation_euler = (0, 0, turn*math.radians(lib.lerp(-32, 24, sweep)))
        root.location = C + Vector((0, 0, 0.035*math.sin(t*2.2)*turn))
        arrive = lib.ease(t, 16.65, 17.3)
        card.location = C + Vector((-0.37 + 0.16*(sweep - 0.5) - 3.6*(1 - arrive), 1.15, 0.1))
        card.rotation_euler = (0, 0, math.radians(-5)*(1 - arrive))
        lib.visible(card, t > 16.65)

        # --- camera: gap close-up -> pull back for the syringe -> seal -> hero ---
        k = lib.ease(t, 12.95, 13.95)
        halfw = lib.lerp(0.68, 1.85, k)
        target = (C + Vector((0, 0, 0.78))).lerp(C + Vector((0, 0, 0.45)), k)
        a = lib.ease(t, 15.75, 16.3)
        halfw = lib.lerp(halfw, 1.3, a); target = target.lerp(C + Vector((0, 0, 0.35)), a)
        b = lib.ease(t, 16.6, 17.4)
        halfw = lib.lerp(halfw, 1.65, b) - 0.22*lib.ease(t, 17.4, 18.8)
        target = target.lerp(C + Vector((0, 0, -0.08)), b)
        cam_set(cam, aim, target, halfw, math.radians(lib.lerp(-3, 5, lib.ease(t, 13.5, 18.8))), t)
    return update
