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
def ball_r(n): return float(np.clip(R * np.sqrt(0.55 / max(n, 1)), 4.0, 11.0))
TIP = 0.40                                                           # spike tip, as a fraction of R

# ---------- simulation ----------
# No gravity (measured). Equal-mass collisions conserve momentum, air drag slows fast dots, levers push with their real
# speed, and a dot splits in two only when it is pinched between both levers.
COOL = float(os.environ.get('COOL', 3.0))
E_DOT, E_RING, E_LEVER = 0.9, 0.85, 0.5
EVENTS = []
def simulate():
    rng = np.random.default_rng(11)
    pos = np.array([[-260.0, 150.0]]); vel = np.array([[66.0, -20.0]]); col = np.array([0])
    hit = np.full((2, 1), -9.0); born = np.full(1, -9.0)
    mem = np.full(NODES, R); memv = np.zeros(NODES); press = 1.0
    frames = []; SUB = 6; dt = 1 / (FPS * SUB); burst = False
    for f in range(N):
        t = f / FPS
        if t >= RESET:
            k = DUR - t; MEM[f] = R
            frames.append((np.array([[-260.0 - 66 * k, 150.0 + 20 * k]], f32), np.array([[66.0, -20.0]], f32), np.array([0], np.int8))); continue
        if t >= BURST and not burst:                       # the membrane breaks and the pressure throws the dots out
            burst = True; vel += pos / (np.linalg.norm(pos, axis=1, keepdims=True) + 1e-6) * 800; EVENTS.append((t, 5, 1000, 0))
        br = ball_r(len(pos))
        for s in range(SUB):
            ts = t + s * dt; n = len(pos)
            sp = np.sqrt((vel * vel).sum(1)); vel[sp > 90] *= 1 - 2.1 * dt
            pos += vel * dt
            if burst: continue
            if n > 1:
                p = cKDTree(pos).query_pairs(2 * br, output_type='ndarray')
                if len(p):
                    i, j = p[:, 0], p[:, 1]; d = pos[j] - pos[i]; L = np.sqrt((d * d).sum(1)) + 1e-9; u = d / L[:, None]
                    touching = np.bincount(i, minlength=n) + np.bincount(j, minlength=n)
                    w = (1.0 / np.maximum(1.0, 0.5 * np.maximum(touching[i], touching[j])))[:, None]
                    approach = -((vel[j] - vel[i]) * u).sum(1)
                    imp = u * ((1 + E_DOT) / 2 * np.maximum(approach, 0))[:, None] * w
                    push = u * (0.45 * (2 * br - L))[:, None] * w
                    for k in (0, 1):
                        vel[:, k] += np.bincount(j, imp[:, k], n) - np.bincount(i, imp[:, k], n)
                        pos[:, k] += np.bincount(j, push[:, k], n) - np.bincount(i, push[:, k], n)
                    loud = approach > 140
                    if loud.any(): strongest(EVENTS, ts, 0, approach[loud], pos[i[loud], 0], 1)
            rr = np.sqrt((pos * pos).sum(1)) + 1e-9; th = np.arctan2(pos[:, 1], pos[:, 0])
            for k, (a0, a1) in enumerate(zip(spikes(ts - dt), spikes(ts))):
                half = (br + 1 + 13 * np.clip((rr / R - TIP) / (1 - TIP), 0, 1)) / np.maximum(rr, 1)
                move = wrap(a1 - a0); rel = wrap(th - a0); sd = np.sign(move)
                idx = np.where(((sd * rel >= 0) & (sd * rel < abs(move) + half)) | (np.abs(wrap(th - a1)) < half))[0]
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
            # the one rule: a dot pinched between both levers splits in two
            both = (hit[0] > ts - 0.12) & (hit[1] > ts - 0.12) & (ts - born >= np.where(len(pos) < 4, 0.1, COOL))
            par = np.where(both)[0][:max(0, 6300 - len(pos))]
            if len(par):
                a = np.arctan2(pos[par, 1], pos[par, 0]); radial = np.stack([np.cos(a), np.sin(a)], 1)
                sep = radial * (rng.uniform(80, 420, len(par)) * rng.choice([-1.0, 1.0], len(par)))[:, None] + rng.normal(0, 40, (len(par), 2))
                child = pos[par] + sep / (np.linalg.norm(sep, axis=1, keepdims=True) + 1e-9) * br
                vel[par] -= sep; nv = vel[par] + 2 * sep
                colour = int(np.clip(round((ts * 243.5 + 154) / 360), 1, 28)) % 5 in (0, 3)
                col[par] = int(colour)
                pos = np.vstack([pos, child]); vel = np.vstack([vel, nv]); col = np.concatenate([col, np.full(len(par), int(colour))])
                born[par] = ts; born = np.concatenate([born, np.full(len(par), ts)]); hit = np.hstack([hit, np.full((2, len(par)), -9.0)])
                strongest(EVENTS, ts, 3, np.full(len(par), 500.0) + rng.uniform(0, 300, len(par)), pos[par, 0], 3)
        for c in CLAPS:
            if t <= c < t + 1 / FPS and not burst: EVENTS.append((c, 4, 450, float(np.cos(mid(c)) * 0.6)))
        MEM[f] = mem
        frames.append((pos.astype(f32), vel.astype(f32), col.astype(np.int8)))
        if f % 150 == 0: print(f'sim {f / FPS:.0f}s dots {len(pos)}', flush=True)
    return frames

# ---------- static layers ----------
yy, xx = np.mgrid[0:H, 0:W].astype(f32)
RHO = np.hypot(xx - CX, yy - CY); TH = np.arctan2(-(yy - CY), xx - CX)
rng0 = np.random.default_rng(3)
def cloud(cell):
    z = rng0.normal(0, 1, (H // cell + 2, W // cell + 2)).astype(f32)
    return np.asarray(Image.fromarray(z, mode='F').resize((W, H), Image.BICUBIC), f32)
TEX = (0.6 * cloud(3) + cloud(14) + 1.3 * cloud(90))          # smoked-glass texture inside the ring
TEX = (TEX - TEX.mean()) / TEX.std()
VIG = (1 - 0.3 * np.clip(((xx / W - 0.5) ** 2 + ((yy - CY) / H) ** 2) * 2.4 - 0.1, 0, 1))[..., None]
DUST = np.stack([rng0.uniform(0, W, 420), rng0.uniform(0, H, 420), rng0.uniform(0.8, 3.2, 420), rng0.uniform(0.15, 0.8, 420), rng0.uniform(0, TAU, 420)], 1)
NOISE = rng0.normal(0, 1, (1, 512)).astype(f32)[0]
FLOOR = int(CY + R * 1.17)

def splat(buf, x, y, rad, rgb):
    """Additive anti-aliased dots with a soft halo. x, y: arrays; rgb: (n,3)."""
    reach = int(np.ceil(rad * 2.3))
    oy, ox = np.mgrid[-reach:reach + 1, -reach:reach + 1]; ox, oy = ox.ravel(), oy.ravel()
    ix, iy = np.round(x).astype(int), np.round(y).astype(int)
    px = ix[:, None] + ox; py = iy[:, None] + oy
    d = np.hypot(px - x[:, None], py - y[:, None]).astype(f32)
    a = np.clip(rad - d + 0.5, 0, 1) + 0.22 * np.exp(-(d / (rad * 1.15)) ** 2)
    ok = (px >= 0) & (px < W) & (py >= 0) & (py < H)
    idx = (py * W + px)[ok]
    for c in range(3):
        buf[..., c] += np.bincount(idx, (a * rgb[:, c:c + 1])[ok], W * H).reshape(H, W).astype(f32)

def spike_layer(img, t):
    """Brushed-metal cones, their thin rods and a centre pin."""
    s = smooth((t - 14) / 24)
    over = Image.new('L', (W, H)); d = ImageDraw.Draw(over)
    for a in spikes(t):
        ca, sa = np.cos(a), -np.sin(a)
        L = float(shape(np.array(a), t)) - 4
        d.line([(CX, CY), (CX + ca * L * TIP, CY + sa * L * TIP)], fill=120, width=2)
    d.ellipse([CX - 7, CY - 7, CX + 7, CY + 7], fill=90)
    img += (np.asarray(over, f32) / 255)[..., None] * 0.7
    for a in spikes(t):
        ca, sa = np.cos(a), -np.sin(a); L = float(shape(np.array(a), t)) - 4
        x0, x1 = int(max(CX - L - 30, 0)), int(min(CX + L + 30, W)); y0, y1 = int(max(CY - L - 30, 0)), int(min(CY + L + 30, H))
        dx, dy = xx[y0:y1, x0:x1] - CX, yy[y0:y1, x0:x1] - CY
        along = dx * ca + dy * sa; perp = -dx * sa + dy * ca
        u = np.clip((along - TIP * L) / ((1 - TIP) * L), 0, 1)
        half = 1.0 + 21 * u
        m = (np.clip(half - np.abs(perp) + 0.5, 0, 1) * (along >= TIP * L) * np.clip(L - along + 0.5, 0, 1))[..., None]
        q = np.clip(perp / half, -1, 1)
        brushed = NOISE[(along * 1.7).astype(int) % 512] * 0.05
        shade = 0.30 + 0.62 * np.exp(-((q + 0.35) / 0.38) ** 2) + 0.28 * np.exp(-((q - 0.75) / 0.18) ** 2) + brushed
        metal = np.clip(shade[..., None] * np.array((0.93, 0.95, 1.0), f32), 0, 1)
        sl = img[y0:y1, x0:x1]; sl *= 1 - m; sl += metal * m

def draw(f):
    t = f / FPS; pos, vel, col = FR[f]; n = len(pos)
    br = ball_r(min(n, 6300)); exploding = BURST <= t < RESET
    tv = t - DUR if t >= RESET else t                  # ring and levers in their opening state after the reset
    s = float(smooth((tv - 14) / 24))
    x = CX + pos[:, 0].astype(float); y = CY - pos[:, 1].astype(float)
    dots = np.zeros((H, W, 3), f32)
    rgb = COLS[col.astype(int)] * (1.35 if n < 2500 else 1.05)
    splat(dots, x, y, br if n < 60 else br * 0.92, rgb)
    sp = np.hypot(vel[:, 0], vel[:, 1])
    if n < 1500 or exploding:                                  # motion trails
        for k, w in ((1, 0.35), (2, 0.18)):
            splat(dots, x - vel[:, 0] * 0.012 * k, y + vel[:, 1] * 0.012 * k, br * (1 - 0.2 * k), rgb * w)
    lin = 1 - np.exp(-1.5 * dots)                              # dense overlaps burn towards white
    lum = dots.sum(axis=2, keepdims=True)
    lin = np.clip(lin + np.clip((lum - 2.2) * 0.28, 0, 0.85), 0, 1)
    # ring, smoked glass and clap light
    edge = shape(TH, tv).astype(f32)
    img = np.zeros((H, W, 3), f32)
    heat = float(smooth((tv - 33) / 7))
    ringc = (np.array((0.85, 0.87, 0.92), f32) * (1 - s) + COLS[0] * s) * (1 - heat) + np.array((1.0, 0.12, 0.2), f32) * heat
    if not exploding:
        inside = np.clip(edge - RHO, 0, 1)
        glass = (0.014 + 0.007 * TEX + 0.022 * np.exp(-(((xx - CX + 190) / 210) ** 2 + ((yy - CY + 250) / 120) ** 2)))
        img += (inside * np.clip(glass, 0, 1))[..., None] * np.array((0.75, 0.8, 1.0), f32)
    g = gap(tv)
    if g < 0.75 and t < BURST:                                 # light squeezed between closing spikes
        k = (1 - (g - 0.05) / 0.7) ** 2
        near = np.abs((TH - mid(tv) + np.pi) % TAU - np.pi)
        wedge = np.clip((g / 2 - near) * RHO + 2, 0, 1) * np.clip((RHO - R * TIP) / 120, 0, 1) * np.clip(edge - RHO, 0, 1)
        img += (wedge * (0.85 * k) * min(1.0, 0.25 + n / 500))[..., None] * np.array((0.92, 1.0, 0.82), f32)
    img = 1 - (1 - img) * (1 - lin)
    spike_layer(img, tv)
    if not exploding:
        d = np.abs(RHO - edge)
        ring = np.clip(1.6 + 2.6 * s - d, 0, 1)[..., None]
        img = img * (1 - ring) + ringc * ring
        img += (np.exp(-(d / (9 + 16 * heat)) ** 2) * (0.08 + 0.35 * s))[..., None] * ringc
    else:                                                      # shockwave
        dt = t - BURST
        img += (np.exp(-((RHO - R * (1 + 1.6 * dt)) / (5 + 30 * dt)) ** 2) * max(0, 1 - dt * 0.9))[..., None]
    # dust: slow drifting specks, brighter near the light
    dx = (DUST[:, 0] + 14 * t * np.cos(DUST[:, 4]) + 9 * np.sin(t * 0.7 + DUST[:, 4])) % W
    dy = (DUST[:, 1] - 11 * t * DUST[:, 3] + 7 * np.cos(t * 0.5 + DUST[:, 4])) % H
    dust = np.zeros((H, W, 3), f32)
    tw = DUST[:, 3] * (0.6 + 0.4 * np.sin(t * 2 + DUST[:, 4] * 3))
    for lo, hi in ((0, 1.6), (1.6, 2.4), (2.4, 4)):
        sel = (DUST[:, 2] >= lo) & (DUST[:, 2] < hi)
        splat(dust, dx[sel], dy[sel], (max(lo, 0.8) + hi) / 2 * 0.8, (tw[sel, None] * np.array((0.55, 0.58, 0.72))).astype(f32))
    near_light = 0.22 + 0.5 * np.exp(-((RHO - R * 0.6) / (R * 0.9)) ** 2)
    img += dust * near_light[..., None] * 0.6
    # floor reflection
    h = H - FLOOR
    mirror = img[FLOOR - h:FLOOR][::-1]
    mirror = np.asarray(Image.fromarray((np.clip(mirror, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4)), f32) / 255
    ripple = np.linspace(0, 1, h, dtype=f32)[:, None, None]
    img[FLOOR:] += mirror * 0.42 * (1 - ripple) ** 1.6
    # bloom and light haze
    hot = np.clip(img, 0, 1)
    small = Image.fromarray((hot * 255).astype(np.uint8)).resize((W // 4, H // 4), Image.BILINEAR)
    up = lambda im: np.asarray(im.resize((W, H), Image.BILINEAR), f32) / 255
    glow = sum(up(small.filter(ImageFilter.GaussianBlur(r))) * w for r, w in ((2, 0.45), (7, 0.35), (22, 0.3)))
    haze = up(small.filter(ImageFilter.GaussianBlur(52)))
    a = 1 - (1 - hot) * (1 - np.clip(glow, 0, 1)) * (1 - np.clip(haze * (0.35 + 0.02 * TEX[..., None]), 0, 1))
    # grade
    a = a + 0.14 * (a * a * (3 - 2 * a) - a)
    lum = a @ np.array([0.2126, 0.7152, 0.0722], f32)
    a += ((1 - lum) ** 2 * np.clip(lum * 6, 0, 1))[..., None] * np.array([-0.012, 0.0, 0.022], f32) + (lum ** 2)[..., None] * np.array([0.02, 0.008, -0.015], f32)
    a = a * VIG
    if BURST <= t < BURST + 0.3: a = a + (1 - (t - BURST) / 0.3) * 0.6
    return (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)

def audio():
    asmr.make(EVENTS, DUR, 'renders/mix.wav')

if __name__ == '__main__':
    FR = simulate()
    if '--still' in sys.argv:
        for t in map(float, sys.argv[sys.argv.index('--still') + 1:]):
            Image.fromarray(draw(int(t * FPS))).save(f'renders/{t:05.2f}.png')
        sys.exit()
    audio()
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
        '-i', 'renders/mix.wav', '-c:v', 'libx264', '-preset', 'medium', '-crf', '25', '-maxrate', '6M', '-bufsize', '12M', '-pix_fmt', 'yuv420p',
        '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', 'out/spike-bloom.mp4'], stdin=subprocess.PIPE)
    with Pool(3) as pool:
        for i, frame in enumerate(pool.imap(draw, range(N), chunksize=3)):
            enc.stdin.write(frame.tobytes())
            if i % 150 == 0: print(f'frame {i}/{N}', flush=True)
    enc.stdin.close(); assert enc.wait() == 0
    print('ALL DONE')
