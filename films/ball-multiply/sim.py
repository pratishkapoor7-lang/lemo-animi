"""Ball physics -> renders/sim.npz (positions, velocities, colour index, count per frame). Deterministic."""
import numpy as np
from scipy.spatial import cKDTree
from common import *
rng = np.random.default_rng(5)
SUB = 8; dt = 1 / (FPS * SUB); G = 560.0
pos = np.array([[-6.0, 215.0]]); vel = np.array([[25.0, 0.0]]); col = np.array([-1])
P, V, C, counts = [], [], [], []
spawns = []                                   # (time, count) for the soundtrack
burst = False
for f in range(N):
    t = f / FPS
    if t >= RESET:                             # loop back to the opening state
        k = max(0.0, (DUR - t))
        P.append(np.array([[-6.0 - 25 * k, 215 - 0.5 * G * k * k]])); V.append(np.array([[25.0, G * k]])); C.append(np.array([-1])); counts.append(1); continue
    if t >= BURST and not burst:
        burst = True
        d = pos / (np.linalg.norm(pos, axis=1, keepdims=True) + 1e-6)
        vel = d * rng.uniform(250, 900, (len(pos), 1)) + rng.normal(0, 90, pos.shape)
    n = len(pos); need = (target(t) - n) if not burst else 0
    if need > 0:                               # balls split: children start beside a parent and fly off at an angle
        edge = np.linalg.norm(pos, axis=1)
        w = 1 + 6 * (edge > R - 30); w = w / w.sum()
        par = rng.choice(n, need, p=w)
        a = rng.uniform(-1.1, 1.1, need); ca, sa = np.cos(a), np.sin(a)
        pv = vel[par]
        nv = np.stack([ca * pv[:, 0] - sa * pv[:, 1], sa * pv[:, 0] + ca * pv[:, 1]], 1) + rng.normal(0, 60, (need, 2))
        pos = np.vstack([pos, pos[par] + rng.normal(0, 3.0, (need, 2))]); vel = np.vstack([vel, nv])
        col = np.concatenate([col, rng.integers(0, len(PALETTE), need)])
        spawns.append((t, len(pos)))
    n = len(pos); r = radius(n)
    for s in range(SUB):
        ts = t + s * dt
        if not burst: vel[:, 1] -= G / (1 + n / 90) * dt          # crowds feel less gravity, so they fill the ring
        pos += vel * dt
        if not burst and n > 1:
            pairs = cKDTree(pos).query_pairs(2 * r, output_type='ndarray')
            if len(pairs):
                i, j = pairs[:, 0], pairs[:, 1]
                d = pos[j] - pos[i]; L = np.linalg.norm(d, axis=1) + 1e-9; u = d / L[:, None]
                push = (u * ((2 * r - L) * 0.4)[:, None])
                rel = np.einsum('ij,ij->i', vel[j] - vel[i], u)
                imp = u * (np.where(rel < 0, rel, 0) * 0.94)[:, None]
                for k in (0, 1):
                    pos[:, k] += np.bincount(j, push[:, k], n) - np.bincount(i, push[:, k], n)
                    vel[:, k] += np.bincount(i, imp[:, k], n) - np.bincount(j, imp[:, k], n)
        # pistons: two moving slabs
        g = half_gap(ts); gv = (half_gap(ts + dt) - g) / dt
        for side in (-1, 1):
            x = pos[:, 0] * side                                  # mirrored so the slab spans [g, g+PW]
            hit = (x > g - r) & (x < g + PW + r) & (np.abs(pos[:, 1]) < PH / 2 + r)
            if hit.any():
                idx = np.where(hit)[0]; xi = x[idx]; yi = pos[idx, 1]
                pin, pout, py = xi - (g - r), (g + PW + r) - xi, PH / 2 + r - np.abs(yi)
                inner = (pin <= pout) & ((pin <= py) | (g < 3 * r))
                outer = (pout < pin) & (pout <= py)
                a = idx[inner]; pos[a, 0] = side * max(g - r, 0.0); vel[a, 0] = side * np.minimum(vel[a, 0] * side, gv) * 0.9
                b = idx[outer]; pos[b, 0] = side * (g + PW + r); vel[b, 0] = side * np.maximum(vel[b, 0] * side, gv)
                c = idx[~inner & ~outer]; sy = np.sign(pos[c, 1] + 1e-9); pos[c, 1] = sy * (PH / 2 + r); vel[c, 1] = sy * np.abs(vel[c, 1]) * 0.9
        if g < 26 and gv < 0:                     # squeeze: what is between the faces jets out above and below
            m = (np.abs(pos[:, 0]) < g + 2) & (np.abs(pos[:, 1]) < PH / 2)
            vel[m, 1] += np.sign(pos[m, 1] + 1e-9) * 9000 * dt
        if not burst:
            d = np.linalg.norm(pos, axis=1); out = d > R - r - 2
            if out.any():
                u = pos[out] / d[out, None]; pos[out] = u * (R - r - 2)
                vn = np.einsum('ij,ij->i', vel[out], u); vel[out] -= u * (np.where(vn > 0, 1.97 * vn, 0))[:, None]
        sp = np.linalg.norm(vel, axis=1); fast = sp > 1100
        vel[fast] *= (1100 / sp[fast])[:, None]
    if n > 6 and not burst:                     # keep the crowd lively: slow balls get a kick
        sp = np.linalg.norm(vel, axis=1)
        vel *= np.where(sp < 300, 1.03, 0.985)[:, None]
        vel += rng.normal(0, 26, vel.shape)
    if n == 1 and not burst and np.linalg.norm(vel[0]) < 330: vel[0] *= 1.01      # a lone ball keeps bouncing
    P.append(pos.copy()); V.append(vel.copy()); C.append(col.copy()); counts.append(min(len(pos), LIMIT))
    if f % 300 == 0: print(f'frame {f}/{N} balls {len(pos)}', flush=True)
off = np.cumsum([0] + [len(p) for p in P])
np.savez_compressed('renders/sim.npz', off=off, pos=np.vstack(P).astype(np.float32), vel=np.vstack(V).astype(np.float32),
                    col=np.concatenate(C).astype(np.int8), counts=np.array(counts), spawns=np.array(spawns))
print('done, max balls', max(counts))
