"""Scissor spikes multiply glowing dots until the ring bursts. Own simulation and sound.
python film.py            -> out/spike-bloom.mp4
python film.py --still T  -> renders/T.png"""
import sys, os, subprocess, wave
from multiprocessing import Pool
import numpy as np
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw, ImageFilter
os.chdir(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS, DUR = 1080, 1920, 30, 44.1
N = int(DUR * FPS)
CX, CY, R = 540.0, 930.0, 465.0
BURST, RESET = 42.0, 43.4
TAU = 2 * np.pi
f32 = np.float32
CLAPS = [2.2, 5.1, 7.9, 10.6, 13.1, 15.4, 17.7, 19.9, 22.1, 24.2, 26.3, 28.3, 30.3, 32.3, 34.2, 36.1, 38.0, 39.8, 41.4]
COUNTS = [4, 14, 30, 55, 120, 220, 340, 520, 800, 1150, 1600, 2150, 2750, 3400, 4000, 4600, 5200, 5800, 6300]
COLS = np.array([(1.0, 0.05, 0.55), (0.45, 1.0, 0.08)], f32)        # pink, green
def wrap(a): return (a + np.pi) % TAU - np.pi
def smooth(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
# The two levers swing in OPPOSITE directions from one meeting point to the next, together covering the whole circle,
# so every dot they can reach is herded to where they meet and gets pinched there.
KNOTS = [-0.9] + CLAPS + [DUR + 1.2]
TRAVEL = np.random.default_rng(7).uniform(0.38, 0.62, len(KNOTS)) * TAU
MEET = 1.3 + np.concatenate([[0], np.cumsum(TRAVEL)])
def swing(t):
    i = int(np.clip(np.searchsorted(KNOTS, t) - 1, 0, len(KNOTS) - 2)); a, b = KNOTS[i], KNOTS[i + 1]
    u = float(np.clip((t - a) / (b - a), 0, 1))
    return i, 0.45 * u + 0.55 * u * u * (3 - 2 * u)
def spikes(t):
    i, s = swing(t)
    return (MEET[i] + s * TRAVEL[i] + 0.025, MEET[i] - s * (TAU - TRAVEL[i]) - 0.025)
def gap(t):
    s = swing(t)[1]
    return 0.05 + TAU * min(s, 1 - s)
def mid(t):
    i, s = swing(t)
    return MEET[i] if s < 0.5 else MEET[i + 1]
def shape(th, t):
    """Ring radius by angle: round at first, then stretched, wobbling and bulging where the spikes push."""
    s = smooth((t - 14) / 24)
    r = 1 - 0.13 * s * np.cos(2 * th) + 0.025 * s * np.sin(3 * th + 2.1 * t) + 0.015 * s * np.sin(5 * th - 3.3 * t)
    for a in spikes(t): r = r + 0.11 * s * np.exp(-(wrap(th - a) / 0.16) ** 2)
    return R * r * (1 + 0.02 * s * np.sin(7 * t))
def ball_r(n): return float(np.clip(R * np.sqrt(0.55 / max(n, 1)), 4.0, 11.0))
TIP = 0.40                                                           # spike tip, as a fraction of R

# ---------- simulation ----------
def simulate():
    rng = np.random.default_rng(11)
    pos = np.array([[-260.0, 150.0]]); vel = np.array([[150.0, -60.0]]); col = np.array([0])
    frames, events, clap, colour = [], [], 0, 0
    hit = np.full((2, 1), -9.0)                                     # when each lever last struck each dot
    SUB = 6; dt = 1 / (FPS * SUB); burst = False
    for f in range(N):
        t = f / FPS
        if t >= RESET:
            k = DUR - t
            frames.append((np.array([[-260.0 - 150 * k, 150.0 + 60 * k]], f32), np.array([[150.0, -60.0]], f32), np.array([0], np.int8))); continue
        if t >= BURST and not burst:
            burst = True; d = pos / (np.linalg.norm(pos, axis=1, keepdims=True) + 1e-6)
            vel = d * rng.uniform(300, 1500, (len(pos), 1)) + rng.normal(0, 140, pos.shape)
        # dots multiply only where BOTH levers have just struck them (pinched at a clap)
        if clap < len(CLAPS) and t >= CLAPS[clap] + 0.07 and not burst:
            tc = CLAPS[clap]
            colour = 1 if clap in (1, 3, 5, 6, 8, 10, 11, 13, 15, 17) else 0
            caught = np.where((hit[0] > tc - 0.22) & (hit[1] > tc - 0.22))[0]
            need = min(max(COUNTS[clap] - len(pos), 0), 14 * len(caught))
            if need:
                par = caught[rng.permutation(need) % len(caught)]
                a = np.arctan2(pos[par, 1], pos[par, 0])
                radial = np.stack([np.cos(a), np.sin(a)], 1); tang = np.stack([-np.sin(a), np.cos(a)], 1)
                nv = (tang * (rng.choice([-1.0, 1.0], need) * rng.uniform(60, 520, need))[:, None]
                      + radial * rng.uniform(-650, 120, need)[:, None] + rng.normal(0, 90, (need, 2)))
                col[caught] = colour
                pos = np.vstack([pos, pos[par] + rng.normal(0, 5.0, (need, 2))]); vel = np.vstack([vel, nv])
                col = np.concatenate([col, np.full(need, colour)]); hit = np.hstack([hit, np.full((2, need), -9.0)])
            print(f'clap {tc}s: {len(caught)} pinched, {len(pos)} dots', flush=True)
            events.append((tc, len(pos))); clap += 1
        n = len(pos); br = ball_r(n)
        for s in range(SUB):
            ts = t + s * dt
            if not burst:
                vel *= 1 - 0.55 * dt; vel += rng.normal(0, 26, vel.shape)
                d0 = np.linalg.norm(pos, axis=1)[:, None] + 1e-6
                vel += pos / d0 * np.clip((0.6 * R - d0) / (0.6 * R), 0, 1) * 520 * dt
            pos += vel * dt
            if burst: continue
            if n > 1:
                p = cKDTree(pos).query_pairs(2 * br, output_type='ndarray')
                if len(p):
                    i, j = p[:, 0], p[:, 1]; d = pos[j] - pos[i]; L = np.sqrt((d * d).sum(1)) + 1e-9; u = d / L[:, None]
                    push = u * ((2 * br - L) * 0.33)[:, None]
                    rel = ((vel[j] - vel[i]) * u).sum(1); imp = u * (np.minimum(rel, 0) * 0.45)[:, None]
                    for k in (0, 1):
                        pos[:, k] += np.bincount(j, push[:, k], n) - np.bincount(i, push[:, k], n)
                        vel[:, k] += np.bincount(i, imp[:, k], n) - np.bincount(j, imp[:, k], n)
            rr = np.sqrt((pos * pos).sum(1)) + 1e-9; th = np.arctan2(pos[:, 1], pos[:, 0])
            for k, (a0, a1) in enumerate(zip(spikes(ts - dt), spikes(ts))):          # spikes sweep dots along; none can pass through
                half = (br + 2 + 13 * np.clip((rr / R - TIP) / (1 - TIP), 0, 1)) / np.maximum(rr, 1)
                move = wrap(a1 - a0); rel = wrap(th - a0); now = wrap(th - a1)
                swept = ((rr > TIP * R) & (((move > 0) & (rel >= 0) & (rel < move + half)) | ((move < 0) & (rel <= 0) & (rel > move - half))
                         | (np.abs(now) < half)))
                if swept.any():
                    hit[k, swept] = ts
                    sd = np.sign(move) if abs(move) > 1e-6 else 1.0
                    th[swept] = a1 + sd * half[swept]
                    tang = np.stack([-np.sin(th[swept]), np.cos(th[swept])], 1)
                    vt = (vel[swept] * tang).sum(1); want = move / dt * rr[swept]
                    vel[swept] += tang * (0.9 * (want - vt))[:, None] * 0.6
            lim = shape(th, ts) - br - 2
            out = rr > lim; rr = np.minimum(rr, lim)
            pos = np.stack([rr * np.cos(th), rr * np.sin(th)], 1)
            if out.any():
                u = pos[out] / rr[out, None]; vn = (vel[out] * u).sum(1); vel[out] -= u * (np.maximum(vn, 0) * 1.8)[:, None]
            sp = np.sqrt((vel * vel).sum(1)); fast = sp > 1500; vel[fast] *= (1500 / sp[fast])[:, None]
        if n == 1 and np.linalg.norm(vel[0]) < 260: vel[0] *= 1.03
        frames.append((pos.astype(f32), vel.astype(f32), col.astype(np.int8)))
        if f % 300 == 0: print(f'sim {f}/{N} dots {len(pos)}', flush=True)
    return frames, events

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
    s = float(smooth((t - 14) / 24))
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
    edge = shape(TH, t).astype(f32)
    img = np.zeros((H, W, 3), f32)
    heat = float(smooth((t - 33) / 7))
    ringc = (np.array((0.85, 0.87, 0.92), f32) * (1 - s) + COLS[0] * s) * (1 - heat) + np.array((1.0, 0.12, 0.2), f32) * heat
    if not exploding:
        inside = np.clip(edge - RHO, 0, 1)
        glass = (0.014 + 0.007 * TEX + 0.022 * np.exp(-(((xx - CX + 190) / 210) ** 2 + ((yy - CY + 250) / 120) ** 2)))
        img += (inside * np.clip(glass, 0, 1))[..., None] * np.array((0.75, 0.8, 1.0), f32)
    g = gap(t)
    if g < 0.75 and t < BURST:                                 # light squeezed between closing spikes
        k = (1 - (g - 0.05) / 0.7) ** 2
        near = np.abs((TH - mid(t) + np.pi) % TAU - np.pi)
        wedge = np.clip((g / 2 - near) * RHO + 2, 0, 1) * np.clip((RHO - R * TIP) / 120, 0, 1) * np.clip(edge - RHO, 0, 1)
        img += (wedge * (0.85 * k) * min(1.0, 0.25 + n / 500))[..., None] * np.array((0.92, 1.0, 0.82), f32)
    img = 1 - (1 - img) * (1 - lin)
    spike_layer(img, t)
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

def audio(events):
    SR = 48000; n = int(DUR * SR); x = np.zeros((n, 2)); rng = np.random.default_rng(4)
    def add(t, s, pan=0.0):
        i = int(t * SR); s = s[:max(0, n - i)]
        x[i:i + len(s), 0] += s * min(1, 1 - pan); x[i:i + len(s), 1] += s * min(1, 1 + pan)
    def tone(f, d, dec, harm=(1, .25)):
        t = np.arange(int(d * SR)) / SR
        return sum(a * np.sin(TAU * f * (k + 1) * t) for k, a in enumerate(harm)) * np.minimum(1, t / 0.003) * np.exp(-t / dec)
    def noise(d, lo, hi):
        m = int(d * SR); X = np.fft.rfft(rng.standard_normal(m)); fr = np.fft.rfftfreq(m, 1 / SR)
        X *= 1 / (1 + (fr / hi) ** 4) * (1 - 1 / (1 + (fr / lo) ** 4)); s = np.fft.irfft(X, m); return s / (np.abs(s).max() + 1e-9)
    t = np.arange(n) / SR
    speed = np.array([sum(abs(wrap(p - q)) for p, q in zip(spikes(a + 0.01), spikes(a))) for a in np.arange(0, DUR, 0.02)])
    swoosh = noise(DUR, 250, 1600)[:n] * np.interp(t, np.arange(len(speed)) * 0.02, speed / speed.max()) ** 2
    pan = np.cos(1.15 + 2.35 * t)
    x[:, 0] += 0.14 * swoosh * (1 - 0.6 * pan) * (t < BURST); x[:, 1] += 0.14 * swoosh * (1 + 0.6 * pan) * (t < BURST)
    scale = [220.0, 261.6, 293.7, 329.6, 392.0, 440.0, 523.3, 587.3, 659.3, 784.0, 880.0]
    for k, (tc, c) in enumerate(events):
        add(tc - 0.02, 0.55 * noise(0.6, 20, 320) * np.exp(-np.arange(int(0.6 * SR)) / SR / 0.09) + 0.5 * tone(62, 0.6, 0.16))
        add(tc, 0.16 * tone(scale[k % 11] * 2, 1.2, 0.35, (1, .4, .15)))
        for j in range(int(min(46, 4 + c / 90))):                   # a shower of tiny chimes as dots are born
            add(tc + rng.uniform(0, 0.55) ** 1.5, 0.045 * tone(scale[int(rng.integers(0, 11))] * 4, 0.12, 0.028), float(rng.uniform(-0.8, 0.8)))
    rise = np.clip((t - 28) / (BURST - 28), 0, 1) * (t < BURST)
    drone = 0.17 * rise ** 2 * np.sin(TAU * np.cumsum(45 + 120 * rise ** 3) / SR) + 0.025 * np.sin(TAU * 55 * t) * (t < BURST)
    x += drone[:, None]
    add(BURST, 0.9 * noise(2.0, 20, 900) * np.exp(-np.arange(int(2.0 * SR)) / SR / 0.45) + 0.8 * tone(46, 2.0, 0.6))
    add(RESET + 0.1, 0.2 * tone(880, 0.6, 0.2))
    x = np.tanh(x * 1.1)
    with wave.open('renders/raw.wav', 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 30000).astype('<i2').tobytes())
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'renders/raw.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000', 'renders/mix.wav'], check=True)

if __name__ == '__main__':
    FR, events = simulate()
    if '--still' in sys.argv:
        for t in map(float, sys.argv[sys.argv.index('--still') + 1:]):
            Image.fromarray(draw(int(t * FPS))).save(f'renders/{t:05.2f}.png')
        sys.exit()
    audio(events)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
        '-i', 'renders/mix.wav', '-c:v', 'libx264', '-preset', 'medium', '-crf', '25', '-maxrate', '6M', '-bufsize', '12M', '-pix_fmt', 'yuv420p',
        '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', 'out/spike-bloom.mp4'], stdin=subprocess.PIPE)
    with Pool(3) as pool:
        for i, frame in enumerate(pool.imap(draw, range(N), chunksize=3)):
            enc.stdin.write(frame.tobytes())
            if i % 150 == 0: print(f'frame {i}/{N}', flush=True)
    enc.stdin.close(); assert enc.wait() == 0
    print('ALL DONE')
