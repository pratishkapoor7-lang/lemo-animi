"""s01 (0.00-2.30) hook: the finished projector already throwing a big picture; confident push-in."""
from mathutils import Vector
import darkroom, lib

def build():
    room = darkroom.build()
    def update(t):
        x = lib.clamp(t / 2.3)
        k = 1 - (1 - x) ** 1.8            # fast off the mark, settling
        cam = Vector((4.0, 16.2, 7.6)).lerp(Vector((2.0, 14.4, 6.8)), k) + darkroom.drift(t, 0.6)
        aim = darkroom.centred_aim(cam, 18, lib.lerp(1.3, 1.2, k), 0.15)
        room.apply(t, cam, aim, lens=45, focus=(0, -7.5, 3.5), yaw=0.0, pic=1.0, blur=0.0, beam=1.0, lit=0.0)
    return update
