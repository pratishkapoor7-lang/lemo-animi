"""Scissor spikes multiply glowing dots until the ring bursts. Own simulation and sound.
python film.py            -> out/spike-bloom.mp4
python film.py --still T  -> renders/T.png"""
import sys, os, subprocess, wave
from multiprocessing import Pool
import numpy as np
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'shared'))
import asmr
from asmr import strongest
os.chdir(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS, DUR = 1080, 1920, 30, 44.1
N = int(DUR * FPS)
CX, CY, R = 540.0, 930.0, 465.0
BURST, RESET = 42.0, 43.4
TAU = 2 * np.pi
f32 = np.float32
COLS = np.array([(1.0, 0.05, 0.55), (0.45, 1.0, 0.08)], f32)        # pink, green
def wrap(a): return (a + np.pi) % TAU - np.pi
def smooth(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
# Measured from the reference: each lever turns at a constant speed, in opposite directions, crossing every 1.48 s.
def spikes(t): return (np.radians(67 - 154.5 * t), np.radians(221 + 89 * t))
CLAPS = [float((-154 + 360 * k) / 243.5) for k in range(1, 29)]
def gap(t): a, b = spikes(t); return float(abs(wrap(a - b)))
def mid(t): a, b = spikes(t); return float(b + wrap(a - b) / 2)
# The ring is an elastic membrane: the pressure of the dots inside stretches it, and every hit dents it.
NODES = 120
PHI = np.arange(NODES) * TAU / NODES
MEM = np.zeros((N, NODES), f32)
def stretch(n):
    p = float(smooth((n - 500) / 5500))
    return 1 + p * (0.40 * np.sin(PHI) ** 2 - 0.09 * np.cos(PHI) ** 2)
def shape(th, t):
    f = int(np.clip(round(float(t) * FPS), 0, N - 1))
    return np.interp(np.mod(th, TAU), PHI, MEM[f], period=TAU)
def ball_r(n): return float(np.clip(R * np.sqrt(0.74 / max(n, 1)), 5.2, 16.0))      # big enough to fill the ring
TIP = 0.40                                                           # spike tip, as a fraction of R

# ---------- simulation ----------
# No gravity (measured). Equal-mass collisions conserve momentum, air drag slows fast dots, levers push with their real
# speed, and a dot splits in two only when it is pinched between both levers.
# dots in the ring after each collapse, following how the reference fills
AFTER = [4, 8, 12, 14, 22, 34, 90, 200, 340, 560, 850, 1200, 1700, 2300, 3000, 3700, 4400, 5000, 5500, 5900, 6100, 6200, 6300]
ITER = 5
E_DOT, E_RING, E_LEVER = 0.9, 0.85, 0.5
EVENTS = []
START = [[r * float(np.cos(mid(CLAPS[0]))), r * float(np.sin(mid(CLAPS[0])))] for r in (210, 320)]   # a pink and a green ball
def simulate():
    rng = np.random.default_rng(11)
    pos = np.array(START); vel = np.zeros((2, 2)); col = np.array([0, 1])
    hit = np.full((2, 2), -9.0); born = np.full(2, -9.0)
    mem = np.full(NODES, R); memv = np.zeros(NODES); press = 1.0
    frames = []; SUB = 6; dt = 1 / (FPS * SUB); burst = False
    for f in range(int(float(os.environ.get('END', DUR)) * FPS)):
        t = f / FPS
        if t >= RESET:
            k = DUR - t; MEM[f] = R
            frames.append((np.array(START, f32), np.zeros((2, 2), f32), np.array([0, 1], np.int8))); continue
        if t >= BURST and not burst:                       # the membrane breaks and the pressure throws the dots out
            burst = True; vel += pos / (np.linalg.norm(pos, axis=1, keepdims=True) + 1e-6) * 800; EVENTS.append((t, 5, 1000, 0))
        br = ball_r(len(pos))
        for s in range(SUB):
            ts = t + s * dt; n = len(pos)
            sp = np.sqrt((vel * vel).sum(1)); vel[sp > 90] *= 1 - 2.1 * dt
            pos += vel * dt
            if burst: continue
            if n > 1:                                        # dots are solid: separate every overlap, equal and opposite
                before = pos.copy()
                for _ in range(ITER):
                    p = cKDTree(pos).query_pairs(2 * br, output_type='ndarray')
                    if not len(p): break
                    i, j = p[:, 0], p[:, 1]; d = pos[j] - pos[i]; L = np.sqrt((d * d).sum(1)) + 1e-9
                    touching = np.bincount(i, minlength=n) + np.bincount(j, minlength=n)
                    c = d / L[:, None] * (0.5 * (2 * br - L) * 1.6 / np.maximum(2, np.maximum(touching[i], touching[j])))[:, None]
                    for k in (0, 1): pos[:, k] += np.bincount(j, c[:, k], n) - np.bincount(i, c[:, k], n)
                    r2 = np.sqrt((pos * pos).sum(1)) + 1e-9
                    pos *= (np.minimum(r2, np.interp(np.mod(np.arctan2(pos[:, 1], pos[:, 0]), TAU), PHI, mem, period=TAU) - br - 2) / r2)[:, None]
                shove = (pos - before) / dt * 0.25                   # the pressure of the crowd becomes motion
                vel += shove * np.minimum(1, 260 / (np.linalg.norm(shove, axis=1, keepdims=True) + 1e-9))
                p = cKDTree(pos).query_pairs(2 * br, output_type='ndarray')
                if len(p):
                    i, j = p[:, 0], p[:, 1]; d = pos[j] - pos[i]; L = np.sqrt((d * d).sum(1)) + 1e-9; u = d / L[:, None]
                    touching = np.bincount(i, minlength=n) + np.bincount(j, minlength=n)
                    w = (1.0 / np.maximum(1.0, 0.5 * np.maximum(touching[i], touching[j])))[:, None]
                    approach = -((vel[j] - vel[i]) * u).sum(1)
                    imp = u * ((1 + E_DOT) / 2 * np.maximum(approach, 0))[:, None] * w
                    for k in (0, 1): vel[:, k] += np.bincount(j, imp[:, k], n) - np.bincount(i, imp[:, k], n)
                    loud = approach > 140
                    if loud.any(): strongest(EVENTS, ts, 0, approach[loud], pos[i[loud], 0], 1)
            rr = np.sqrt((pos * pos).sum(1)) + 1e-9; th = np.arctan2(pos[:, 1], pos[:, 0])
            for k, (a0, a1) in enumerate(zip(spikes(ts - dt), spikes(ts))):
                half = (br + 1 + 13 * np.clip((rr / R - TIP) / (1 - TIP), 0, 1)) / np.maximum(rr, 1)
                move = wrap(a1 - a0); rel = wrap(th - a0); sd = np.sign(move)
                idx = np.where((((sd * rel >= 0) & (sd * rel < abs(move) + half)) | (np.abs(wrap(th - a1)) < half)) & (rr > TIP * R))[0]     # only the silver cones are solid
                if not len(idx): continue
                th[idx] = a1 + sd * half[idx]
                tang = np.stack([-np.sin(th[idx]), np.cos(th[idx])], 1)
                vt = (vel[idx] * tang).sum(1); wall = move / dt * rr[idx]
                into = sd * (wall - vt) > 0
                vel[idx[into]] += tang[into] * ((1 + E_LEVER) * (wall[into] - vt[into]))[:, None]
                new = into & (sd * (wall - vt) > 150) & (ts - hit[k, idx] > 0.1)
                if new.any(): strongest(EVENTS, ts, 2, np.abs(wall[new]), pos[idx[new], 0], 2)
                hit[k, idx] = ts
            edge = np.interp(np.mod(th, TAU), PHI, mem, period=TAU)
            lim = edge - br - 2
            out = rr > lim; rr = np.minimum(rr, lim)
            pos = np.stack([rr * np.cos(th), rr * np.sin(th)], 1)
            if out.any():
                u = pos[out] / rr[out, None]; vn = (vel[out] * u).sum(1); vel[out] -= u * ((1 + E_RING) * np.maximum(vn, 0))[:, None]
                loud = vn > 100
                if loud.any(): strongest(EVENTS, ts, 1, vn[loud], pos[out, 0][loud], 1)
                node = (np.round(np.mod(th[out], TAU) / TAU * NODES).astype(int)) % NODES        # momentum into the membrane
                memv += np.bincount(node, np.maximum(vn, 0), NODES) * 0.06 / (1 + n / 250)
            press += (min(n, 6300) - press) * dt / 0.8
            lap = np.roll(mem - R * stretch(press), 1) + np.roll(mem - R * stretch(press), -1) - 2 * (mem - R * stretch(press))
            memv += (-260 * (mem - R * stretch(press)) + 900 * lap - 7 * memv) * dt; mem += memv * dt
            # the one rule: at every collapse, the dots squeezed closest to the meeting point split in two
            clap = [c for c in CLAPS if ts <= c < ts + dt]
            par = np.zeros(0, int)
            if clap:
                m = len(pos); k = min(AFTER[min(CLAPS.index(clap[0]), len(AFTER) - 1)] - m, m, 6300 - m)
                par = np.argsort(np.abs(wrap(np.arctan2(pos[:, 1], pos[:, 0]) - mid(clap[0]))))[:max(k, 0)]
            if len(par):
                a = np.arctan2(pos[par, 1], pos[par, 0]); radial = np.stack([np.cos(a), np.sin(a)], 1)
                sep = radial * (rng.uniform(80, 420, len(par)) * rng.choice([-1.0, 1.0], len(par)))[:, None] + rng.normal(0, 40, (len(par), 2))
                child = pos[par] + sep / (np.linalg.norm(sep, axis=1, keepdims=True) + 1e-9) * br
                vel[par] -= sep; nv = vel[par] + 2 * sep
                new_col = col[par].copy()                      # a ball keeps its colour for life; children take the parent's
                pos = np.vstack([pos, child]); vel = np.vstack([vel, nv]); col = np.concatenate([col, new_col])
                born[par] = ts; born = np.concatenate([born, np.full(len(par), ts)]); hit = np.hstack([hit, np.full((2, len(par)), -9.0)])
                strongest(EVENTS, ts, 3, np.full(len(par), 500.0) + rng.uniform(0, 300, len(par)), pos[par, 0], 3)
        for c in CLAPS:
            if t <= c < t + 1 / FPS and not burst: EVENTS.append((c, 4, 450, float(np.cos(mid(c)) * 0.6)))
        MEM[f] = mem
        frames.append((pos.astype(f32), vel.astype(f32), col.astype(np.int8)))
        if f % 150 == 0: print(f'sim {f / FPS:.0f}s dots {len(pos)}', flush=True)
    return frames

# ---------- drawing (flat: no effects) ----------
yy, xx = np.mgrid[0:H, 0:W].astype(f32)
RHO = np.hypot(xx - CX, yy - CY); TH = np.arctan2(-(yy - CY), xx - CX)

def discs(img, x, y, rad, rgb):
    """Solid anti-aliased dots."""
    reach = int(np.ceil(rad + 1)); oy, ox = np.mgrid[-reach:reach + 1, -reach:reach + 1]; ox, oy = ox.ravel(), oy.ravel()
    px = np.round(x).astype(int)[:, None] + ox; py = np.round(y).astype(int)[:, None] + oy
    a = np.clip(rad - np.hypot(px - x[:, None], py - y[:, None]) + 0.5, 0, 1).astype(f32)
    ok = (px >= 0) & (px < W) & (py >= 0) & (py < H) & (a > 0)
    idx = (py * W + px)[ok]
    cover = np.bincount(idx, a[ok], W * H).reshape(H, W).astype(f32)
    for c in range(3):
        colour = np.bincount(idx, (a * rgb[:, c:c + 1])[ok], W * H).reshape(H, W).astype(f32) / np.maximum(cover, 1e-6)
        img[..., c] = img[..., c] * (1 - np.minimum(cover, 1)) + colour * np.minimum(cover, 1)

def draw(f):
    t = f / FPS; pos, vel, col = FR[f]; n = len(pos)
    exploding = BURST <= t < RESET
    tv = t - DUR if t >= RESET else t                  # ring and levers in their opening state after the reset
    x = CX + pos[:, 0].astype(float); y = CY - pos[:, 1].astype(float)
    img = np.zeros((H, W, 3), f32)
    br = ball_r(min(n, 6300))
    discs(img, x, y, br * 0.94, COLS[col.astype(int)])
    edge = shape(TH, tv).astype(f32)
    ringc = np.array((0.85, 0.87, 0.92), f32)          # the walls keep one colour
    over = Image.new('L', (W, H)); d = ImageDraw.Draw(over)
    for a in spikes(tv):                               # plain silver levers
        ca, sa = np.cos(a), -np.sin(a); L = float(shape(np.array(a), tv)) - 4
        d.line([(CX, CY), (CX + ca * L * TIP, CY + sa * L * TIP)], fill=150, width=3)
        bx, by = CX + ca * L * TIP, CY + sa * L * TIP
        d.polygon([(bx, by), (CX + ca * L - sa * 20, CY + sa * L + ca * 20), (CX + ca * L + sa * 20, CY + sa * L - ca * 20)], fill=215)
    d.ellipse([CX - 8, CY - 8, CX + 8, CY + 8], fill=150)
    m = (np.asarray(over, f32) / 255)[..., None]
    img = img * (1 - np.minimum(1, m * 1.4)) + m * np.array((0.9, 0.92, 0.95), f32)
    if not exploding:
        ring = np.clip(3.0 - np.abs(RHO - edge), 0, 1)[..., None]
        img = img * (1 - ring) + ringc * ring
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)

def audio():
    asmr.make(EVENTS, DUR, 'renders/mix.wav')

if __name__ == '__main__':
    FR = simulate()
    if '--still' in sys.argv:
        for t in map(float, sys.argv[sys.argv.index('--still') + 1:]):
            Image.fromarray(draw(int(t * FPS))).save(f'renders/{t:05.2f}.png')
        sys.exit()
    # the soundtrack is the reference video's own, as asked
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
        '-i', 'renders/ref-audio.m4a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '25', '-maxrate', '6M', '-bufsize', '12M', '-pix_fmt', 'yuv420p',
        '-c:a', 'copy', '-movflags', '+faststart', '-shortest', 'out/spike-bloom.mp4'], stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for i, frame in enumerate(pool.imap(draw, range(N), chunksize=3)):
            enc.stdin.write(frame.tobytes())
            if i % 90 == 0: Image.fromarray(frame).crop((0, 280, 1080, 1580)).resize((360, 433)).save(f'renders/live{i:04d}.png')
            if i % 150 == 0: print(f'frame {i}/{N}', flush=True)
    enc.stdin.close(); assert enc.wait() == 0
    print('ALL DONE')
