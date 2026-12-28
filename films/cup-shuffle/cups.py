"""Cup-shuffle puzzle: follow the gold ball. Own design, shuffle and sound.
python cups.py            -> out/cup-shuffle.mp4
python cups.py --still T  -> renders/T.png"""
import sys, os, subprocess, wave
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
os.chdir(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30
SHOW, COUNT, GO, END, ASK, DUR = 0.8, 3.2, 5.0, 37.0, 37.0, 45.0
REVEAL = 41.0
N = int(DUR * FPS)
f32 = np.float32
def smooth(u): u = min(1.0, max(0.0, u)); return u * u * u * (u * (6 * u - 15) + 10)     # starts and stops with no jerk
def slot(i): r, c = divmod(i, 5); return np.array([540 + (c - 2) * 188.0, 610 + r * 178.0])
CENTRE = slot(12)
rng = np.random.default_rng(2026)

# ---------- the shuffle ----------
RING1 = [0, 1, 2, 3, 4, 9, 14, 19, 24, 23, 22, 21, 20, 15, 10, 5]          # outer ring, clockwise
RING2 = [6, 7, 8, 13, 18, 17, 16, 11]

def make_moves():
    """Each move: (start, length, kind, data, {from_slot: to_slot})."""
    moves, t, gold, start = [], GO + 0.15, 6, 6
    kinds = ['pairs', 'pairs', 'spin', 'circle', 'pairs', 'spin', 'pairs', 'circle']
    k = 0
    while True:
        prog = (t - GO) / (END - GO)
        kind = kinds[k % len(kinds)]; k += 1
        d = {'pairs': 1.05 - 0.55 * prog, 'spin': 1.25 - 0.5 * prog, 'circle': 2.6 - 0.8 * prog}[kind]
        if t + d > END - 0.1: break
        for attempt in range(600):
            perm, data = {}, None
            if kind == 'pairs':
                free = set(range(25)); data = []
                want = max(1, 2 + int(prog * 4) - attempt // 150)
                first = gold
                for _ in range(want):
                    a = first if first in free else int(rng.choice(sorted(free))); first = -1
                    near = [b for b in free if b != a and max(abs(a // 5 - b // 5), abs(a % 5 - b % 5)) <= (1 if prog < 0.4 else 2)]
                    if not near: free.discard(a); continue
                    b = int(rng.choice(near)); free -= {a, b}; perm[a] = b; perm[b] = a; data.append((a, b, float(rng.choice([-1, 1]))))
            elif kind == 'spin':
                size = int(rng.choice([2, 3]))
                r0 = int(np.clip(gold // 5 - rng.integers(0, size), 0, 5 - size)); c0 = int(np.clip(gold % 5 - rng.integers(0, size), 0, 5 - size))
                turn = int(rng.choice([1, -1])) * (1 if rng.random() < 0.6 else 2)
                cells = [(r0 + r) * 5 + c0 + c for r in range(size) for c in range(size)]
                h = (size - 1) / 2
                for s in cells:
                    y, x = s // 5 - r0 - h, s % 5 - c0 - h
                    for _ in range(turn % 4): x, y = -y, x
                    perm[s] = int(round(r0 + h + y)) * 5 + int(round(c0 + h + x))
                data = (cells, (slot(cells[0]) + slot(cells[-1])) / 2, turn * np.pi / 2)
            else:
                s1 = int(rng.integers(3, 8)) * int(rng.choice([1, -1])); s2 = int(rng.integers(2, 5)) * (-1 if s1 > 0 else 1)
                for i, s in enumerate(RING1): perm[s] = RING1[(i + s1) % 16]
                for i, s in enumerate(RING2): perm[s] = RING2[(i + s2) % 8]
                data = (s1, s2)
            if perm and clearance((t, d, kind, data, perm)) >= 92: break          # no cup may pass through another
        else: raise SystemExit(f'no clean move at {t:.1f}s ({kind})')
        moves.append((t, d, kind, data, perm))
        gold = perm.get(gold, gold); t += d + 0.04
    return moves, start, gold

def ring_point(ring, s, roundness, radius):
    n = len(ring); i = int(np.floor(s)); u = s - i
    square = slot(ring[i % n]) * (1 - u) + slot(ring[(i + 1) % n]) * u
    ang = -3 * np.pi / 4 + 2 * np.pi * s / n
    circle = CENTRE + np.array([np.cos(ang), np.sin(ang)]) * radius * np.array([1.0, 0.95])
    return square * (1 - roundness) + circle * roundness

def move_pos(move, s, u):
    """Position of the cup that began this move in slot s."""
    _, _, kind, data, perm = move
    e = smooth(u)
    if s not in perm: return slot(s)
    if kind == 'pairs':
        for a, b, side in data:
            if s in (a, b):
                p, q = slot(s), slot(perm[s]); v = slot(b) - slot(a); n = np.array([-v[1], v[0]]) / np.linalg.norm(v)
                return p + (q - p) * e + n * np.sin(np.pi * e) * (62 if np.linalg.norm(v) < 300 else 100) * side * (1 if s == a else -1)
    if kind == 'spin':
        cells, c, ang = data; a = ang * e; v = slot(s) - c
        v = np.array([v[0], v[1] / 0.947])
        v = np.array([np.cos(a) * v[0] - np.sin(a) * v[1], np.sin(a) * v[0] + np.cos(a) * v[1]])
        return c + v * np.array([1, 0.947])
    ring, step, radius = (RING1, data[0], 415) if s in RING1 else (RING2, data[1], 215)
    roundness = smooth(min(u, 1 - u) / 0.24)
    return ring_point(ring, ring.index(s) + step * smooth((u - 0.12) / 0.76), roundness, radius)

def clearance(move):
    """Smallest distance between any two cups during a move."""
    worst = 1e9
    for u in np.linspace(0, 1, 49):
        p = np.array([move_pos(move, s, u) for s in range(25)])
        d = np.linalg.norm(p[:, None] - p[None], axis=2) + np.eye(25) * 1e9
        worst = min(worst, d.min())
    return worst
MOVES, START, ANSWER = make_moves()

def state(t):
    """[(cup id, position)] at time t. Cup id = its slot at the start."""
    where = list(range(25))                                     # where[id] = slot
    for m in MOVES:
        t0, d = m[0], m[1]
        if t >= t0 + d: where = [m[4].get(s, s) for s in where]
        elif t > t0: return [(i, move_pos(m, where[i], (t - t0) / d)) for i in range(25)], where
        else: break
    return [(i, slot(where[i])) for i in range(25)], where

# ---------- art ----------
def font(size, w='ExtraBold'):
    p = f'/usr/share/fonts/opentype/inter/InterDisplay-{w}.otf'
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default(size)

def cup_sprite(scale):
    S = 4; w, h = int(150 * scale), int(190 * scale); Wc, Hc = w * S, h * S
    yy, xx = np.mgrid[0:Hc, 0:Wc].astype(f32); x = (xx - Wc / 2) / (Wc / 2); y = yy / Hc
    top_y, bot_y, rt, rb = 0.17, 0.84, 0.50, 0.82
    half = rt + (rb - rt) * np.clip((y - top_y) / (bot_y - top_y), 0, 1)
    body = (np.abs(x) <= half) & (y >= top_y) & (y <= bot_y)
    body |= ((x / rb) ** 2 + ((y - bot_y) / 0.11) ** 2 <= 1) & (y >= bot_y)
    q = np.clip(x / np.maximum(half, 1e-3), -1, 1)
    shade = 0.20 + 0.62 * np.clip(np.cos((q + 0.35) * 1.35), 0, 1) + 0.55 * np.exp(-((q + 0.52) / 0.09) ** 2) + 0.20 * np.exp(-((q - 0.78) / 0.07) ** 2)
    red = np.array((0.86, 0.09, 0.14), f32)
    col = red * shade[..., None] + np.exp(-((q + 0.52) / 0.07) ** 2)[..., None] * 0.35
    band = np.abs(y - (bot_y - 0.10) - 0.045 * q * q) < 0.022
    col[band] = (np.array((0.98, 0.78, 0.32), f32) * (0.35 + 0.8 * shade[band, None]))
    rgba = np.zeros((Hc, Wc, 4), f32); rgba[body, :3] = col[body]; rgba[body, 3] = 1
    lip = ((x / (rb * 1.04)) ** 2 + ((y - bot_y) / 0.115) ** 2 <= 1) & ~(((x / (rb * 0.97)) ** 2 + ((y - bot_y + 0.012) / 0.095) ** 2) <= 1) & (y > bot_y)
    rgba[lip, :3] = np.array((0.98, 0.83, 0.55), f32); rgba[lip, 3] = 1
    top = (x / rt) ** 2 + ((y - top_y) / 0.085) ** 2 <= 1
    lit = np.clip(1.02 - 0.45 * np.hypot(x / rt + 0.35, (y - top_y) / 0.085 + 0.3), 0.45, 1)
    rgba[top, :3] = np.array((1.0, 0.92, 0.80), f32) * lit[top, None]; rgba[top, 3] = 1
    im = Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8), 'RGBA').resize((w, h), Image.LANCZOS)
    return im
SPRITES = {}
def sprite(y):
    k = round(0.90 + 0.16 * (y - 610) / 712, 2)
    if k not in SPRITES: SPRITES[k] = cup_sprite(k)
    return SPRITES[k]

def ball():
    s = 400; yy, xx = np.mgrid[0:s, 0:s].astype(f32); x, y = (xx - s / 2) / (s / 2 - 2), (s / 2 - yy) / (s / 2 - 2)
    d = x * x + y * y; z = np.sqrt(np.clip(1 - d, 0, 1))
    lamb = np.clip(-0.45 * x + 0.6 * y + 0.66 * z, 0, 1)
    col = np.array((1.0, 0.72, 0.16), f32) * (0.3 + 0.85 * lamb)[..., None] + (lamb ** 30)[..., None] * 0.8
    rgba = np.dstack([np.clip(col, 0, 1), (d <= 1).astype(f32)])
    return Image.fromarray((rgba * 255).astype(np.uint8), 'RGBA').resize((66, 66), Image.LANCZOS)
BALL = ball()

def background():
    r = np.random.default_rng(8)
    yy, xx = np.mgrid[0:H, 0:W].astype(f32)
    light = np.exp(-(((xx - 540) / 640) ** 2 + ((yy - 950) / 760) ** 2))[..., None]
    grain = r.normal(0, 1, (H, W, 1)).astype(f32)
    soft = np.asarray(Image.fromarray(r.normal(0, 1, (H // 8, W // 8)).astype(f32), 'F').resize((W, H), Image.BICUBIC), f32)[..., None]
    bg = np.array((0.035, 0.012, 0.070), f32) + light * np.array((0.135, 0.045, 0.215), f32)
    bg = bg * (1 + 0.07 * grain + 0.05 * soft)
    return Image.fromarray((np.clip(bg, 0, 1) * 255).astype(np.uint8))
BG = background()
yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(f32) * 4
spread = 110 + yy * 0.27
BEAM = (np.exp(-((xx - 540) / spread) ** 2) * np.clip(yy / 250, 0, 1) * np.clip((1650 - yy) / 700, 0, 1))[..., None].astype(f32)
yf, xf = np.mgrid[0:H, 0:W].astype(f32)
VIG = (1 - 0.34 * np.clip(((xf / W - 0.5) ** 2 + (yf / H - 0.5) ** 2) * 2.3 - 0.12, 0, 1))[..., None]
del yy, xx, yf, xf

def text(d, y, s, f, fill, x=540): d.text((x, y), s, font=f, fill=fill, anchor='mm')

def draw(f):
    t = f / FPS
    im = BG.copy()
    cups, where = state(t)
    lift_id, lift = None, 0.0
    if t < COUNT: lift_id, lift = START, smooth((t - SHOW) / 0.45) * smooth((COUNT - 0.2 - t) / 0.45)
    if t >= REVEAL: lift_id, lift = START, smooth((t - REVEAL) / 0.6)
    order = sorted(cups, key=lambda c: c[1][1])
    sh = Image.new('L', (W, H)); sd = ImageDraw.Draw(sh)
    for _, p in order: sd.ellipse([p[0] - 68, p[1] + 34, p[0] + 92, p[1] + 90], fill=170)
    im.paste((4, 0, 10), (0, 0), sh.filter(ImageFilter.GaussianBlur(11)))
    glow = Image.new('RGB', (W, H))
    for i, p in order:
        spr = sprite(p[1]); w, h = spr.size; up = 0
        if i == lift_id and lift > 0:
            up = int(105 * lift)
            bx, by = int(p[0]), int(p[1] + 40)
            ImageDraw.Draw(glow).ellipse([bx - 55, by - 40, bx + 55, by + 50], fill=(int(150 * lift), int(100 * lift), 8))
            im.paste(BALL, (bx - 33, by - 33), BALL)
        x0, y0 = int(round(p[0] - w / 2)), int(round(p[1] - h * 0.60)) - up
        im.paste(spr, (x0, y0), spr)
        if t >= ASK:
            a = smooth((t - ASK - 0.02 * where[i]) / 0.3)
            if a > 0.05:
                d = ImageDraw.Draw(im); cy = p[1] + 14 - up
                d.ellipse([p[0] - 30, cy - 30, p[0] + 30, cy + 30], fill=(24, 6, 36))
                text(d, cy, str(where[i] + 1), font(36), (255, 236, 200), p[0])
    d = ImageDraw.Draw(im)
    a, b = 'FOLLOW THE ', 'GOLD'; fo = font(92, 'Black'); wa, wb = d.textlength(a, font=fo), d.textlength(b, font=fo)
    d.text((540 - (wa + wb) / 2, 215), a, font=fo, fill=(248, 240, 255), anchor='lm')
    d.text((540 - (wa + wb) / 2 + wa, 215), b, font=fo, fill=(255, 196, 56), anchor='lm')
    text(d, 300, '25 CUPS  •  1 BALL  •  DON\'T BLINK', font(34, 'SemiBold'), (188, 168, 220))
    if COUNT <= t < GO:
        k = int((t - COUNT) / 0.6); frac = (t - COUNT) % 0.6 / 0.6
        text(d, 1580, ['3', '2', '1'][min(k, 2)], font(int(190 - 50 * smooth(frac * 2)), 'Black'), (255, 255, 255))
    elif GO <= t < END:
        left = END - t; col = (255, 196, 56) if left <= 5 else (255, 255, 255)
        text(d, 1500, 'KEEP WATCHING', font(27, 'Bold'), (170, 150, 205))
        text(d, 1562, f'{int(np.ceil(left))}s', font(68, 'Black'), col)
        d.rounded_rectangle([340, 1620, 740, 1630], 5, fill=(58, 34, 92))
        d.rounded_rectangle([340, 1620, 340 + max(10, 400 * left / (END - GO)), 1630], 5, fill=(255, 196, 56))
    elif ASK <= t < REVEAL:
        text(d, 1525, 'WHERE IS IT?', font(72, 'Black'), (255, 255, 255))
        text(d, 1596, 'Comment the cup number', font(36, 'Medium'), (200, 182, 232))
        d.rounded_rectangle([340, 1645, 740, 1655], 5, fill=(58, 34, 92))
        d.rounded_rectangle([340, 1645, 340 + max(10, 400 * (REVEAL - t) / (REVEAL - ASK)), 1655], 5, fill=(255, 196, 56))
    elif t >= REVEAL + 0.35:
        text(d, 1525, f'IT\'S CUP {ANSWER + 1}', font(82, 'Black'), (255, 196, 56))
        text(d, 1600, 'Did you keep up?', font(36, 'Medium'), (200, 182, 232))
    d.rounded_rectangle([415, 1736, 665, 1804], 15, fill=(255, 172, 20))           # TezFilmz badge
    text(d, 1771, 'TezFilmz', font(44), (26, 14, 4))
    # bloom, haze, grade
    a = np.asarray(im, f32) / 255
    hot = np.clip((a.max(axis=2, keepdims=True) - 0.70) / 0.30, 0, 1) * a
    small = Image.fromarray((np.clip(hot + np.asarray(glow, f32) / 255, 0, 1) * 255).astype(np.uint8)).resize((W // 4, H // 4), Image.BILINEAR)
    blur = sum(np.asarray(small.filter(ImageFilter.GaussianBlur(r)), f32) * k for r, k in ((2, 0.20), (8, 0.22), (26, 0.30))) / 255
    drift = 1 + 0.08 * np.sin(t * 0.8)
    haze = blur + BEAM * np.array((0.085, 0.065, 0.125), f32) * drift
    haze = np.asarray(Image.fromarray((np.clip(haze, 0, 1) * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), f32) / 255
    a = 1 - (1 - a) * (1 - haze)
    a = a + 0.16 * (a * a * (3 - 2 * a) - a)
    lum = a @ np.array([0.2126, 0.7152, 0.0722], f32)
    a += ((1 - lum) ** 2)[..., None] * np.array([-0.006, -0.004, 0.018], f32) + (lum ** 2)[..., None] * np.array([0.025, 0.008, -0.02], f32)
    return (np.clip(a * VIG, 0, 1) * 255 + 0.5).astype(np.uint8)

def audio():
    SR = 48000; n = int(DUR * SR); x = np.zeros((n, 2)); r = np.random.default_rng(5)
    def add(t, s, pan=0.0):
        i = int(t * SR); s = s[:max(0, n - i)]
        x[i:i + len(s), 0] += s * min(1, 1 - pan); x[i:i + len(s), 1] += s * min(1, 1 + pan)
    def tt(d): return np.arange(int(d * SR)) / SR
    def tone(f, d, dec, h2=0.25):
        t = tt(d); return (np.sin(2 * np.pi * f * t) + h2 * np.sin(4 * np.pi * f * t)) * np.minimum(1, t / 0.004) * np.exp(-t / dec)
    def whoosh(d):
        m = int(d * SR); X = np.fft.rfft(r.standard_normal(m)); fr = np.fft.rfftfreq(m, 1 / SR)
        X *= (1 - 1 / (1 + (fr / 400) ** 4)) / (1 + (fr / 2200) ** 4)
        s = np.fft.irfft(X, m); return s / (np.abs(s).max() + 1e-9) * np.sin(np.pi * np.linspace(0, 1, m)) ** 2
    add(SHOW, 0.3 * tone(880, 0.8, 0.25)); add(SHOW + 0.12, 0.25 * tone(1318.5, 0.8, 0.25))
    for k in range(3): add(COUNT + 0.6 * k, 0.35 * tone(523.25, 0.3, 0.08))
    add(GO, 0.4 * tone(1046.5, 0.5, 0.16))
    for t0, d, kind, data, perm in MOVES:                   # every sound belongs to cups on screen, panned to where they are
        movers = [slot(k)[0] for k, v in perm.items() if v != k]
        pan = float(np.clip((np.mean(movers) - 540) / 420, -0.8, 0.8))
        add(t0, 0.20 * whoosh(d), pan)
        add(t0 + d - 0.02, 0.24 * tone(190, 0.12, 0.022, 0.6), float(np.clip((slot(max(perm, key=lambda k: perm[k] != k))[0] - 540) / 420, -0.8, 0.8)))
    add(COUNT - 0.22, 0.3 * tone(170, 0.14, 0.03, 0.6), float((slot(START)[0] - 540) / 420))          # the first cup lands
    for k in range(5): add(END - 5 + k, 0.22 * tone(1568, 0.15, 0.035))
    add(ASK, 0.3 * tone(659.3, 0.7, 0.22))
    for k, f0 in enumerate((523.25, 659.3, 783.99, 1046.5)): add(REVEAL + 0.1 * k, 0.3 * tone(f0, 1.6, 0.5))
    x = np.tanh(x * 1.1)
    with wave.open('renders/raw.wav', 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 30000).astype('<i2').tobytes())
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'renders/raw.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000', 'renders/mix.wav'], check=True)

if __name__ == '__main__':
    print('moves', len(MOVES), 'answer', ANSWER + 1, flush=True)
    if '--still' in sys.argv:
        for t in map(float, sys.argv[sys.argv.index('--still') + 1:]):
            Image.fromarray(draw(int(t * FPS))).save(f'renders/{t:05.2f}.png')
        sys.exit()
    audio()
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
        '-i', 'renders/mix.wav', '-c:v', 'libx264', '-preset', 'medium', '-crf', '22', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
        '-movflags', '+faststart', '-shortest', 'out/cup-shuffle.mp4'], stdin=subprocess.PIPE)
    with Pool(2) as pool:
        for i, frame in enumerate(pool.imap(draw, range(N), chunksize=3)):
            enc.stdin.write(frame.tobytes())
            if i % 150 == 0: print(f'frame {i}/{N}', flush=True)
    enc.stdin.close(); assert enc.wait() == 0
    print('ALL DONE')
