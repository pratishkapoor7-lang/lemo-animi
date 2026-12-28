"""Physics of the piston box -> renders/sim.npz. Measured from the reference: no gravity, pistons every 1.1 s,
and a ball splits only when it is squeezed as the pistons shut: it leaves the top or bottom as three."""
import os, sys
import numpy as np
from scipy.spatial import cKDTree
from common import *
sys.path.insert(0, '../shared'); from asmr import strongest
rng = np.random.default_rng(5)
SUB = 14; dt = 1 / (FPS * SUB)
COOL = float(os.environ.get('COOL', 0.5))          # after splitting, a ball needs this long before a squeeze splits it again
E_BALL, E_RING, E_PISTON = 0.92, 1.0, 0.1
pos = np.array([[-90.0, 12.0]]); vel = np.array([[80.0, 4.0]]); col = np.array([-1]); born = np.array([6.4 - COOL])
P, V, C, counts, spawns, events = [], [], [], [], [], []
burst = False; prev_g = half_gap(0)
for f in range(N):
    t = f / FPS
    if t >= RESET:
        k = DUR - t
        P.append(np.array([[-90.0 - 80 * k, 12.0 - 4 * k]])); V.append(np.array([[80.0, 4.0]])); C.append(np.array([-1])); counts.append(1); continue
    if t >= BURST and not burst:                   # the ring breaks: the stored pressure throws the balls outward
        burst = True; vel += pos / (np.linalg.norm(pos, axis=1, keepdims=True) + 1e-6) * 420; events.append((t, 5, 1000, 0)); events.append((45.0, 6, BURST - 45.0, 0))
    r = radius(len(pos))
    for s in range(SUB):
        ts = t + s * dt; n = len(pos)
        sp = np.sqrt((vel * vel).sum(1)); vel[sp > 300] *= 1 - 1.2 * dt            # air drag on fast balls
        pos += vel * dt
        if not burst and n > 1:
            p = cKDTree(pos).query_pairs(2 * r, output_type='ndarray')
            if len(p):
                i, j = p[:, 0], p[:, 1]; d = pos[j] - pos[i]; L = np.sqrt((d * d).sum(1)) + 1e-9; u = d / L[:, None]
                touching = np.bincount(i, minlength=n) + np.bincount(j, minlength=n)
                w = (1.0 / np.maximum(1.0, 0.5 * np.maximum(touching[i], touching[j])))[:, None]
                approach = -((vel[j] - vel[i]) * u).sum(1)
                imp = u * ((1 + E_BALL) / 2 * np.maximum(approach, 0))[:, None] * w                    # equal and opposite
                push = u * (0.45 * (2 * r - L))[:, None] * w
                for k in (0, 1):
                    vel[:, k] += np.bincount(j, imp[:, k], n) - np.bincount(i, imp[:, k], n)
                    pos[:, k] += np.bincount(j, push[:, k], n) - np.bincount(i, push[:, k], n)
                loud = approach > 120
                if loud.any(): strongest(events, ts, 0, approach[loud], pos[i[loud], 0], 1)
        g = half_gap(ts); gv = (half_gap(ts + dt) - g) / dt
        for side in (-1, 1):
            x = pos[:, 0] * side
            hit = (x > g - r) & (x < g + PW + r) & (np.abs(pos[:, 1]) < PH / 2 + r)
            if not hit.any(): continue
            idx = np.where(hit)[0]; xi = x[idx]; yi = pos[idx, 1]
            pin, pout, py = xi - (g - r), (g + PW + r) - xi, PH / 2 + r - np.abs(yi)
            inner = (pin <= pout) & ((pin <= py) | (g < 3 * r)); outer = (pout < pin) & (pout <= py)
            for faces, face_x, sign in ((idx[inner], max(g - r, 0.0), -1), (idx[outer], g + PW + r, 1)):
                if not len(faces): continue
                vx = vel[faces, 0] * side; into = (gv - vx) * sign > 0
                vel[faces[into], 0] = side * (gv + E_PISTON * (gv - vx[into]))
                pos[faces, 0] = side * face_x
                loud = faces[into][np.abs(gv - vx[into]) > 250]
                if len(loud): strongest(events, ts, 2, np.full(len(loud), min(abs(gv), 900.0)), pos[loud, 0], 1)
            c = idx[~inner & ~outer]
            if len(c):
                sy = np.sign(pos[c, 1] + 1e-9); pos[c, 1] = sy * (PH / 2 + r); vel[c, 1] = sy * np.abs(vel[c, 1])
        if prev_g > r >= g and not burst:          # the faces shut: whatever is between them is squeezed out
            events.append((ts, 4, 700, 0.0))
            m = np.where((np.abs(pos[:, 0]) < g + 2.5 * r) & (np.abs(pos[:, 1]) < PH / 2))[0]
            if len(m):
                sy = np.where(np.abs(pos[m, 1]) > 4, np.sign(pos[m, 1]), rng.choice([-1.0, 1.0], len(m)))
                vel[m, 1] = sy * rng.uniform(420, 620, len(m)); vel[m, 0] = rng.normal(0, 70, len(m))
                can = ts - born[m] >= COOL
                par = m[can][:max(0, (LIMIT - 1 - len(pos)) // 2)]
                if len(par):
                    up = sy[can][:len(par)]; born[par] = ts
                    new_col = rng.integers(0, len(PALETTE), len(par))
                    vel[par, 1] = up * 480
                    for speed in (720, 870):
                        nv = np.stack([rng.normal(0, 110, len(par)), up * speed], 1)
                        pos = np.vstack([pos, pos[par] + np.stack([np.zeros(len(par)), up * (2 * r if speed == 720 else 4 * r)], 1)])
                        vel = np.vstack([vel, nv]); col = np.concatenate([col, new_col]); born = np.concatenate([born, np.full(len(par), ts)])
                    spawns.append((ts, len(pos)))
                    strongest(events, ts, 3, np.full(len(par), 650.0), pos[par, 0], 5)
        prev_g = g
        if not burst:
            d = np.sqrt((pos * pos).sum(1)); out = d > R - r - 2
            if out.any():
                u = pos[out] / d[out, None]; pos[out] = u * (R - r - 2)
                vn = (vel[out] * u).sum(1)
                vel[out] -= u * ((1 + E_RING) * np.maximum(vn, 0))[:, None]
                loud = vn > 70
                if loud.any(): strongest(events, ts, 1, vn[loud], pos[out, 0][loud], 1)
    P.append(pos.copy()); V.append(vel.copy()); C.append(col.copy()); counts.append(min(len(pos), LIMIT))
    if f % 300 == 0: print(f'frame {f}/{N} balls {len(pos)}', flush=True)
off = np.cumsum([0] + [len(p) for p in P])
np.savez_compressed(os.environ.get("OUT", "renders/sim.npz"), off=off, pos=np.vstack(P).astype(np.float32), vel=np.vstack(V).astype(np.float32),
                    col=np.concatenate(C).astype(np.int8), counts=np.array(counts), spawns=np.array(spawns), events=np.array(events))
print('counts', COOL, [(t, counts[int(t * FPS)]) for t in (3, 7, 12, 18, 25, 35, 45, 55, 59)])
