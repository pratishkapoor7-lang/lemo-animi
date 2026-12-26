"""s09 (41.80-46.00): finale. Pull back from the picture to a wide hero: projector running, bottle beside it."""
import bpy
from mathutils import Vector
import darkroom, lib, props


def build():
    room = darkroom.build()
    b = props.bottle(); b.location = (2.85, -0.5, 0); b.scale = (0.72,) * 3
    rim = lib.mat('holerim', (0.55, 0.7, 0.82), 0.2)   # same cut holes as s02
    for i in range(2): lib.tube(f'hole{i}', props.circle_points(i, 120), 0.012, rim, parent=b)
    rim = lib.area((5.5, -4.5, 4.5), 260, 1.0, (0.55, 0.72, 1.0), (2.85, -0.5, 2.0))
    warm = lib.area((0.2, -4.0, 3.0), 90, 1.2, (1.0, 0.55, 0.45), (2.85, -0.5, 1.8))
    front = lib.area((7.0, 6.0, 5.5), 120, 2.5, (1.0, 0.8, 0.62), (1.5, 0, 1.0))
    for l in (rim, warm, front): l.visible_camera = False
    front.visible_glossy = False; warm.visible_glossy = False
    # the bottle's rim light touches only the bottle (no hard square mirrored in the table)
    only = bpy.data.collections.new('rim_receivers')
    for o in b.children_recursive: only.objects.link(o)
    rim.light_linking.receiver_collection = only

    def update(t):
        # pull back, arriving by 44.5, then the last 1.5 s almost still
        x = lib.clamp((t - 41.8) / 2.8)
        k = 1 - (1 - x) ** 2.4
        hold = lib.clamp((t - 44.5) / 1.5)
        cam = Vector((2.0, 14.2, 5.9)).lerp(Vector((4.4, 17.6, 7.4)), k) + Vector((0.08, 0.14, 0.03)) * hold
        cam += darkroom.drift(t, 0.5 * (1 - 0.7 * lib.ease(t, 44.0, 44.8)))
        aim = darkroom.centred_aim(cam, 18, lib.lerp(2.35, 1.65, k), 0.05)
        room.apply(t, cam, aim, lens=45, focus=(1.0, -5.0, 3.0), yaw=0.0, pic=1.0, blur=0.0, beam=1.0, lit=0.0,
                   fstop=1.6)
    return update
