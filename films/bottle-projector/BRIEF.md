# Shot brief: DIY bottle-lens phone projector (vertical 9:16, 24 fps, Blender 5.3 via pip `bpy`, Cycles on 4 CPU cores)

Remake of a DIY tutorial, meant to look clearly better: warm cinematic workshop, smooth eased motion, a camera
that always drifts a little, one clear action per beat, the action large and centred in frame.

Read first: lib.py, props.py, timeline.py, render.py. Look at renders/stills/_props_0.00.png for the established look.
`python` = /tmp/claude-0/s/126536941251/scratchpad/bvenv/bin/python

## Your job
One file per shot: shots/sNN.py with `build()` that creates the scene once and returns `update(t)`, where t is
ABSOLUTE seconds (see timeline.SHOTS; word timings are there, hit them). update(t) must be a pure function of t
(frames may render in any order or resume): set every animated property every call. No keyframes.

## Rules
- Use lib.workshop()/lib.studio_lights()/props.* so shots match. Do NOT edit lib.py, props.py, timeline.py, render.py,
  or another agent's files. Need a variant? Write it in your own shot file.
- No on-screen words or captions (added in post). Keep the band from 68% to 82% of frame height free of small
  critical detail: captions sit there. Keep the main action within the middle 80% of the width.
- Guide graphics (arrows, rays, outlines) use lib.PALETTE['accent'] emission.
- Render cost matters: at most ~15 s per full-res frame. Avoid volumetrics unless cheap, don't raise samples.
- Test ONLY with stills: `python render.py s02 --half --still 3.0 5.5 7.8`. View them with Read and fix what you
  see (framing, clipping, intersections, object floating, too dark). Finish with 2-3 full-res stills per shot.
  Never run the full frame render; the lead does that. Never kill processes you did not start.
- Report: files written, what each shot shows, any known weakness. Keep it short.

## Story continuity
Hands are not modelled: tools (marker, knife, glue bottle, syringe, brush) move by themselves, and parts float into place.
