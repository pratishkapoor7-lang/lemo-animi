"""Captions + step chips on upscaled frames, synthesized music/sfx under the voiceover, encode.
python post.py [--frames-only T ...]"""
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
words = json.load(open('audio/words.json'))

def phrases():
    out, cur = [], []
    for w in words:
        if cur and (len(cur) >= 3 or cur[-1][0][-1] in '.,!' or len(' '.join(x[0] for x in cur + [w])) > 18 or w[1] - cur[-1][2] > 0.3):
            out.append(cur); cur = []
        cur.append(w)
    out.append(cur); return out
PH = phrases()
# (start, end, number, lines)
S = timeline.SHOTS
STEPS = [(*S['s03'], 1, ('TAKE OFF THE CASE', 'LAY IT FLAT')), (*S['s04'], 2, ('ADD ONE DROP',)),
         (*S['s05'], 3, ('FLIP IT',)), (*S['s06'], 4, ('FOCUS',))]
CUTS = (30.0, 32.4, 34.7, 37.0)     # s07 payoff; pixels last
LABELS = [(30.0, 32.4, 'LEAF VEINS'), (32.4, 34.7, 'SALT CRYSTALS'), (34.7, 37.0, 'FABRIC'), (37.0, S['s07'][1], 'SCREEN PIXELS')]
LABEL_Y = 1280                      # caption band is about 1390..1490

def overlay(im, t):
    layer = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(layer)
    for a, b, n, lines in STEPS:
        if a <= t < b:
            k = min(1, (t - a) / 0.3); y = int(170 - 30 * (1 - k)**2)
            h = 70 + 42 * (len(lines) - 1)
            bw = max(d.textlength(s, font=CHIP) for s in lines) + 118; x = (W - bw) / 2
            d.rounded_rectangle([x, y, x + bw, y + h], 35, fill=(8, 14, 20, int(175 * k)))
            cy = y + h / 2
            d.ellipse([x + 10, cy - 25, x + 60, cy + 25], fill=AMBER + (int(255 * k),))
            d.text((x + 35, cy), str(n), font=CHIP, fill=(20, 12, 0, int(255 * k)), anchor='mm')
            for i, s in enumerate(lines):
                d.text((x + 78, y + 35 + 42 * i), s, font=CHIP, fill=(255, 255, 255, int(255 * k)), anchor='lm')
    for a, b, label in LABELS:
        if a <= t < b:
            k = min(1, (t - a) / 0.15); y = LABEL_Y + 18 * (1 - k)**2
            bw = d.textlength(label, font=CHIP) + 72; x = (W - bw) / 2
            d.rounded_rectangle([x, y - 35, x + bw, y + 35], 35, fill=(8, 14, 20, int(185 * k)), outline=AMBER + (int(255 * k),), width=3)
            d.text((W / 2, y), label, font=CHIP, fill=(255, 255, 255, int(255 * k)), anchor='mm')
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

def finish(f):
    im = Image.open(f'renders/frames/{f:05d}.png').convert('RGB').resize((W, H), Image.LANCZOS)
    im = im.filter(ImageFilter.UnsharpMask(1.6, 55, 2))
    return overlay(im, f / FPS)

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
    # payoff lift 30-40: brighter chords, octave arpeggio, pulse, on a grid that restarts at each cut
    ends = CUTS[1:] + (40.0,)
    for i, (a, b) in enumerate(zip(CUTS, ends)):
        c = chords[(0, 2, 3, 0)[i]]
        for m in c[1:]: add(mus, a, 0.09 * tone(note(m + 12), b - a + 0.2, 0.03, 3.0, (1, .3, .12)))
        for k in range(int((b - a) / (beat / 2) - 0.2) + 1):
            tk = a + k * beat / 2
            add(mus, tk, 0.085 * tone(note(c[1 + k % 4] + 24), 0.4, 0.003, 0.11))
            if k % 2 == 0:
                tt = np.arange(int(0.22 * SR)) / SR
                add(mus, tk, 0.28 * np.sin(2 * np.pi * np.cumsum(50 + 90 * np.exp(-tt / 0.03)) / SR) * np.exp(-tt / 0.07))
    def noise(d, lo, hi, env):
        x = rng.standard_normal(int(d * SR)); X = np.fft.rfft(x); fr = np.fft.rfftfreq(len(x), 1 / SR)
        X *= np.exp(-((np.log(fr + 1) - np.log(np.sqrt(lo * hi))) / (np.log(hi / lo) / 2)) ** 2)
        x = np.fft.irfft(X, len(x)); x /= np.abs(x).max() + 1e-9; return x * env(np.linspace(0, 1, len(x)))
    bell = lambda u: np.sin(np.pi * u) ** 2
    for s, (a, b) in timeline.SHOTS.items():
        if a > 0: add(sfx, a - 0.18, 0.16 * noise(0.36, 300, 4000, bell))
    swell = lambda u: np.minimum(1, np.minimum(u, 1 - u) * 8) * (0.7 + 0.3 * np.sin(u * 37))
    def thud(t, g):
        add(sfx, t, g * tone(95, 0.3, 0.003, 0.06, (1, .4))); add(sfx, t, 0.5 * g * noise(0.07, 300, 3000, lambda u: np.exp(-u * 8)))
    def click(t, g): add(sfx, t, g * noise(0.05, 1200, 6000, lambda u: np.exp(-u * 9)))
    def plink(t, g, f=700):   # water drop: fast upward pitch bend
        tt = np.arange(int(0.18 * SR)) / SR
        add(sfx, t, g * np.sin(2 * np.pi * f * (tt + 4 * tt ** 2)) * np.minimum(1, tt / 0.003) * np.exp(-tt / 0.04))
    for d, t, lo, hi, g in [(1.6, 0.4, 2500, 7000, .04),          # s01 leaf rustle
                            (1.2, 9.0, 500, 3000, .12),           # s03 phone flips onto its back
                            (2.4, 15.3, 3000, 8000, .025),        # s04 zoom on the dome
                            (1.8, 18.6, 400, 2500, .10),          # s05 turn over
                            (1.4, 24.3, 700, 3000, .07),          # s06 hover down
                            (0.55, 40.3, 1500, 6000, .11), (0.55, 40.95, 1500, 6000, .11)]:   # s08 wiping
        add(sfx, t, g * noise(d, lo, hi, swell))
    thud(3.3, 0.30); add(sfx, 3.9, 0.10 * tone(2100, 0.5, 0.001, 0.12, (1, .5, .2)))   # s02 phone down, glass
    click(7.6, 0.5); add(sfx, 7.65, 0.09 * noise(0.45, 600, 3500, swell)); thud(10.3, 0.35)   # s03 case off, lands flat
    plink(13.1, 0.20, 500); plink(15.0, 0.30)             # s04 dip, drop lands on lens
    plink(21.0, 0.10, 600)                                # s05 drop hangs
    click(27.9, 0.45)                                     # s06 tap to focus
    for t in (28.4, 28.55): add(sfx, t, 0.11 * tone(1760, 0.12, 0.002, 0.03))
    # s07: riser in, a hit on every cut, pixels biggest
    add(sfx, 29.0, 0.20 * noise(1.0, 800, 8000, lambda u: u ** 3 * np.minimum(1, (1 - u) * 30)))
    add(sfx, 36.0, 0.26 * noise(1.0, 800, 9000, lambda u: u ** 3 * np.minimum(1, (1 - u) * 30)))
    for t, g, m in zip(CUTS, (0.55, 0.45, 0.45, 0.95), (74, 78, 81, 86)):
        thud(t, g); add(sfx, t, 0.22 * g * noise(0.7, 3000, 10000, lambda u: np.exp(-u * 6)))
        add(sfx, t, 0.18 * g * tone(note(m), 1.2, 0.004, 0.35))
    for k, m in enumerate((86, 90, 93, 98)): add(sfx, 37.05 + k * 0.06, 0.09 * tone(note(m), 1.4, 0.004, 0.4))
    add(sfx, 41.55, 0.07 * tone(2400, 0.5, 0.002, 0.12))  # s08 clean glint
    for k, m in enumerate((74, 78, 81, 86)): add(sfx, 43.2 + k * 0.07, 0.10 * tone(note(m), 1.6, 0.005, 0.5))  # s09 CTA
    mus *= np.minimum(1, np.arange(n) / SR / 0.3) * np.minimum(1, (dur - np.arange(n) / SR) / 1.5)
    with wave.open('audio/bed.wav', 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(mus * 0.55 + sfx, -1, 1) * 32767).astype('<i2').tobytes())
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'audio/vo_timed.wav', '-i', 'audio/bed.wav', '-filter_complex',
        f'[0]aresample=48000,apad=whole_dur={dur},asplit[v][k];[1][k]sidechaincompress=threshold=0.03:ratio=4:release=350[m];'
        f'[v][m]amix=inputs=2:normalize=0,loudnorm=I=-15.8:TP=-1.5:LRA=11,aresample=48000,pan=stereo|c0=c0|c1=c0',
        '-t', str(dur), 'audio/mix.wav'], check=True)

if __name__ == '__main__':
    if '--frames-only' in sys.argv:
        os.makedirs('renders/stills', exist_ok=True)
        for t in map(float, sys.argv[2:]): finish(int(t * FPS)).save(f'renders/stills/post_{t:.2f}.jpg', quality=90)
        sys.exit()
    missing = [f for f in range(N) if not os.path.exists(f'renders/frames/{f:05d}.png')]
    if missing: sys.exit(f'missing {len(missing)} frames, first {missing[:5]}')
    os.makedirs('out', exist_ok=True)
    audio()
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
        '-i', 'audio/mix.wav', '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
        '-movflags', '+faststart', '-shortest', 'out/water-drop-microscope.mp4'], stdin=subprocess.PIPE)
    for f in range(N): p.stdin.write(finish(f).tobytes())
    p.stdin.close(); assert p.wait() == 0
    print('done')
