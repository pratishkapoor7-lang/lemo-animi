"""NO RENDERING. python check.py sNN [t ...]  Builds the shot, runs update() over every frame, and at the
given times prints where objects land in frame (x 0=left..1=right, y 0=top..1=bottom)."""
import sys, os, importlib
ROOT = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [ROOT, os.path.join(ROOT, 'shots')]
import bpy, lib, timeline
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
shot = sys.argv[1]; lib.reset(); lib.setup_render()
update = importlib.import_module(shot).build(); sc = bpy.context.scene
for f in timeline.frames(shot): update(f / timeline.FPS)
skip = ('h', 'bk', 'band', 'leaf', 'shaft', 'handle', 'tick', 'bell', 'shelf', 'roll', 'dot', 'rib', 'v')
for t in map(float, sys.argv[2:]):
    update(t); bpy.context.view_layer.update(); print(f'--- t={t}  camera {tuple(round(v,2) for v in sc.camera.matrix_world.translation)}')
    for o in sc.collection.objects:
        if o.type not in ('MESH', 'CURVE', 'FONT') or o.hide_render or o.name.split('.')[0] in skip: continue
        pts = [world_to_camera_view(sc, sc.camera, o.matrix_world @ Vector(c)) for c in o.bound_box]
        xs = [p.x for p in pts]; ys = [1 - p.y for p in pts]
        if min(p.z for p in pts) > 0 and max(xs) > 0 and min(xs) < 1 and max(ys) > 0 and min(ys) < 1:
            print(f'{o.name:14s} x {min(xs):.2f}..{max(xs):.2f}  y {min(ys):.2f}..{max(ys):.2f}')
print('OK')
