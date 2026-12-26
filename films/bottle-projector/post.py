"""Captions + step chips on upscaled frames, synthesized music/sfx under the voiceover, encode.
python post.py [--english] [--frames-only T ...]
The default voiceover and captions are Hinglish (place_hinglish.py); --english gives the first version."""
import json, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import timeline
R = os.path.dirname(os.path.abspath(__file__)); os.chdir(R)
W, H, FPS = 1080, 1920, timeline.FPS
N = round(timeline.SHOTS['s09'][1] * FPS)
FD = '/usr/share/fonts/opentype/inter/'
BIG = ImageFont.truetype(FD + 'InterDisplay-ExtraBold.otf' if os.path.exists(FD + 'InterDisplay-ExtraBold.otf') else FD + 'Inter-ExtraBold.otf', 84)
CHIP = ImageFont.truetype(FD + 'Inter-Bold.otf', 34)
AMBER = (255, 190, 55)
EN = '--english' in sys.argv
if EN: sys.argv.remove('--english')
words = json.load(open('audio/words.json' if EN else 'audio/words_hinglish.json'))
VO = 'audio/vo.mp3' if EN else 'audio/vo_hinglish.wav'
OUT = 'out/bottle-projector.mp4' if EN else 'out/bottle-projector-hinglish-fx.mp4'

def phrases():
    out, cur = [], []
    for w in words:
        if cur and (len(cur) >= 3 or cur[-1][0][-1] in '.,!' or len(' '.join(x[0] for x in cur + [w])) > 18 or w[1] - cur[-1][2] > 0.3):
            out.append(cur); cur = []
        cur.append(w)
    out.append(cur); return out
PH = phrases()
STEPS = [(2.3, 18.8, 1, 'MAKE THE LENS'), (18.8, 27.95, 2, 'BUILD THE BOX'), (27.95, 35.1, 3, 'PREP THE PHONE'), (35.1, 41.8, 4, 'PROJECT')]

def overlay(im, t):
    layer = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(layer)
    for a, b, n, label in STEPS:
        if a <= t < b:
            k = min(1, (t - a) / 0.3); y = int(120 - 30 * (1 - k)**2)
            tw = d.textlength(label, font=CHIP); bw = tw + 118; x = (W - bw) / 2
            d.rounded_rectangle([x, y, x + bw, y + 70], 35, fill=(8, 14, 20, int(175 * k)))
            d.ellipse([x + 10, y + 10, x + 60, y + 60], fill=AMBER + (int(255 * k),))
            d.text((x + 35, y + 35), str(n), font=CHIP, fill=(20, 12, 0, int(255 * k)), anchor='mm')
            d.text((x + 78, y + 35), label, font=CHIP, fill=(255, 255, 255, int(255 * k)), anchor='lm')
    for i, p in enumerate(PH):
        start = p[0][1] - 0.04
        end = min(p[-1][2] + 0.45, PH[i + 1][0][1] - 0.04 if i + 1 < len(PH) else 1e9)
        if start <= t < end:
            gap = 22
            widths = [d.textlength(w[0].upper(), font=BIG) for w in p]
            total = sum(widths) + gap * (len(p) - 1); font = BIG
            if total > W - 100:
                font = font.font_variant(size=int(84 * (W - 100) / total))
                widths = [d.textlength(w[0].upper(), font=font) for w in p]; total = sum(widths) + gap * (len(p) - 1)
            x = (W - total) / 2; y = 1440 + 22 * max(0, 1 - (t - start) / 0.12)
            sh = Image.new('RGBA', (W, H)); sd = ImageDraw.Draw(sh); sx = x
            for w, wd in zip(p, widths):
                sd.text((sx, y + 7), w[0].upper(), font=font, fill=(0, 0, 0, 200), anchor='lm', stroke_width=10, stroke_fill=(0, 0, 0, 200)); sx += wd + gap
            layer = Image.alpha_composite(layer, sh.filter(ImageFilter.GaussianBlur(9))); d = ImageDraw.Draw(layer)
            for j, (w, wd) in enumerate(zip(p, widths)):
                nxt = p[j + 1][1] if j + 1 < len(p) else end
                on = w[1] - 0.04 <= t < nxt
                d.text((x, y), w[0].upper(), font=font, fill=AMBER if on else (255, 255, 255), anchor='lm', stroke_width=5, stroke_fill=(12, 10, 8)); x += wd + gap
    return Image.alpha_composite(im.convert('RGBA'), layer).convert('RGB')

FRAMES = os.environ.get('FRAMES', 'renders/frames')      # other frame folder / output name: env overrides
OUT = os.environ.get('OUT', OUT)

def bloom_grade(im):
    """Glow around bright emitters, then a gentle filmic grade (S-curve, teal shadows, warm highlights, vignette)."""
    a = np.asarray(im, np.float32) / 255
    hot = np.clip((a.max(axis=2, keepdims=True) - 0.72) / 0.28, 0, 1) * a
    small = Image.fromarray((hot * 255).astype(np.uint8)).resize((W // 4, H // 4), Image.BILINEAR)
    glow = sum(np.asarray(small.filter(ImageFilter.GaussianBlur(r)).resize((W, H), Image.BILINEAR), np.float32) for r in (4, 14, 34)) / (3 * 255)
    a = 1 - (1 - a) * (1 - np.clip(glow * 0.85, 0, 1))
    a = a + 0.22 * (a * a * (3 - 2 * a) - a)
    lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    lo = ((1 - lum) ** 2)[..., None]; hi = (lum ** 2)[..., None]
    a += lo * np.array([-0.022, 0.004, 0.028], np.float32) + hi * np.array([0.028, 0.008, -0.022], np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    a *= (1 - 0.22 * np.clip(((xx / W - 0.5) ** 2 + (yy / H - 0.5) ** 2) * 2.2 - 0.15, 0, 1))[..., None]
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))

def finish(f):
    im = Image.open(f'{FRAMES}/{f:05d}.png').convert('RGB').resize((W, H), Image.LANCZOS)
    im = im.filter(ImageFilter.UnsharpMask(1.6, 55, 2))
    return overlay(bloom_grade(im), f / FPS)

def audio():
    SR = 48000; dur = N / FPS; n = int(dur * SR); rng = np.random.default_rng(1)
    mus = np.zeros(n); sfx = np.zeros(n)
    def add(buf, t, x):
        i = int(t * SR); x = x[:max(0, n - i)]; buf[i:i + len(x)] += x
    def tone(f, d, att, dec, harm=(1, .25, .08)):
        t = np.arange(int(d * SR)) / SR
        x = sum(a * np.sin(2 * np.pi * f * (k + 1) * t) for k, a in enumerate(harm))
        return x * np.minimum(1, t / att) * np.exp(-t / dec) * np.minimum(1, (d - t) / 0.05)
    note = lambda m: 440 * 2 ** ((m - 69) / 12)
    chords = [(50, 57, 62, 66, 69), (47, 54, 59, 62, 66), (43, 50, 55, 59, 62), (45, 52, 57, 61, 64)]
    beat = 60 / 96
    for bar in range(int(dur / (4 * beat)) + 1):
        c = chords[bar % 4]; t0 = bar * 4 * beat
        for m in c[:3]: add(mus, t0, 0.10 * tone(note(m), 4 * beat + 0.4, 0.5, 4.0, (1, .15)))
        add(mus, t0, 0.22 * tone(note(c[0] - 12), 2 * beat, 0.01, 0.7))
        for k, idx in enumerate((2, 3, 4, 3, 2, 4, 3, 4)):
            add(mus, t0 + k * beat / 2, 0.075 * tone(note(c[idx] + 12), 0.6, 0.004, 0.16))
    def noise(d, lo, hi, env):
        x = rng.standard_normal(int(d * SR)); X = np.fft.rfft(x); fr = np.fft.rfftfreq(len(x), 1 / SR)
        X *= np.exp(-((np.log(fr + 1) - np.log(np.sqrt(lo * hi))) / (np.log(hi / lo) / 2)) ** 2)
        x = np.fft.irfft(X, len(x)); x /= np.abs(x).max() + 1e-9; return x * env(np.linspace(0, 1, len(x)))
    bell = lambda u: np.sin(np.pi * u) ** 2
    for s, (a, b) in timeline.SHOTS.items():
        if a > 0: add(sfx, a - 0.18, 0.16 * noise(0.36, 300, 4000, bell))
    for t, d, lo, hi, g in [(2.5, 1.5, 2500, 6000, .05), (4.1, 1.5, 2500, 6000, .05), (6.4, 1.2, 1500, 5000, .07), (9.8, 1.4, 150, 900, .06),
                            (14.15, 1.55, 500, 3000, .13), (15.9, .5, 150, 900, .08), (20.7, 1.5, 900, 3500, .09), (24.5, 1.5, 700, 3000, .08)]:
        add(sfx, t, g * noise(d, lo, hi, lambda u: np.minimum(1, np.minimum(u, 1 - u) * 8) * (0.7 + 0.3 * np.sin(u * 37))))
    for t in (7.8, 10.0 - 0.4, 16.9, 20.4, 23.6, 33.7): add(sfx, t, 0.12 * tone(880, 0.25, 0.002, 0.06))
    for t in (30.2, 31.5): add(sfx, t, 0.12 * tone(1500, 0.12, 0.001, 0.025))
    add(sfx, 35.55, 0.7 * noise(0.06, 800, 5000, lambda u: np.exp(-u * 8)))
    for k, m in enumerate((74, 78, 81, 86)):
        add(sfx, 41.2 + k * 0.07, 0.10 * tone(note(m), 1.6, 0.005, 0.5))
        add(sfx, 16.95 + k * 0.07, 0.07 * tone(note(m), 1.2, 0.005, 0.35))
    mus *= np.minimum(1, np.arange(n) / SR / 0.3) * np.minimum(1, (dur - np.arange(n) / SR) / 1.5)
    with wave.open('audio/bed.wav', 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(mus * 0.55 + sfx, -1, 1) * 32767).astype('<i2').tobytes())
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', VO, '-i', 'audio/bed.wav', '-filter_complex',
        f'[0]aresample=48000,apad=whole_dur={dur},asplit[v][k];[1][k]sidechaincompress=threshold=0.03:ratio=4:release=350[m];'
        f'[v][m]amix=inputs=2:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000,pan=stereo|c0=c0|c1=c0',
        '-t', str(dur), 'audio/mix.wav'], check=True)

if __name__ == '__main__':
    if '--frames-only' in sys.argv:
        for t in map(float, sys.argv[2:]): finish(int(t * FPS)).save(f'renders/stills/post_{t:.2f}.jpg', quality=90)
        sys.exit()
    missing = [f for f in range(N) if not os.path.exists(f'{FRAMES}/{f:05d}.png')]
    if missing: sys.exit(f'missing {len(missing)} frames, first {missing[:5]}')
    audio()
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
        '-i', 'audio/mix.wav', '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
        '-movflags', '+faststart', '-shortest', OUT], stdin=subprocess.PIPE)
    for f in range(N): p.stdin.write(finish(f).tobytes())
    p.stdin.close(); assert p.wait() == 0
    print('done')
