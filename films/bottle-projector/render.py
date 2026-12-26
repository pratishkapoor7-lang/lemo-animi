"""python render.py SHOT [--still T ...] [--half] [--samples N]
Each shots/SHOT.py defines build() -> update(t), t = absolute seconds. Full runs are resumable."""
import sys, os, time, importlib, argparse
ROOT = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [ROOT, os.path.join(ROOT, 'shots')]
import bpy, lib, timeline
ap = argparse.ArgumentParser(); ap.add_argument('shot'); ap.add_argument('--still', type=float, nargs='*'); ap.add_argument('--half', action='store_true'); ap.add_argument('--samples', type=int, default=16)
a = ap.parse_args()
lib.reset()
lib.setup_render(a.samples, (270, 480) if a.half else (540, 960))
update = importlib.import_module(a.shot).build()
sc = bpy.context.scene
def render(t, path):
    update(t); bpy.context.view_layer.update()
    sc.render.filepath = path; t0 = time.time(); bpy.ops.render.render(write_still=True)
    print(f"RENDERED {path} {time.time()-t0:.1f}s", flush=True)
if a.still is not None:
    for t in a.still: render(t, f"{ROOT}/renders/stills/{a.shot}_{t:.2f}.png")
else:
    for f in timeline.frames(a.shot):
        p = f"{ROOT}/renders/frames/{f:05d}.png"
        if not os.path.exists(p):
            render(f / timeline.FPS, p + ".tmp.png"); os.replace(p + ".tmp.png", p)
