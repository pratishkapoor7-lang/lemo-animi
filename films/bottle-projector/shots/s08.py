"""s08 (35.10-41.80): lights off, aim at the white wall, slide the phone (cutaway), snap into focus, push in."""
import math
from mathutils import Vector
import darkroom, lib, props

H, T = props.BOX_H, props.BOX_T
Y_FOCUS = 0.3
# (time, phone y): the slide, ending slightly out of focus, then the snap into place on "snaps"
SLIDE = [(37.55, 1.2), (38.05, -0.75), (38.65, 1.6), (39.1, -0.2), (39.36, 0.72), (39.44, 0.72), (39.56, Y_FOCUS)]


def track(keys, t):
    if t <= keys[0][0]: return keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if a <= t <= b: return va + (vb - va) * lib.ease(t, a, b)
    return keys[-1][1]


def build():
    room = darkroom.build()
    amber = lib.PALETTE['accent']
    am = lib.emission('accent_line', amber, 2.2)
    W, L = props.BOX_W / 2, props.BOX_L / 2
    z = H + 0.03
    outline = [lib.tube('rim', [(-W, -L, z), (W, -L, z), (W, L, z), (-W, L, z), (-W, -L, z)], 0.035, am)]
    for x in (-W, W):
        for y in (-L, L):
            outline.append(lib.tube('corner', [(x, y, z), (x, y, 0.03)], 0.018, am))

    ph = props.phone(glow=2.2)
    edge_m = lib.emission('accent_phone', amber, 1.6)
    hw, hh, d = props.PH_W / 2 + 0.01, props.PH_H / 2 + 0.01, props.PH_T / 2
    for y in (-d, d):
        lib.tube('pedge', [(-hw, y, -hh), (hw, y, -hh), (hw, y, hh), (-hw, y, hh)], 0.022, edge_m, parent=ph['root'], cyclic=True)
    glass = lib.mat('lensdot', (0.02, 0.03, 0.06), 0.08, 0.8)
    ring = lib.mat('lensring', (0.55, 0.57, 0.62), 0.25, 1.0)
    for r, m, yy in ((0.14, ring, d + 0.012), (0.09, glass, d + 0.02)):
        o = lib.lathe('camdot', [(0.001, 0), (r, 0)], m, 32, (-0.75, yy, 0.25), ph['root']); o.rotation_euler = (-math.pi / 2, 0, 0)
    back = lib.mat('phoneback', (0.55, 0.58, 0.66), 0.38, 0.5, emit=(0.3, 0.36, 0.55), emit_strength=0.35)
    lib.box('pback', (props.PH_W - 0.16, 0.008, props.PH_H - 0.14), (0, d + 0.002, 0), back, 0, ph['root'])

    arrows = []
    for s in (-1, 1):
        m = lib.emission(f'arrow{s}', amber, 2.0)
        a = lib.arrow(f'arr{s}', m, 1.1)
        a.rotation_euler = (math.pi / 2, 0, s * math.pi / 2); a.scale = (1.25,) * 3
        arrows.append((s, a, m))

    inside = lib.area((0.6, -0.4, 4.2), 0, 1.2, (0.8, 0.86, 1.0), (0, 0.4, 0.5))
    screenlight = lib.area((0, 0, 1.0), 0, 1.6, (1.0, 0.55, 0.62), (0, -2, 0.2))
    screenlight.data.shape = 'RECTANGLE'; screenlight.data.size_y = 0.8
    inside.visible_camera = screenlight.visible_camera = False
    liner = lib.bsdf(room.bx['liners']['floor'].data.materials[0])

    camA = (Vector((3.2, 15.0, 6.4)), Vector((0.0, -1.0, 1.5)))
    camB_pos = Vector((4.5, 16.6, 7.4))
    camB = (camB_pos, darkroom.centred_aim(camB_pos, 18, 1.6, 0.15))
    camC = (Vector((1.3, 7.7, 8.9)), Vector((0.3, -2.45, 2.1)))
    pos1 = Vector((1.7, 13.3, 5.7))
    camD1 = (pos1, darkroom.centred_aim(pos1, 18, 2.55, 0.05))

    def update(t):
        # lights: one hard click with a two-frame stutter
        lit = 1.0 if t < 35.46 else 0.25 if t < 35.54 else 0.7 if t < 35.62 else 0.0
        on = 0.0 if t < 35.62 else 1.0
        yaw = math.radians(118) * (1 - lib.ease(t, 36.1, 37.2))
        appear = lib.ease(t, 36.35, 36.85)
        py = track(SLIDE, t)
        blur = min(3.6, abs(py - Y_FOCUS) * 3.0)
        snap = math.exp(-((t - 39.62) / 0.1) ** 2)            # tiny brightness pop when it locks

        # camera
        a = lib.ease(t, 36.1, 37.25); b = lib.ease(t, 37.3, 37.85); c = lib.ease(t, 39.2, 39.75)
        cam = camA[0].lerp(camB[0], a); aim = camA[1].lerp(camB[1], a); lens = 45.0
        cam = cam.lerp(camC[0], b); aim = aim.lerp(camC[1], b); lens = lib.lerp(lens, 31.0, b)
        cam = cam.lerp(camB[0], c); aim = aim.lerp(camB[1], c); lens = lib.lerp(lens, 45.0, c)
        x = lib.clamp((t - 39.6) / 2.2); k = x * x * (3 - 2 * x) * 0.6 + (1 - (1 - x) ** 2) * 0.4
        cam = cam.lerp(camD1[0], k); aim = aim.lerp(camD1[1], k)
        cam = cam + darkroom.drift(t, 0.7)

        focus = Vector((0, -7.5, 3.5)).lerp(Vector((0, -0.5, 1.2)), max(1 - a, b * (1 - c)))
        room.apply(t, cam, aim, lens=lens, focus=focus, yaw=yaw, pic=appear * (1 + 0.18 * snap), blur=blur,
                   beam=appear * (1 - 0.6 * b * (1 - c)), lit=lit, on=on, fstop=1.4,
                   amb=1.0 if t < 35.62 else 0.3 + 0.7 * lib.ease(t, 36.1, 36.9))

        # cutaway
        inside_view = 37.35 <= t < 39.62
        cut = 37.6 <= t < 39.35                                 # lid and near wall gone: see-through view
        room.bx['set_lid'](lib.ease(t, 37.35, 37.62) * (1 - lib.ease(t, 39.33, 39.62)))
        draw = lib.ease(t, 37.45, 37.85) * (1 - lib.ease(t, 39.22, 39.48))
        for i, o in enumerate(outline):
            o.hide_render = o.hide_viewport = draw <= 0.001
            o.data.bevel_factor_end = draw
        for h in room.bx['flaps'].values(): lib.visible(h, not cut)
        for part in (room.bx['walls']['back'], room.bx['liners']['back']): lib.visible(part, not cut)
        if 37.36 <= t < 39.62:
            room.seam.hide_render = room.seam.hide_viewport = True
        lib.visible(ph['root'], inside_view)
        ph['root'].location = (0, py, T + props.PH_H / 2 + 0.03)
        liner.inputs['Base Color'].default_value = (*((0.09, 0.075, 0.085) if inside_view else (0.004, 0.004, 0.005)), 1)
        for l in (inside, screenlight): l.hide_render = l.hide_viewport = not inside_view
        inside.data.energy = 55 * draw
        screenlight.location = (0, py - 0.25, T + props.PH_H / 2)
        screenlight.rotation_euler = Vector((0, -1, -0.35)).to_track_quat('-Z', 'Y').to_euler()
        screenlight.data.energy = 55 * draw

        vel = track(SLIDE, t + 0.04) - track(SLIDE, t - 0.04)
        av = lib.ease(t, 37.6, 37.9) * (1 - lib.ease(t, 39.3, 39.45))
        for s, o, m in arrows:
            o.hide_render = o.hide_viewport = av <= 0.01
            live = lib.clamp(s * vel / 0.12)
            # lib.arrow tip is the origin: tip sits ahead of the phone in direction s
            o.location = (1.95, py + s * (1.55 + 0.15 * live), H + 0.3)
            o.scale = ((1.3 + 0.2 * live) * av, av, (1.7 + 0.35 * live) * av)
            lib.bsdf(m).inputs['Emission Strength'].default_value = 0.9 + 1.7 * live
    return update
