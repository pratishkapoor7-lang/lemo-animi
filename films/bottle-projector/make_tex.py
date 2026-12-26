"""Original artwork for the phone screen / projected picture."""
from PIL import Image, ImageDraw, ImageFilter
import math, random, os
W, H = 1600, 800; r = random.Random(3)
im = Image.new('RGB', (W, H)); d = ImageDraw.Draw(im)
stops = [(0, (34, 44, 120)), (0.35, (150, 80, 160)), (0.55, (250, 120, 90)), (0.7, (255, 205, 110))]
for y in range(H):
    k = y / H
    for (a, ca), (b, cb) in zip(stops, stops[1:] + [(1.0, (255, 225, 150))]):
        if a <= k <= b:
            f = (k - a) / (b - a); d.line([(0, y), (W, y)], fill=tuple(int(x + (z - x) * f) for x, z in zip(ca, cb))); break
glow = Image.new('L', (W, H), 0); ImageDraw.Draw(glow).ellipse([880, 300, 1220, 640], fill=200)
im = Image.composite(Image.new('RGB', (W, H), (255, 236, 180)), im, glow.filter(ImageFilter.GaussianBlur(70)))
d = ImageDraw.Draw(im); d.ellipse([960, 380, 1140, 560], fill=(255, 248, 215))
def ridge(base, amp, col, seed):
    q = random.Random(seed); pts = [(0, H)]; y = base
    for x in range(0, W + 40, 40):
        y = base + math.sin(x / 190 + seed) * amp + q.uniform(-amp, amp) * 0.45; pts.append((x, y))
    d.polygon(pts + [(W, H)], fill=col)
ridge(520, 90, (150, 74, 128), 2); ridge(600, 70, (94, 46, 100), 5); ridge(690, 45, (38, 24, 56), 9)
for _ in range(90):
    x = r.randrange(W); y = r.randrange(700, 790); h = r.randrange(30, 90)
    d.polygon([(x, y - h), (x - h // 4, y), (x + h // 4, y)], fill=(18, 12, 30))
d.rectangle([0, 775, W, H], fill=(18, 12, 30))
for x, y in ((420, 230), (480, 260), (545, 215)):
    d.line([(x - 22, y - 10), (x, y), (x + 22, y - 10)], fill=(40, 20, 50), width=6)
os.makedirs('tex', exist_ok=True); im.save('tex/photo.png'); im.rotate(180).save('tex/photo_flip.png')
