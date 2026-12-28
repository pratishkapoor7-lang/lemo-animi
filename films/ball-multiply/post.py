"""Trails, bloom, colour grade, counter, synthesized sound -> out/ball-multiply.mp4. python post.py [--still F ...]"""
import os, sys, subprocess, wave, glob
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from common import *
os.chdir(os.path.dirname(os.path.abspath(__file__)))
OW, OH = 1080, 1920; K = OW / W
D = np.load('renders/sim.npz'); counts, spawns = D['counts'], D['spawns']
def font(size):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf', '/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf'):
        if os.path.exists(p): return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)
BIG, SMALL = font(120), font(25)
yy, xx = np.mgrid[0:OH, 0:OW].astype(np.float32)
VIG = (1 - 0.3 * np.clip(((xx / OW - 0.5) ** 2 + ((yy - CY * K) / OH) ** 2) * 2.4 - 0.1, 0, 1))[..., None]
HAZE = (np.exp(-(((xx - CX * K) ** 2 + (yy - CY * K) ** 2) / (R * K * 1.15) ** 2))[..., None] * np.array([0.018, 0.016, 0.04])).astype(np.float32)
del xx, yy

def counter(a, f):
    t = f / FPS; n = int(counts[f])
    heat = float(np.clip((n - 1400) / 1300, 0, 1))
    col = np.array([240, 240, 248]) * (1 - heat) + np.array([255, 74, 56]) * heat
    layer = Image.new('RGB', (OW, OH)); d = ImageDraw.Draw(layer)
    d.text((CX * K, 188 * K), f'{n:,}', font=BIG, fill=tuple(int(v) for v in col), anchor='mm')
    d.text((CX * K, 264 * K), 'LIMIT 3,000', font=SMALL, fill=tuple(int(v) for v in (col * 0.5)), anchor='mm')
    return np.maximum(a, np.asarray(layer, np.float32) / 255)

trail = None
def finish(f):
    global trail
    a = np.asarray(Image.open(f'renders/frames/{f:05d}.png').convert('RGB').resize((OW, OH), Image.BICUBIC), np.float32) / 255
    trail = a if trail is None else np.maximum(a, trail * 0.5 - 0.02)      # short motion trails
    a = counter(trail, f)
    hot = np.clip((a.max(axis=2, keepdims=True) - 0.45) / 0.55, 0, 1) * a
    small = Image.fromarray((hot * 255).astype(np.uint8)).resize((OW // 4, OH // 4), Image.BILINEAR)
    glow = sum(np.asarray(small.filter(ImageFilter.GaussianBlur(r)).resize((OW, OH), Image.BILINEAR), np.float32) * w
               for r, w in ((2, 0.55), (8, 0.4), (26, 0.45))) / 255
    a = 1 - (1 - a) * (1 - np.clip(glow, 0, 1))
    a = a + HAZE
    a = a + 0.16 * (a * a * (3 - 2 * a) - a)
    a = a * VIG
    if BURST <= f / FPS < BURST + 0.25: a = a + (1 - (f / FPS - BURST) / 0.25) * 0.55          # burst flash
    return (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)

def audio():
    SR = 48000; n = int(DUR * SR); x = np.zeros(n); rng = np.random.default_rng(3)
    def add(t, s):
        i = int(t * SR); s = s[:max(0, n - i)]; x[i:i + len(s)] += s
    def tone(f, d, dec, harm=(1, .3, .1)):
        t = np.arange(int(d * SR)) / SR
        return sum(a * np.sin(2 * np.pi * f * (k + 1) * t) for k, a in enumerate(harm)) * np.minimum(1, t / 0.003) * np.exp(-t / dec)
    def noise(d, cutoff, dec):
        X = np.fft.rfft(rng.standard_normal(int(d * SR))); fr = np.fft.rfftfreq(int(d * SR), 1 / SR)
        s = np.fft.irfft(X / (1 + (fr / cutoff) ** 4), int(d * SR)); s /= np.abs(s).max() + 1e-9
        return s * np.exp(-np.arange(len(s)) / SR / dec)
    scale = [523.25, 587.33, 659.25, 783.99, 880.0, 1046.5, 1174.7, 1318.5, 1568.0, 1760.0]
    last = -1.0
    for t, c in spawns:                                   # a marimba plink as balls split, at most 14 a second
        if t - last < 0.07: continue
        last = t; i = int(np.interp(np.log(c), [0, np.log(3000)], [0, len(scale) - 1]))
        add(t, 0.20 * tone(scale[max(0, i - int(rng.integers(0, 3)))], 0.35, 0.09))
    bounce = 0.0
    off, V = D['off'], D['vel']
    for f in range(1, int(8 * FPS)):                       # the lone ball's taps against the ring
        if counts[f] == 1 and np.linalg.norm(V[off[f]] - V[off[f - 1]]) > 120 and f / FPS - bounce > 0.2:
            bounce = f / FPS; add(bounce, 0.3 * tone(392, 0.5, 0.12))
    for c in CLAPS:                                        # pistons closing
        if c < BURST: add(c - 0.03, 0.7 * noise(0.5, 260, 0.09) + 0.5 * tone(70, 0.5, 0.14, (1, .2))); add(c, 0.18 * noise(0.2, 3500, 0.03))
    t = np.arange(n) / SR
    rise = np.clip((t - 38) / (BURST - 38), 0, 1) * (t < BURST)
    x += 0.16 * rise ** 2 * np.sin(2 * np.pi * np.cumsum(55 + 110 * rise ** 2) / SR) + 0.03 * np.sin(2 * np.pi * 55 * t) * (t < BURST)
    add(BURST, 0.95 * noise(1.6, 900, 0.35) + 0.8 * tone(48, 1.4, 0.5, (1, .15)))
    add(RESET + 0.1, 0.25 * tone(1046.5, 0.6, 0.2))
    x = np.tanh(x * 1.1)
    with wave.open('audio/raw.wav', 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 30000).astype('<i2').tobytes())
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'audio/raw.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,pan=stereo|c0=c0|c1=c0',
                    'audio/mix.wav'], check=True)

if __name__ == '__main__':
    if '--still' in sys.argv:
        for f in map(int, sys.argv[sys.argv.index('--still') + 1:]):
            trail = None; Image.fromarray(finish(f)).save(f'renders/post_{f}.png')
        sys.exit()
    missing = [f for f in range(N) if not os.path.exists(f'renders/frames/{f:05d}.png')]
    if missing: sys.exit(f'missing {len(missing)} frames, first {missing[:5]}')
    audio()
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OW}x{OH}', '-r', str(FPS), '-i', '-',
        '-i', 'audio/mix.wav', '-c:v', 'libx264', '-preset', 'medium', '-crf', '21', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
        '-movflags', '+faststart', '-shortest', 'out/ball-multiply.mp4'], stdin=subprocess.PIPE)
    for f in range(N): p.stdin.write(finish(f).tobytes())
    p.stdin.close(); assert p.wait() == 0
    print('done')
