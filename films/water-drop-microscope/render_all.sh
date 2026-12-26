#!/bin/sh
# Resumable: re-run until it prints ALL DONE. PY must have bpy 5.x, numpy, pillow.
cd "$(dirname "$0")"; PY=${PY:-python}
for s in s01 s02 s03 s04 s05 s06 s07 s08 s09; do "$PY" render.py $s > renders/$s.log 2>&1 || { echo FAIL $s; tail -30 renders/$s.log; exit 1; }; echo done $s; done
"$PY" post.py && echo ALL DONE
