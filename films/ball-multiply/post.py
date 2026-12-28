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
    col = np.array([246, 232, 196]) * (1 - heat) + np.array([255, 74, 56]) * heat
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
    sys.path.insert(0, '../shared'); import asmr
    asmr.make(D['events'], DUR, 'audio/mix.wav')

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
