"""s01 (0-3) hook: phone hovering over a leaf, screen glowing with hugely magnified leaf veins; pull back.
Also holds the small helpers shared by s01-s06."""
import math, os, random
import bpy
from mathutils import Vector
import lib, props

# ---------- shared by s01-s06 ----------
PHONE_XY = (-0.7, 0.0)                 # desk layout of s02-s05
GLASS_XY = (1.0, 1.6)

def cam_at(cam, aim, target, width, el, az, t, drift=1.0):
    """Frame `width` world units around target; el/az in degrees (az>0 = camera to the right)."""
    T = Vector(target); d = width * cam.data.lens / 20.25
    a = math.radians(az + 0.9*drift*math.sin(t*0.9)); e = math.radians(el + 0.5*drift*math.sin(t*0.7 + 1))
    aim.location = T
    cam.location = T + d * Vector((math.sin(a)*math.cos(e), -math.cos(a)*math.cos(e), math.sin(e)))

def drop_mat(name='dropm', rim=1.1):
    """Water with a bright fresnel rim so a small drop reads against dark glass."""
    m = bpy.data.materials.new(name); nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    gl = nt.nodes.new('ShaderNodeBsdfGlass'); gl.inputs['IOR'].default_value = 1.33; gl.inputs['Roughness'].default_value = 0.0
    gl.inputs['Color'].default_value = (0.82, 0.95, 1.0, 1)
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.55, 0.85, 1.0, 1); em.inputs['Strength'].default_value = rim
    lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
    pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.6
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lw.outputs['Facing'], pw.inputs[0]); nt.links.new(pw.outputs[0], mix.inputs['Fac'])
    nt.links.new(gl.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    return m

DROP_R, DROP_H = 0.17, 0.125

def lens_drop(phone_root, glint_y=-1):
    """Dome sitting on the main lens (local to the phone), with a painted glint."""
    d = props.drop(DROP_R, DROP_H, parent=phone_root)
    d.data.materials[0] = drop_mat()
    d.location = (*props.LENS_XY, props.LENS_TOP)
    n = Vector((-0.45, 0.55*glint_y, 0.7)).normalized()
    p = Vector((DROP_R*n.x, DROP_R*n.y, DROP_H*n.z)); k = 1/math.sqrt((p.x/DROP_R)**2 + (p.y/DROP_R)**2 + (p.z/DROP_H)**2)
    g = lib.lathe('glint', [(0.024, 0), (0.016, 0.004), (0.001, 0.005)], lib.emission('glintm', (1, 1, 1), 3.0), 24, parent=d)
    g.location = p*k*1.02
    g.rotation_euler = Vector((p.x*k/DROP_R**2, p.y*k/DROP_R**2, p.z*k/DROP_H**2)).to_track_quat('Z', 'Y').to_euler()
    return d

def ring(name, r, thick, mat, parent=None, plane='XY', n=72):
    pts = []
    for i in range(n):
        a = math.tau*i/n; c, s = r*math.cos(a), r*math.sin(a)
        pts.append((c, s, 0) if plane == 'XY' else (c, 0, s))
    return lib.tube(name, pts, thick, mat, parent=parent, cyclic=True, res=3)

def save_tex(name, img):
    os.makedirs(lib.TEX, exist_ok=True)
    p = os.path.join(lib.TEX, name); img.save(p); return p

# ---------- s01 ----------
def leaf_zoom_tex():
    """Microscope view of a leaf: cells, branching veins, on the phone screen. 520x1080."""
    from PIL import Image, ImageDraw, ImageFilter
    W, H = 520, 1080; r = random.Random(11)
    im = Image.new('RGB', (W, H), (38, 112, 30)); d = ImageDraw.Draw(im)
    step = 34
    for j in range(-1, H//step + 2):
        for i in range(-1, W//step + 2):
            x = i*step + (j % 2)*step/2 + r.uniform(-8, 8); y = j*step + r.uniform(-8, 8); rr = r.uniform(17, 23)
            g = r.randint(125, 195)
            pts = [(x + rr*math.cos(k*math.pi/3 + r.uniform(-.2, .2)), y + rr*math.sin(k*math.pi/3 + r.uniform(-.2, .2))) for k in range(6)]
            d.polygon(pts, fill=(r.randint(50, 95), g, r.randint(30, 55)), outline=(24, 78, 22))
            d.ellipse((x-6, y-5, x+6, y+5), fill=(r.randint(100, 150), g + 30, 60))
    im = im.filter(ImageFilter.GaussianBlur(0.8))
    veins = Image.new('L', (W, H), 0); v = ImageDraw.Draw(veins)
    spine = []
    def branch(x, y, ang, w, length, depth):
        for _ in range(int(length/18)):
            ang += r.uniform(-0.09, 0.09)
            nx, ny = x + 18*math.cos(ang), y + 18*math.sin(ang)
            v.line((x, y, nx, ny), fill=255, width=max(int(w), 2)); v.ellipse((nx-w/2, ny-w/2, nx+w/2, ny+w/2), fill=255)
            x, y = nx, ny; w *= 0.985
            if depth == 0: spine.append((x, y))
            if depth < 3 and r.random() < (0.16 if depth else 0.0):
                branch(x, y, ang + r.choice((-1, 1))*r.uniform(0.7, 1.2), w*0.5, length*0.4, depth+1)
    branch(250, 1100, -math.pi/2 - 0.02, 46, 1150, 0)
    for k, y in enumerate((940, 780, 620, 470, 330, 190)):
        for s in (-1, 1):
            bx, by = min(spine, key=lambda q: abs(q[1] - (y + s*25)))     # start on the midrib
            branch(bx, by, -math.pi/2 + s*r.uniform(0.85, 1.1), 22 - k, 420, 1)
    halo = veins.filter(ImageFilter.GaussianBlur(9))
    im = Image.composite(Image.new('RGB', (W, H), (150, 215, 60)), im, halo.point(lambda p: int(p*0.55)))
    im = Image.composite(Image.new('RGB', (W, H), (228, 250, 150)), im, veins.filter(ImageFilter.GaussianBlur(1.2)))
    vig = Image.new('L', (W, H), 0); ImageDraw.Draw(vig).ellipse((-170, -40, W+170, H+40), fill=255)
    im = Image.composite(im, Image.new('RGB', (W, H), (6, 24, 8)), vig.filter(ImageFilter.GaussianBlur(90)))
    d = ImageDraw.Draw(im)
    d.ellipse((W/2-52, H-150, W/2+52, H-46), outline=(255, 255, 255), width=8)
    d.ellipse((W/2-38, H-136, W/2+38, H-60), fill=(255, 255, 255))
    return save_tex('p_leafzoom.png', im)

def build():
    lib.workshop(); lib.world(); lib.studio_lights()
    cam, aim = lib.camera((0, -10, 6), (0, 0, 1.5), 62, 0.3)
    lf = props.leaf(length=3.0); lf.location = (0.05, -0.1, 0.0); lf.scale = (1.55, 1.55, 1.55)
    rig = lib.empty('rig')
    p = props.phone(parent=rig, screen_image=leaf_zoom_tex(), glow=1.15)
    p['root'].rotation_euler = (0, math.pi, 0)
    # slow digital zoom on the screen picture
    nt = p['screen_mat'].node_tree
    tx = next(n for n in nt.nodes if n.type == 'TEX_IMAGE'); tx.extension = 'EXTEND'
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    nt.links.new(tc.outputs['UV'], mp.inputs['Vector']); nt.links.new(mp.outputs[0], tx.inputs['Vector'])
    glow = lib.area((0, 0, 1.0), 12, 1.0, (0.6, 1.0, 0.45), target=(0, 0, 0))   # screen spill on the leaf
    def update(t):
        x = lib.clamp(t / 3.0)
        k = 1 - (1 - x)**2.1
        z = 1.45 + 0.07*math.sin(t*2.4) + 0.25*(1 - lib.ease(t, 0.0, 0.9))
        rig.location = (0.05*math.sin(t*1.3), 0, z)
        rig.rotation_euler = (math.radians(lib.lerp(36, 30, k)), math.radians(2.0*math.sin(t*1.7)), math.radians(lib.lerp(-15, -5, k)))
        s = lib.lerp(0.72, 1.0, k)          # <1 = magnified
        mp.inputs['Scale'].default_value = (s, s, 1)
        mp.inputs['Location'].default_value = ((1 - s)/2, (1 - s)/2, 0)
        glow.location = (0, 0, z - 0.35)
        cam_at(cam, aim, (0.03, lib.lerp(0.05, -0.05, k), lib.lerp(1.35, 1.0, k)),
               lib.lerp(2.75, 3.6, k), lib.lerp(41, 34, k), lib.lerp(14, -4, k), t)
    return update
