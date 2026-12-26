# Shot brief: water-drop phone microscope (vertical 9:16, 24 fps, Blender 5.3 via pip `bpy`, Cycles, 4 CPU cores)

Read lib.py, props.py, timeline.py, check.py. The sister film ../bottle-projector/ is finished-quality reference
for look and code style (its shots/ and renders/stills/). `python` = /tmp/claude-0/s/126536941251/scratchpad/bvenv/bin/python

## Job
One file per shot: shots/sNN.py with `build()` creating the scene once and returning `update(t)`, t = ABSOLUTE
seconds (timeline.SHOTS). update(t) is a pure function of t: set every animated property each call, no keyframes.

## DO NOT RENDER
The user asked for no rendering of this film yet; the other film is rendering on these cores. Never call
bpy.ops.render, render.py, render_all.sh or any Eevee/viewport render. Verify only with
`python check.py sNN t1 t2 ...` (runs every frame's update, prints screen positions of objects). Use it to make
sure the action is on screen, centred, large enough, and not clipped. PIL-generated textures are fine (that
is not a scene render) and you may look at those images.

## Rules
- Use lib.workshop()/lib.studio_lights()/props.* so shots match. Don't edit lib.py, props.py, timeline.py,
  check.py or another agent's files. Never touch ../bottle-projector/.
- No on-screen words or captions (added later). Keep 68%-82% of frame height free of small critical detail.
  Main action within the middle 80% of width. Guide graphics use lib.PALETTE['accent'] emission.
- Camera always drifts gently; eased motion; one clear action per beat; action large in frame.
- Cheap to render: target 15 s/frame at 540x960. No volumetrics.
- Hands are not modelled: objects move by themselves.
- Report: files, what each shot shows, what you could not verify without rendering. Short.
