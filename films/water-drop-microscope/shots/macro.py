"""Shared helpers for s07-s09: procedural textures (numpy/PIL, cached in tex/), macro camera, viewfinder card."""
import os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import bpy
from mathutils import Vector, Euler
import lib

LENS = 90.0          # macro camera: at distance D the frame is D*0.4 tall, 9:16


def path(name):
    return os.path.join(lib.TEX, name)


def smooth(a, b, x):
    k = np.clip((x - a) / (b - a), 0, 1)
    return k * k * (3 - 2 * k)


def noise(w, h, cell, seed):
    """0..1 smooth value noise, `cell` = feature size in pixels."""
    r = np.random.default_rng(seed)
    g = (r.random((int(h / cell) + 3, int(w / cell) + 3)) * 255).astype(np.uint8)
    im = Image.fromarray(g).resize((int(g.shape[1] * cell), int(g.shape[0] * cell)), Image.BICUBIC)
    return np.asarray(im, np.float32)[:h, :w] / 255.0


def voronoi_edges(x, y, cell, seed):
    """(F2 - F1) / cell for a jittered grid: ~0 on cell borders."""
    r = np.random.default_rng(seed); n = 97
    jx, jy = r.uniform(0.1, 0.9, (n, n)).astype(np.float32), r.uniform(0.1, 0.9, (n, n)).astype(np.float32)
    u, v = x / cell, y / cell
    iu, iv = np.floor(u).astype(np.int32), np.floor(v).astype(np.int32)
    f1 = np.full(u.shape, 9.0, np.float32); f2 = f1.copy()
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            a, b = (iu + dx) % n, (iv + dy) % n
            d = np.hypot(iu + dx + jx[a, b] - u, iv + dy + jy[a, b] - v).astype(np.float32)
            m = d < f1
            f2 = np.where(m, f1, np.minimum(f2, d)); f1 = np.where(m, d, f1)
    return f2 - f1, f1


# ---------- leaf ----------
LEAF_W, LEAF_H = 3.8, 6.2          # size of the macro leaf patch in scene units
LEAF_PX = (1160, 1892)


def leaf_maps():
    """Returns (colour png path, height array 0..1). Cached."""
    cp, hp = path('s07_leaf.png'), path('s07_leaf_h.png')
    if os.path.exists(cp) and os.path.exists(hp):
        return cp, np.asarray(Image.open(hp), np.float32) / 255.0
    w, h = LEAF_PX; ppu = w / LEAF_W
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    wx = xx + (noise(w, h, 70, 1) - 0.5) * 34; wy = yy + (noise(w, h, 70, 2) - 0.5) * 34

    vein = np.zeros((h, w), np.float32)

    def stroke(pts, w0, w1):
        n = len(pts) - 1
        for i in range(n):
            a, b = np.array(pts[i]) * 1.0, np.array(pts[i + 1]) * 1.0
            wa = (w0 + (w1 - w0) * i / n) * ppu; wb = (w0 + (w1 - w0) * (i + 1) / n) * ppu
            pad = max(wa, wb) + 20
            x0, x1 = int(max(min(a[0], b[0]) - pad, 0)), int(min(max(a[0], b[0]) + pad, w))
            y0, y1 = int(max(min(a[1], b[1]) - pad, 0)), int(min(max(a[1], b[1]) + pad, h))
            if x1 <= x0 or y1 <= y0:
                continue
            px, py = wx[y0:y1, x0:x1] - a[0], wy[y0:y1, x0:x1] - a[1]
            d = b - a; t = np.clip((px * d[0] + py * d[1]) / (d @ d + 1e-6), 0, 1)
            dist = np.hypot(px - d[0] * t, py - d[1] * t)
            width = wa + (wb - wa) * t
            vein[y0:y1, x0:x1] = np.maximum(vein[y0:y1, x0:x1], np.sqrt(np.clip(1 - (dist / width) ** 2, 0, 1)))

    def bez(p0, p1, p2, n=14):
        return [tuple((1 - u) ** 2 * np.array(p0) + 2 * u * (1 - u) * np.array(p1) + u * u * np.array(p2))
                for u in np.linspace(0, 1, n)]

    mid = bez((w * 0.42, h * 1.03), (w * 0.60, h * 0.55), (w * 0.47, -h * 0.03), 40)
    stroke(mid, 0.12, 0.05)
    rng = np.random.default_rng(5)
    for k, i in enumerate(range(2, 38, 3)):
        s = 1 if k % 2 else -1
        bx, by = mid[i]; L = ppu * rng.uniform(1.9, 2.5)
        end = (bx + s * L, by - L * rng.uniform(0.75, 1.0))
        sec = bez((bx, by), (bx + s * L * 0.55, by - L * 0.3), end, 18)
        stroke(sec, 0.055, 0.012)
        for j in range(3, 16, 3):            # side twigs
            sx, sy = sec[j]
            for up in (-1, 1):
                l2 = ppu * rng.uniform(0.3, 0.62)
                e2 = (sx + s * l2 * (0.75 if up < 0 else 0.25) + up * s * l2 * 0.1, sy + up * l2 * 0.75)
                stroke(bez((sx, sy), (sx + s * l2 * 0.4, sy + up * l2 * 0.25), e2, 8), 0.02, 0.006)

    e1, _ = voronoi_edges(wx, wy, ppu * 0.23, 11)
    e2, f = voronoi_edges(wx, wy, ppu * 0.075, 12)
    net1 = 1 - smooth(0.0, 0.11, e1)
    net2 = 1 - smooth(0.0, 0.16, e2)
    height = np.maximum.reduce([vein, net1 * 0.34, net2 * 0.13])
    cells = np.clip(1 - f * 1.25, 0, 1)

    mott = noise(w, h, 190, 3)[..., None]; fine = noise(w, h, 5, 4)[..., None]
    col = np.array([22, 84, 20], np.float32) * (1 - mott) + np.array([66, 142, 28], np.float32) * mott
    col = col + cells[..., None] * np.array([28, 46, 6], np.float32) + (fine - 0.5) * 26
    def over(c, m, rgb):
        m = m[..., None]; return c * (1 - m) + np.array(rgb, np.float32) * m
    col = over(col, net2 * 0.55, (118, 170, 44))
    col = over(col, net1 * 0.8, (158, 198, 62))
    col = over(col, smooth(0.05, 0.6, vein), (196, 218, 96))
    col = over(col, smooth(0.8, 1.0, vein) * 0.5, (228, 236, 150))
    Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).save(cp)
    hm = Image.fromarray((np.clip(height, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))
    hm.save(hp)
    return cp, np.asarray(hm, np.float32) / 255.0


# ---------- soft backdrop ----------
def bokeh(name, base, spots, seed=2, size=(600, 1000)):
    p = path(name)
    if not os.path.exists(p):
        r = np.random.default_rng(seed); w, h = size
        im = Image.new('RGB', size, base); d = ImageDraw.Draw(im)
        for i in range(60):
            x, y, s = r.uniform(0, w), r.uniform(0, h), r.uniform(18, 85)
            d.ellipse((x - s, y - s, x + s, y + s), fill=spots[i % len(spots)])
        im.filter(ImageFilter.GaussianBlur(34)).save(p)
    return p


# ---------- the picture on "another screen" ----------
PIC = (360, 640)
BAND_AT = (0.535, 0.405)      # decorated band on the balloon (x, y-from-top)
PIX_TARGET = (0.596, 0.408)   # the dive point: gores, green line, blue and a white diamond meet here


def picture():
    """Returns (sharp png, blurred png): a balloon over hills at sunset."""
    p, pb = path('s07_picture.png'), path('s07_picture_blur.png')
    if os.path.exists(p) and os.path.exists(pb):
        return p, pb
    S = 4; w, h = PIC[0] * S, PIC[1] * S
    u = np.linspace(0, 1, h)[:, None]
    stops = [(0.0, (30, 70, 190)), (0.34, (70, 165, 235)), (0.56, (255, 196, 130)), (0.72, (255, 120, 90)), (1.0, (130, 50, 110))]
    sky = np.stack([np.interp(u[:, 0], [a for a, _ in stops], [c[i] for _, c in stops]) for i in range(3)], -1)
    im = Image.fromarray(np.repeat(sky[:, None, :], w, 1).astype(np.uint8)); d = ImageDraw.Draw(im)
    r = np.random.default_rng(4)
    d.ellipse((w * 0.68, h * 0.55, w * 0.92, h * 0.55 + w * 0.24), fill=(255, 238, 170))
    for cx, cy, s in ((0.18, 0.13, 1.0), (0.82, 0.24, 0.8), (0.12, 0.47, 0.6)):
        for i in range(7):
            x = (cx + r.uniform(-0.12, 0.12) * s) * w; y = (cy + r.uniform(-0.012, 0.012)) * h; rad = r.uniform(0.04, 0.08) * s * w
            d.ellipse((x - rad, y - rad * 0.7, x + rad, y + rad * 0.7), fill=(255, 248, 244))
    for base, amp, col, sd in ((0.70, 0.045, (150, 70, 140), 1), (0.77, 0.04, (60, 110, 95), 2), (0.85, 0.035, (28, 120, 70), 3), (0.93, 0.03, (20, 80, 60), 4)):
        x = np.linspace(0, w, 90)
        y = h * base + h * amp * (np.sin(x / w * 7 + sd * 2) * 0.6 + np.sin(x / w * 17 + sd) * 0.4)
        d.polygon([(0, h)] + list(zip(x, y)) + [(w, h)], fill=col)
    # balloon: gores are meridians of a tear-drop, clipped by the outline
    cx, top, bot, R = 0.5 * w, 0.21 * h, 0.55 * h, 0.33 * w
    ys = np.linspace(top, bot, 200); k = (ys - top) / (bot - top)
    half = R * np.where(k < 0.5, np.sqrt(np.clip(1 - ((0.5 - k) / 0.5) ** 2, 0, 1)), 1 - 0.82 * np.clip((k - 0.5) / 0.5, 0, 1) ** 1.5)
    cols = [(225, 30, 45), (255, 205, 20), (250, 250, 245), (0, 170, 190), (255, 205, 20), (225, 30, 45), (70, 60, 200)]
    edges = np.sin(np.linspace(-math.pi / 2, math.pi / 2, len(cols) + 1))
    for c, a, b in zip(cols, edges, edges[1:]):
        d.polygon(list(zip(cx + half * a, ys)) + list(zip(cx + half * b, ys))[::-1], fill=c)
    # decorative band across the dive point: several colours meet there
    tx, ty = BAND_AT[0] * w, BAND_AT[1] * h
    band = Image.new('L', (w, h), 0); bd = ImageDraw.Draw(band)
    bd.polygon(list(zip(cx + half, ys)) + list(zip(cx - half, ys))[::-1], fill=255)
    deco = im.copy(); dd = ImageDraw.Draw(deco)
    dd.rectangle((0, ty - 1 * S, w, ty + 26 * S), fill=(45, 60, 175))
    step = 24 * S
    for i in range(-20, 20):
        x = tx + i * step
        dd.polygon([(x, ty - 1 * S), (x + step / 2, ty + 12 * S), (x, ty + 26 * S), (x - step / 2, ty + 12 * S)],
                   fill=(255, 225, 40) if i % 2 == 0 else (245, 245, 240))
    dd.line((0, ty - 2 * S, w, ty - 2 * S), fill=(40, 200, 90), width=2 * S)
    im.paste(deco, (0, 0), band); d = ImageDraw.Draw(im)
    for s in (-1, 0, 1):
        d.line((cx + s * R * 0.17, bot, cx + s * R * 0.1, bot + 0.045 * h), fill=(60, 35, 25), width=2 * S)
    d.rounded_rectangle((cx - R * 0.16, bot + 0.045 * h, cx + R * 0.16, bot + 0.08 * h), 8 * S, fill=(120, 70, 30))
    for x, y, s in ((0.2, 0.3, 1.0), (0.27, 0.33, 0.7), (0.8, 0.41, 0.8)):
        d.line([(w * x - 26 * s, h * y - 10 * s), (w * x, h * y), (w * x + 26 * s, h * y - 10 * s)], fill=(40, 30, 70), width=int(5 * s) + 2)
    small = im.resize(PIC, Image.LANCZOS)
    small.save(p); small.filter(ImageFilter.GaussianBlur(2.2)).save(pb)
    return p, pb


# ---------- mesh / camera / viewfinder ----------
def curve_drop(x, y, k=0.9):
    """Field curvature: how far a point sinks below the focal plane (soft edges, crisp centre)."""
    e = (x / 1.45) ** 2 + (y / 2.5) ** 2
    return -k * max(0.0, e - 0.2) ** 1.15


def grid_mesh(name, w, h, nx, ny, zf, mat, parent=None):
    v = [((i / nx - 0.5) * w, (j / ny - 0.5) * h, zf(i / nx, j / ny)) for j in range(ny + 1) for i in range(nx + 1)]
    f = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i)
         for j in range(ny) for i in range(nx)]
    o = lib.mesh_obj(name, v, f, mat, True, parent)
    uv = o.data.uv_layers.new()
    flat = []
    for fa in f:
        for vi in fa:
            flat += [(vi % (nx + 1)) / nx, (vi // (nx + 1)) / ny]
    uv.data.foreach_set('uv', flat)
    return o


def macro_camera():
    c = bpy.data.cameras.new('cam'); c.lens = LENS; c.sensor_fit = 'VERTICAL'; c.sensor_height = 36
    c.clip_start = 0.1
    cam = lib.link(bpy.data.objects.new('cam', c)); bpy.context.scene.camera = cam
    return cam


def look(cam, target, dist, tilt=0.0, roll=0.0, aperture=0.0):
    """Look down -Z at `target` (tilt leans the view toward +Y). aperture = lens radius in units, 0 = no DOF."""
    rot = Euler((tilt, 0, roll))
    cam.rotation_euler = rot
    cam.location = Vector(target) + rot.to_matrix() @ Vector((0, 0, dist))
    cam.data.dof.use_dof = aperture > 0
    if aperture > 0:
        cam.data.dof.focus_distance = dist
        cam.data.dof.aperture_fstop = LENS / 1000 / (2 * aperture)


def viewfinder(cam, dist=9.6):
    """Rounded-viewfinder darkening, a multiplicative transparent card just in front of the subject."""
    p = path('s07_viewfinder.png')
    w, h = 270, 480
    if not os.path.exists(p):
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        x = x / (w - 1) * 2 - 1; y = y / (h - 1) * 2 - 1
        sq = (np.abs(x) ** 4 + np.abs(y * 1.02) ** 4) ** 0.25
        rad = np.sqrt(x ** 2 * 0.75 + y ** 2 * 0.65)
        t = (1 - smooth(0.82, 1.06, sq) * 0.985) * (1 - 0.45 * smooth(0.45, 1.15, rad))
        Image.fromarray((np.sqrt(t) * 255).astype(np.uint8)).save(p)
    m = bpy.data.materials.new('vf'); nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(p); tx.extension = 'EXTEND'
    nt.links.new(tx.outputs['Color'], tr.inputs['Color']); nt.links.new(tr.outputs[0], out.inputs['Surface'])
    H = dist * 36 / LENS * 1.01; W = H * 9 / 16
    o = lib.mesh_obj('viewfinder', [(-W/2, -H/2, 0), (W/2, -H/2, 0), (W/2, H/2, 0), (-W/2, H/2, 0)], [(0, 1, 2, 3)], m, False, cam)
    uv = o.data.uv_layers.new()
    for li, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]): uv.data[li].uv = c
    o.location = (0, 0, -dist)
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = o.visible_transmission = False
    return o
