"""s08 (40-43): the phone lies back up on the bench; a soft cloth swipes the water drop off the main lens,
lifts away, and a small clean glint flashes on the glass."""
import math
import numpy as np
import bpy
from mathutils import Vector, Matrix
import lib, props

N = 46                       # cloth grid
SIZE = 1.15
PHONE_Z = props.PT / 2
LENS = Vector((0.0, 0.0, PHONE_Z + props.LENS_TOP))
# (time, x, y, height) of the cloth centre relative to the lens: in from the right, two swipes, off
KEYS = [(40.0, 1.75, -0.35, 0.55), (40.3, 1.35, -0.28, 0.42), (40.75, 0.02, 0.02, 0.03), (41.05, -0.48, 0.1, 0.02),
        (41.4, 0.3, -0.06, 0.02), (41.7, -0.3, 0.02, 0.05), (42.1, 1.25, -0.5, 0.55), (42.45, 2.3, -0.8, 0.9), (43.0, 2.4, -0.85, 0.9)]


def track(t):
    if t <= KEYS[0][0]: return Vector(KEYS[0][1:])
    for i in range(len(KEYS) - 1):
        a, b = KEYS[i], KEYS[i + 1]
        if a[0] <= t <= b[0]:
            return Vector(a[1:]).lerp(Vector(b[1:]), lib.ease(t, a[0], b[0]))
    return Vector(KEYS[-1][1:])


def star(name, r, m):
    pts = []
    for i in range(8):
        a = i * math.pi / 4; q = r if i % 2 == 0 else r * 0.11
        pts.append((q * math.cos(a), q * math.sin(a), 0))
    return lib.mesh_obj(name, pts, [tuple(range(8))], m, False)


def build():
    lib.workshop(); lib.world(); lib.studio_lights()
    ph = props.phone(); ph['root'].location = (-props.LENS_XY[0], -props.LENS_XY[1], PHONE_Z)
    d = props.drop(); d.location = LENS - Vector((0, 0, 0.012))
    spark = lib.area((-1.2, 0.6, 1.6), 14, 0.25, (1.0, 0.95, 0.88), tuple(LENS))       # catch-light for the drop
    spark.visible_camera = False
    g = props.glass_of_water(); g.location = (-1.75, 1.6, 0)

    cm = lib.noisy('cloth', (0.55, 0.16, 0.025), (0.85, 0.34, 0.06), scale=(9, 9, 9), noise=9, rough=0.95, bump=0.5)
    lib.bsdf(cm).inputs['Sheen Weight'].default_value = 0.5
    u = np.linspace(-1, 1, N + 1)
    U, V = np.meshgrid(u, u)
    faces = [(j*(N+1)+i, j*(N+1)+i+1, (j+1)*(N+1)+i+1, (j+1)*(N+1)+i) for j in range(N) for i in range(N)]
    cloth = lib.mesh_obj('cloth', np.stack([U, V, U * 0], -1).reshape(-1, 3).tolist(), faces, cm, True)
    th = cloth.modifiers.new('solid', 'SOLIDIFY'); th.thickness = 0.022; th.offset = 1

    R = np.hypot(U, V); A = np.arctan2(V, U)

    def shape(t):
        c = track(t)
        vel = track(t + 0.05) - track(t - 0.05)
        # square of fabric, gathered into folds toward the middle where it is being held
        gather = 1 - 0.1 * R + 0.06 * np.sin(5 * A + 1.0) * R
        x = c[0] + U * SIZE / 2 * gather - np.clip(vel[0], -0.6, 0.6) * R * R * 0.22      # edges trail behind
        y = c[1] + V * SIZE / 2 * gather - np.clip(vel[1], -0.6, 0.6) * R * R * 0.22
        folds = (0.07 * np.sin(5 * A + 2.2 * R) * np.clip(R, 0, 1) + 0.025 * np.sin(11 * U + 4 * V))
        pinch = 0.12 * np.exp(-(R / 0.38) ** 2)
        # rest height: over the lens/camera bump near it, on the back glass elsewhere, on the bench off the phone
        bench = np.where((np.abs(x - props.LENS_XY[0] * -1) < props.PW / 2) & (np.abs(y + props.LENS_XY[1]) < props.PH / 2),
                         PHONE_Z * 2 + 0.01, 0.02)
        # ride up over the whole camera bump (both lens rings)
        lens = (LENS.z + 0.012 - bench) * np.exp(-((x / 0.46) ** 6 + ((y + 0.22) / 0.62) ** 6))
        z = bench + lens + c[2] + pinch + np.abs(folds) * (0.4 + 0.6 * np.clip(R, 0, 1))
        cloth.data.vertices.foreach_set('co', np.stack([x, y, z], -1).astype(np.float32).ravel())
        cloth.data.update()

    glow = lib.emission('glint', (1.0, 0.97, 0.9), 6.0)
    s1 = star('glint', 0.3, glow); s2 = star('glint2', 0.14, glow)
    cam, aim = lib.camera((0, -3, 4), (0, 0, 0), 70, fstop=0.3)

    def update(t):
        shape(t)
        # the cloth takes the drop: gone while covered
        wiped = lib.ease(t, 40.68, 40.86)
        d.scale = (1 - wiped, 1 - wiped, 1 - wiped)
        d.hide_render = d.hide_viewport = wiped >= 0.999
        push = lib.ease(t, 40.0, 43.0)
        aim.location = (lib.lerp(0.28, 0.18, push), lib.lerp(-0.45, -0.3, push), 0.2)
        offset = Vector((0.45, -4.2, 4.85)).lerp(Vector((0.1, -3.7, 4.35)), push)
        cam.location = Vector(aim.location) + offset
        cam.data.dof.focus_object = None
        cam.data.dof.focus_distance = (LENS - Vector(cam.location)).length
        # glint: grows, turns a little, fades
        k = math.exp(-((t - 42.45) / 0.16) ** 2)
        k2 = math.exp(-((t - 42.68) / 0.1) ** 2)
        view = (Vector(cam.location) - LENS).normalized()
        q = view.to_track_quat('Z', 'Y').to_euler()
        for o, amp, off, spin in ((s1, k, Vector((-0.07, 0.04, 0)), 0.1 + (t - 42.45) * 1.4), (s2, k2, Vector((0.1, -0.07, 0)), 0.6)):
            o.hide_render = o.hide_viewport = amp < 0.03
            o.location = LENS + off + view * 0.12
            o.rotation_euler = (q.to_matrix() @ Matrix.Rotation(spin, 3, 'Z')).to_euler()
            o.scale = (amp, amp, amp)
    return update
