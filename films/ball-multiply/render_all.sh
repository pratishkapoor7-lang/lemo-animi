#!/bin/sh
# Resumable. PY must have bpy 5.x, numpy, scipy, pillow.
cd "$(dirname "$0")"; PY=${PY:-python}
[ -f renders/sim.npz ] || "$PY" sim.py || exit 1
"$PY" render.py > renders/render.log 2>&1 || { echo FAIL render; tail -30 renders/render.log; exit 1; }
while [ ! -f post.py ]; do sleep 20; done
"$PY" post.py && echo ALL DONE
