"""Realistic 2D render of renders/sim.npz -> out/ball-multiply.mp4. python render2d.py [--still T ...]"""
import sys, os, subprocess
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageFilter
from common import *
import post                                              # counter font, vignette, sound
os.chdir(os.path.dirname(os.path.abspath(__file__)))
OW, OH, K = post.OW, post.OH, post.K
D = np.load('renders/sim.npz'); off, P, V, C, counts = D['off'], D['pos'], D['vel'], D['col'], D['counts']
f32 = np.float32
def sx(x): return (CX + x) * K
def sy(y): return (CY - y) * K
def smooth(x): return np.clip(x, 0, 1)
LIGHT = np.array([-0.45, 0.62, 0.64]); LIGHT /= np.linalg.norm(LIGHT)
HALF = (LIGHT + (0, 0, 1)) / np.linalg.norm(LIGHT + (0, 0, 1))

# ---------- design: glass marbles, brass, green felt ----------
JEWELS = np.array([(200,20,52),(8,160,98),(22,78,205),(245,150,10),(128,45,185),(0,160,175),(222,72,28),(214,45,125)], float) / 255
BRASS = (0.74, 0.55, 0.24)

# ---------- ball sprites: glass marbles ----------
SPR = {}
def sprite(ci, r):
    """r = radius in output pixels, quantised to 1/4 px. Returns premultiplied rgb, alpha, shadow alpha."""
    q = max(4, int(round(r * 4))); key = (ci, q)
    if key not in SPR:
        r = q / 4; h = int(np.ceil(r)) + 2; ss = 4
        g = (np.arange((2 * h + 1) * ss) + 0.5) / ss - h - 0.5
        x, y = np.meshgrid(g, -g); nx, ny = x / r, y / r; d2 = nx * nx + ny * ny
        nz = np.sqrt(np.clip(1 - d2, 0, 1)); n = np.stack([nx, ny, nz], -1)
        base = np.array(JEWELS[ci] if ci >= 0 else (0.93, 0.91, 0.84))     # -1 = pearl
        diff = smooth(n @ LIGHT); spec = smooth(n @ HALF) ** 140; rim = (1 - nz) ** 2.5
        caustic = np.exp(-(((nx - 0.34) ** 2 + (ny + 0.40) ** 2) / 0.13))                      # light focused through the glass
        swirl = 0.16 * np.sin(5.5 * (nx * 0.8 + ny * ny) + 2.0 * ci) * nz                      # colour ribbon inside
        window = np.exp(-(((nx + 0.36) / 0.17) ** 2 + ((ny - 0.45) / 0.10) ** 2))
        rgb = (base * (0.34 + 0.55 * diff + swirl)[..., None] + caustic[..., None] * (base * 0.75 + 0.22)
               - rim[..., None] * base * 0.28 + (spec * 0.9 + window * 0.75)[..., None] + smooth(rim - 0.45)[..., None] * 0.35)
        a = (d2 <= 1).astype(float)
        def down(z): return z.reshape(2 * h + 1, ss, 2 * h + 1, ss, *z.shape[2:]).mean((1, 3)).astype(f32)
        al = down(a); col = down(np.clip(rgb, 0, 1.25) * a[..., None])
        sh = np.asarray(Image.fromarray((al * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(max(1.0, r * 0.45))), f32) / 255
        SPR[key] = (col, al[..., None], sh[..., None])
    return SPR[key]

def clip(img, x, y, h):
    x0, y0 = x - h, y - h; x1, y1 = x + h + 1, y + h + 1
    a, b = max(x0, 0), max(y0, 0); c, d = min(x1, OW), min(y1, OH)
    if a >= c or b >= d: return None
    return (slice(b, d), slice(a, c)), (slice(b - y0, d - y0), slice(a - x0, c - x0))

def put(img, spr, x, y, k=1.0):
    col, al, _ = spr; h = al.shape[0] // 2; s = clip(img, int(round(x)), int(round(y)), h)
    if s: img[s[0]] = img[s[0]] * (1 - al[s[1]] * k) + col[s[1]] * k
def shadow(img, spr, x, y, k):
    sh = spr[2]; h = sh.shape[0] // 2; s = clip(img, int(round(x)), int(round(y)), h)
    if s: img[s[0]] *= 1 - sh[s[1]] * k

# ---------- static background: room, glass disc ----------
yy, xx = np.mgrid[0:OH, 0:OW].astype(f32)
dx, dy = xx - sx(0), yy - sy(0); rho = np.sqrt(dx * dx + dy * dy); ang = np.arctan2(-dy, dx)
RO = R * K
def background():
    rng = np.random.default_rng(2)
    def cloud(cell, amp):
        z = rng.normal(0, 1, (OH // cell + 2, OW // cell + 2)).astype(f32)
        return np.asarray(Image.fromarray(z, mode='F').resize((OW, OH), Image.BICUBIC), f32)[..., None] * amp
    light = np.exp(-(((dx + RO * 0.5) / (RO * 1.9)) ** 2 + ((dy + RO * 0.9) / (RO * 2.3)) ** 2))[..., None]
    felt = np.array([0.020, 0.090, 0.068], f32) * (0.45 + 1.1 * light) * (1 + cloud(2, 0.11) + cloud(9, 0.06) + cloud(60, 0.05))
    inside = smooth(RO - rho)[..., None]
    slate = np.array([0.050, 0.056, 0.064], f32) * (0.55 + 0.85 * light) * (1 + cloud(3, 0.05) + cloud(40, 0.09))
    edge = 1 - 0.6 * smooth((rho - RO * 0.86) / (RO * 0.14))[..., None]                      # recessed dish
    bg = felt * (1 - inside) + slate * edge * inside
    cast = smooth((np.hypot(dx - 14, dy - 24) - RO) / 34)[..., None]                            # ring's shadow on the felt
    bg *= 1 - 0.55 * (1 - cast) * (1 - inside)
    return bg.astype(f32)
BG = background()
def arc(a0, spread, r0, width):
    da = np.angle(np.exp(1j * (ang - a0)))
    return (np.exp(-((rho - r0) / width) ** 2) * np.exp(-(da / spread) ** 2)).astype(f32)
GLASS = (arc(2.35, 0.55, RO * 0.93, 9) * 0.16 + arc(2.3, 0.3, RO * 0.86, 4) * 0.11 + arc(-0.75, 0.5, RO * 0.94, 7) * 0.07
         + np.exp(-(((dx + RO * 0.38) / (RO * 0.42)) ** 2 + ((dy + RO * 0.55) / (RO * 0.22)) ** 2)).astype(f32) * 0.035)[..., None]
# ring as a round metal tube: shade by its own cross-section normal
TUBE = 9.5 * K
u = np.clip((rho - RO) / TUBE, -1, 1); nzr = np.sqrt(1 - u * u)
nxr, nyr = u * np.cos(ang), u * np.sin(ang)
RING_A = smooth(TUBE - np.abs(rho - RO) + 0.5).astype(f32)[..., None]
RING_D = smooth(nxr * LIGHT[0] + nyr * LIGHT[1] + nzr * LIGHT[2]).astype(f32)[..., None]
RING_S = (smooth(nxr * HALF[0] + nyr * HALF[1] + nzr * HALF[2]) ** 40).astype(f32)[..., None]
RING_BOX = (slice(int(sy(0) - RO - 20), int(sy(0) + RO + 21)), slice(max(0, int(sx(0) - RO - 20)), min(OW, int(sx(0) + RO + 21))))
del u, nzr, nxr, nyr
TICK = []
for i in range(96):
    a = np.pi / 2 - 2 * np.pi * i / 96
    d = np.abs(np.angle(np.exp(1j * (ang - a)))) * rho
    m = (smooth(1.8 - d + 0.5) * smooth(7 * K - np.abs(rho - RO - 15 * K) + 0.5))
    ys, xs = np.nonzero(m > 0.01)
    TICK.append((ys, xs, m[ys, xs].astype(f32)[:, None]))

# ---------- metal parts ----------
def rrect(x0, y0, x1, y1, r):
    """Anti-aliased rounded rectangle in output pixels: (slices, coverage, local x 0..1, local y 0..1, depth from edge)."""
    a, b = max(int(x0) - 1, 0), max(int(y0) - 1, 0); c, d = min(int(x1) + 2, OW), min(int(y1) + 2, OH)
    if a >= c or b >= d: return None
    px, py = xx[b:d, a:c] + 0.5, yy[b:d, a:c] + 0.5
    qx = np.abs(px - (x0 + x1) / 2) - ((x1 - x0) / 2 - r); qy = np.abs(py - (y0 + y1) / 2) - ((y1 - y0) / 2 - r)
    sdf = np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r
    return (slice(b, d), slice(a, c)), smooth(0.5 - sdf)[..., None], (px - x0) / (x1 - x0), (py - y0) / (y1 - y0), -sdf
def fill(img, box, colour, k=1.0):
    if box: s, m = box[0], box[1] * k; img[s] = img[s] * (1 - m) + colour * m
def drop_shadow(img, x0, y0, x1, y1, r, k=0.55, soft=16):
    bx = rrect(x0 - soft, y0 - soft, x1 + soft, y1 + soft, r + soft)
    if bx:
        s = bx[0]; t = smooth(bx[4] / (2 * soft))[..., None]; img[s] *= 1 - t * t * (3 - 2 * t) * k
BRUSH = np.random.default_rng(4).normal(0, 1, (1, OW)).astype(f32)
def metal(img, x0, y0, x1, y1, r, tone, horizontal=False):
    bx = rrect(x0, y0, x1, y1, r)
    if not bx: return
    s, m, lx, ly, depth = bx
    u = ly if horizontal else lx
    shade = 0.55 + 0.55 * np.exp(-((u - 0.28) / 0.2) ** 2) + 0.2 * np.exp(-((u - 0.82) / 0.08) ** 2)     # anisotropic bands
    if not horizontal:
        cols = np.clip((lx * (x1 - x0)).astype(int), 0, OW - 1)
        shade = shade * (1 + 0.05 * BRUSH[0][cols]) * (1.08 - 0.18 * ly)
    bevel = smooth(1 - depth / 5.0) * np.where((lx < 0.5) | (ly < 0.12), 0.28, -0.22)
    col = np.clip(np.array(tone, f32) * shade[..., None] + bevel[..., None], 0, 1).astype(f32)
    img[s] = img[s] * (1 - m) + col * m
STEEL, ORANGE = BRASS, np.array((0.20, 0.95, 0.80), f32)

def pistons(img, g, glow):
    for side in (-1, 1):
        inner, outer = sx(side * g), sx(side * (g + PW))
        x0, x1 = min(inner, outer), max(inner, outer); y0, y1 = sy(PH / 2), sy(-PH / 2)
        wall = sx(side * (R + 12)); rx0, rx1 = sorted((outer, wall)); h = ROD * K / 2
        drop_shadow(img, rx0 + 8, sy(0) - h + 18, rx1 + 8, sy(0) + h + 18, h, 0.45, 10)
        metal(img, rx0, sy(0) - h, rx1, sy(0) + h, h, (0.62, 0.64, 0.68), horizontal=True)
        drop_shadow(img, x0 + 12, y0 + 22, x1 + 12, y1 + 22, 12, 0.6, 18)
        metal(img, x0, y0, x1, y1, 11, STEEL)
        e0, e1 = sorted((inner, inner + side * 7 * K))          # glowing contact strip
        halo = rrect(inner - side * 30 - 30, y0, inner - side * 30 + 30, y1, 28)
        if halo: s = halo[0]; t = smooth(halo[4] / 30)[..., None]; img[s] += t * t * ORANGE * 0.10
        fill(img, rrect(e0, y0 + 8, e1, y1 - 8, 4), ORANGE)
        cx = (x0 + x1) / 2
        for k in range(5):
            y = sy(76 - 38 * k)
            fill(img, rrect(cx - 13, y - 7, cx + 13, y + 7, 5), np.array((0.02, 0.02, 0.03), f32))
            fill(img, rrect(cx - 11, y + 4, cx + 11, y + 7, 1.5), np.array((0.95, 0.80, 0.45), f32))
        for yb in (y0 + 14, y1 - 14):                           # bolt heads
            put(img, sprite(-1, 6.0), cx, yb, 0.55)
        mx = sx(side * (R + 22))
        drop_shadow(img, mx - 20 + 6, sy(30) + 12, mx + 20 + 6, sy(-30) + 12, 9, 0.5, 12)
        metal(img, mx - 20, sy(30), mx + 20, sy(-30), 9, STEEL)
        fill(img, rrect(mx - 7, sy(16), mx + 7, sy(-16), 5), ORANGE)
    if glow > 0:
        bx = rrect(sx(-g - 20), sy(PH / 2 - 6), sx(g + 20), sy(-PH / 2 + 6), 20)
        if bx: s = bx[0]; t = smooth(bx[4] / 22)[..., None]; img[s] += t * np.array((0.75, 1.0, 0.92), f32) * glow

def draw(f):
    t = f / FPS; img = BG.copy()
    p, v, cl = P[off[f]:off[f+1]], V[off[f]:off[f+1]], C[off[f]:off[f+1]]
    n = len(p); r = radius(min(n, LIMIT)) * K; exploding = BURST <= t < RESET; g = half_gap(t)
    heat = float(np.clip((counts[f] - 1400) / 1300, 0, 1)) if t < RESET else 0.0
    hot = np.array((0.95, 0.20, 0.12)); base = np.array(BRASS)
    ringc = (base * (1 - heat) + hot * heat).astype(f32)
    X, Y = sx(p[:, 0]), sy(p[:, 1])
    if n < 1200:                                             # motion trails
        for i in range(n):
            for k, a in ((2, 0.14), (1, 0.30)):
                put(img, sprite(int(cl[i]), r * (1 - 0.12 * k)), X[i] - v[i, 0] * K * 0.012 * k, Y[i] + v[i, 1] * K * 0.012 * k, a)
    sk = 0.55 if n < 1500 else 0.35
    for i in range(n): shadow(img, sprite(int(cl[i]), r), X[i] + r * 0.55, Y[i] + r * 0.8, sk)
    for i in range(n): put(img, sprite(int(cl[i]), r), X[i], Y[i])
    if n < 60:                                               # lone balls light their surroundings
        for i in range(n):
            s = clip(img, int(X[i]), int(Y[i]), 34)
            if s:
                d2 = (xx[s[0]] - X[i]) ** 2 + (yy[s[0]] - Y[i]) ** 2
                col = JEWELS[cl[i]] if cl[i] >= 0 else (1.0, 0.94, 0.8)
                img[s[0]] += np.exp(-d2 / 190)[..., None] * np.array(col, f32) * 0.22
    if not exploding:
        img += GLASS * 0.8
        b = RING_BOX
        tube = np.clip(ringc * (0.30 + 0.85 * RING_D[b]) + RING_S[b] * 0.8, 0, 1)
        img[b] = img[b] * (1 - RING_A[b]) + tube * RING_A[b]
        lit = int(round(96 * counts[f] / LIMIT)) if t < RESET else 0
        for i, (ys, xs, m) in enumerate(TICK):
            col = ringc if i < lit else np.array((0.10, 0.20, 0.16), f32)
            img[ys, xs] = img[ys, xs] * (1 - m) + col * m
    pistons(img, g, 0.9 * max(0, 1 - g / 30) if t < BURST else 0)
    if exploding:                                            # the ring shatters into glowing shards
        rng = np.random.default_rng(9); dt = t - BURST
        for i in range(46):
            a = 2 * np.pi * i / 46 + rng.uniform(-0.05, 0.05); sp = rng.uniform(350, 900); ln = rng.uniform(22, 60); spin = rng.uniform(-2.5, 2.5)
            d = R + sp * dt; c = np.array((d * np.cos(a), d * np.sin(a))); tang = a + np.pi / 2 + spin * dt
            for q in np.linspace(-0.5, 0.5, 14):
                put(img, sprite(3, 4.2), sx(c[0] + np.cos(tang) * ln * q), sy(c[1] + np.sin(tang) * ln * q))
    # bloom, counter, grade
    a = post.counter(np.clip(img, 0, 1), f)
    hot_ = smooth((a.max(axis=2, keepdims=True) - 0.62) / 0.38) * a
    small = Image.fromarray((hot_ * 255).astype(np.uint8)).resize((OW // 4, OH // 4), Image.BILINEAR)
    gl = sum(np.asarray(small.filter(ImageFilter.GaussianBlur(q)).resize((OW, OH), Image.BILINEAR), f32) * w
             for q, w in ((3, 0.4), (10, 0.3), (28, 0.35))) / 255
    a = 1 - (1 - a) * (1 - np.clip(gl, 0, 1))
    a = a + 0.18 * (a * a * (3 - 2 * a) - a)
    lum = a @ np.array([0.2126, 0.7152, 0.0722], f32)                    # grade: teal shadows, warm highlights
    a += ((1 - lum) ** 2)[..., None] * np.array([-0.014, 0.006, 0.014], f32) + (lum ** 2)[..., None] * np.array([0.035, 0.010, -0.030], f32)
    a = a * post.VIG
    if BURST <= t < BURST + 0.25: a = a + (1 - (t - BURST) / 0.25) * 0.55
    return (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)

if __name__ == '__main__':
    if '--still' in sys.argv:
        for t in map(float, sys.argv[sys.argv.index('--still') + 1:]):
            Image.fromarray(draw(min(int(t * FPS), N - 1))).save(f'renders/stills/2d_{t:05.2f}.png')
        sys.exit()
    post.audio()
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OW}x{OH}', '-r', str(FPS), '-i', '-',
        '-i', 'audio/mix.wav', '-c:v', 'libx264', '-preset', 'medium', '-crf', '21', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
        '-movflags', '+faststart', '-shortest', 'out/ball-multiply.mp4'], stdin=subprocess.PIPE)
    with Pool(3) as pool:
        for i, frame in enumerate(pool.imap(draw, range(N), chunksize=4)):
            enc.stdin.write(frame.tobytes())
            if i % 300 == 0: print(f'frame {i}/{N}', flush=True)
    enc.stdin.close(); assert enc.wait() == 0
    print('ALL DONE')
