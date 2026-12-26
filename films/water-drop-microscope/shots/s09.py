"""s09 (43-46): call to action. Warm hero arrangement of phone (showing the leaf it just magnified), glass,
toothpick, leaf and coin; gentle pull-back that settles, nearly still in the last second. The lower-middle
of the frame is bare bench for the follow line."""
import math
from mathutils import Vector
import lib, props, macro


def build():
    lib.workshop(); lib.world(); lib.studio_lights()
    leafpic, _ = macro.leaf_maps()
    ph = props.phone(screen_image=leafpic, glow=0.9)
    ph['root'].location = (-0.22, 0.25, props.PT / 2 + 0.01)
    ph['root'].rotation_euler = (0, math.pi, math.radians(-16))          # flipped: screen up
    g = props.glass_of_water(); g.location = (1.2, 1.75, 0)
    l = props.leaf(length=2.3); l.location = (-1.45, 1.05, 0); l.rotation_euler.z = math.radians(32)
    c = props.coin(r=0.55); c.location = (1.28, -0.05, 0)
    tp = props.toothpick(); tp.location = (0.72, -0.85, 0.05); tp.rotation_euler = (math.radians(90), 0, math.radians(-72))
    warm = lib.area((-2.8, -0.5, 2.8), 120, 1.5, (1.0, 0.66, 0.36), (0, 0.4, 0))
    back = lib.area((2.8, 3.2, 3.0), 160, 1.0, (1.0, 0.78, 0.5), (0.8, 1.0, 0.5))
    warm.visible_camera = back.visible_camera = False
    cam, aim = lib.camera((0, -10, 7), (0, 0, 0), 62, fstop=0.4)
    cam.data.dof.focus_object = None

    def update(t):
        x = lib.clamp((t - 43.0) / 2.0)                 # arrives at 45.0
        k = 1 - (1 - x) ** 2.4
        hold = lib.clamp(t - 45.0)
        aim.location = (lib.lerp(-0.05, 0.0, k), lib.lerp(-0.35, -0.75, k), 0.2)
        dist = lib.lerp(11.6, 14.3, k) + 0.08 * hold
        el = math.radians(lib.lerp(38, 34, k))
        yaw = math.radians(lib.lerp(-6, 0, k)) + 0.004 * hold
        cam.location = Vector(aim.location) + Vector((math.sin(yaw) * math.cos(el), -math.cos(yaw) * math.cos(el), math.sin(el))) * dist
        cam.data.dof.focus_distance = (Vector((0, 0.5, 0.3)) - Vector(cam.location)).length
    return update
