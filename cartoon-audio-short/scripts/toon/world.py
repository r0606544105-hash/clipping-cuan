"""World library: light presets, sky, and ready-made sets built as parallax layers.

Sets are authored in FRAME coordinates of the default camera (1080 x 1920, feet on
GROUND = 1480). Each layer has a parallax p (0 sky ... 1 stage ... >1 foreground).
Painted textures + black ink on every shape; far layers get atmospheric haze.
"""
import hashlib, json, math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from .gfx import Pen, Tex, INK, C, shade, mixc, W, H, smooth, arc_pts

GROUND = 1480
BACK = 1320            # back edge of the stage ground
BLUR_LEVELS = (0, 2.0, 4.0, 6.5, 9.5)

LIGHTS = {
    'day':    dict(sky=('#4FA9E8', '#CDEFFF'), mul=(1.0, 1.0, 1.0), add=(0, 0, 0), fog='#CFE8F5', haze=.42, sun=('#FFF4C4', .78, .14), char=(1.0, 1.0, 1.0)),
    'golden': dict(sky=('#F08A4B', '#FFE1A1'), mul=(1.06, .9, .74), add=(8, 0, 0), fog='#FFD49A', haze=.45, sun=('#FFEDB0', .24, .5), char=(1.05, .93, .82)),
    'dusk':   dict(sky=('#5A4B8E', '#F5A27A'), mul=(.88, .8, .92), add=(6, 0, 10), fog='#C9A0B8', haze=.48, sun=('#FFC48A', .7, .42), char=(.95, .88, .95)),
    'night':  dict(sky=('#0C1838', '#2D4A7E'), mul=(.52, .6, .9), add=(0, 4, 18), fog='#2D4A7E', haze=.5, moon=(.76, .14), stars=True, char=(.74, .8, 1.0)),
    'storm':  dict(sky=('#46505E', '#8C97A8'), mul=(.74, .78, .84), add=(0, 0, 6), fog='#8C97A8', haze=.5, char=(.84, .87, .92)),
    'indoor': dict(sky=('#F3E2C4', '#F3E2C4'), mul=(1.0, .97, .91), add=(4, 2, 0), fog='#F3E2C4', haze=.15, char=(1.02, .99, .94)),
    'lab':    dict(sky=('#D8F0F2', '#D8F0F2'), mul=(.93, 1.0, 1.02), add=(0, 4, 6), fog='#D8F0F2', haze=.12, char=(.97, 1.0, 1.02)),
}


def light(name):
    return LIGHTS.get(name, LIGHTS['day'])


# ------------------------------------------------------------------ layers
def extent(p, extra=0):
    mx = 450 * p + 90 + extra
    y0 = -(380 * p + 90)
    return -mx, y0, int(1080 + 2 * mx), int(1920 - y0 + 220 * p + 110)


class Layer:
    def __init__(self, p, X0, Y0, img, drift=0.0, bob=0.0, name=''):
        self.p, self.X0, self.Y0, self.drift, self.bob, self.name = p, X0, Y0, drift, bob, name
        self.levels = {0: img}
        bb = img.getchannel('A').getbbox()
        self.bbox = (max(0, bb[0] - 12), max(0, bb[1] - 12), min(img.width, bb[2] + 12), min(img.height, bb[3] + 12)) if bb else None

    @property
    def img(self):
        return self.levels[0]

    def at(self, lv):
        if lv not in self.levels:
            r = BLUR_LEVELS[lv]
            self.levels[lv] = self.levels[0].filter(ImageFilter.GaussianBlur(r))
        return self.levels[lv]


class Builder:
    def __init__(self, seed=1):
        self.pens = {}
        self.rnd = random.Random(seed)
        self.meta = {}

    def pen(self, p, iw=None, extra=0, drift=0.0, bob=0.0):
        key = (p, extra)
        if key not in self.pens:
            X0, Y0, w, h = extent(p, extra)
            iw = iw if iw is not None else (3.0 if p >= .7 else 2.4 if p >= .3 else 2.0)
            pen = Pen(w, h, s=1, ox=-X0, oy=-Y0, ss=2, ink=INK, iw=iw)
            pen._meta = (X0, Y0, drift, bob)
            self.pens[key] = pen
        return self.pens[key]

    def layers(self, lt):
        out = []
        for (p, extra), pen in sorted(self.pens.items()):
            X0, Y0, drift, bob = pen._meta
            img = grade(pen.done(), lt, p)
            out.append(Layer(p, X0, Y0, img, drift, bob))
        return out


def grade(img, lt, p):
    a = np.asarray(img).astype(np.float32)
    rgb = a[..., :3]
    haze = lt['haze'] * max(0.0, 1 - p / .75) ** 1.3
    if haze > 0:
        fog = np.array(C(lt['fog'])[:3], np.float32)
        rgb = rgb + (fog - rgb) * haze
    rgb = rgb * np.array(lt['mul'], np.float32) + np.array(lt['add'], np.float32)
    # gentle saturation lift: painted, colourful
    g = rgb.mean(axis=2, keepdims=True)
    rgb = g + (rgb - g) * 1.08
    a[..., :3] = np.clip(rgb, 0, 255)
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


def sky_image(lt, interior=False):
    top, bot = np.array(C(lt['sky'][0])[:3], np.float32), np.array(C(lt['sky'][1])[:3], np.float32)
    t = np.linspace(0, 1, H, dtype=np.float32)[:, None, None] ** 1.1
    col = top + (bot - top) * t
    a = np.broadcast_to(col, (H, W, 3)).copy()
    img = Image.fromarray(a.astype(np.uint8), 'RGB').convert('RGBA')
    if interior:
        return img
    d = ImageDraw.Draw(img, 'RGBA')
    if lt.get('stars'):
        r = random.Random(7)
        for _ in range(140):
            x, y, s = r.random() * W, r.random() * H * .62, r.choice((1.5, 2, 2.5, 3.5))
            d.ellipse([x - s, y - s, x + s, y + s], fill=(255, 250, 220, r.randint(120, 255)))
    if 'sun' in lt:
        c, fx, fy = lt['sun']
        cx, cy = W * fx, H * fy
        glow = Image.new('L', (W, H), 0)
        ImageDraw.Draw(glow).ellipse([cx - 150, cy - 150, cx + 150, cy + 150], fill=120)
        glow = glow.filter(ImageFilter.GaussianBlur(60))
        img.paste(Image.new('RGBA', (W, H), C(c)), (0, 0), glow)
        d = ImageDraw.Draw(img, 'RGBA')
        d.ellipse([cx - 74, cy - 74, cx + 74, cy + 74], fill=(255, 224, 102), outline=INK, width=4)
    if 'moon' in lt:
        fx, fy = lt['moon']
        cx, cy = W * fx, H * fy
        d.ellipse([cx - 150, cy - 150, cx + 150, cy + 150], fill=(200, 215, 255, 40))
        d.ellipse([cx - 78, cy - 78, cx + 78, cy + 78], fill=(250, 244, 214), outline=INK, width=4)
        d.ellipse([cx - 30, cy - 34, cx - 4, cy - 8], fill=(222, 214, 184))
        d.ellipse([cx + 14, cy + 10, cx + 40, cy + 36], fill=(222, 214, 184))
    return img


# ------------------------------------------------------------------ helpers
def ground(pen, y_top, tex, y_bot=None, wav=0):
    xa, xb = -pen.ox - 10, -pen.ox + pen.w + 10
    yb = y_bot if y_bot is not None else -pen.oy + pen.h + 10
    if wav:
        pts = [(x, y_top + math.sin(x / 260) * wav) for x in np.linspace(xa, xb, 40)]
    else:
        pts = [(xa, y_top), (xb, y_top)]
    pen.poly(pts + [(xb, yb), (xa, yb)], tex)


def mountains(pen, b, base, n=5, hmin=300, hmax=620, snow=True, seed=1, y0=900):
    r = random.Random(seed)
    xa, xb = -pen.ox, -pen.ox + pen.w
    xs = np.linspace(xa - 200, xb + 200, n)
    for x in xs:
        x += r.uniform(-90, 90)
        hgt = r.uniform(hmin, hmax)
        wd = hgt * r.uniform(1.1, 1.6)
        top = (x, y0 - hgt)
        pts = [(x - wd, y0 + 400), top, (x + wd, y0 + 400)]
        pen.poly(pts, Tex('rock', base, r.randint(1, 99)))
        pen.poly([top, (x + wd * .55, y0 + 400), (x + wd, y0 + 400)], shade(base, .82), ink=None)
        if snow:
            k = .26
            pen.poly([top, (x - wd * k * 1.1, top[1] + hgt * k), (x - wd * k * .4, top[1] + hgt * k * .8),
                      (x, top[1] + hgt * k * 1.05), (x + wd * k * .5, top[1] + hgt * k * .75), (x + wd * k, top[1] + hgt * k)],
                     (248, 250, 255))


def hills(pen, y, base, n=6, rmin=260, rmax=480, seed=2, tex='grass'):
    r = random.Random(seed)
    xa, xb = -pen.ox, -pen.ox + pen.w
    for x in np.linspace(xa - 100, xb + 100, n):
        rad = r.uniform(rmin, rmax)
        pen.ellipse(x + r.uniform(-80, 80), y + rad * .55, rad * 1.5, rad, Tex(tex, shade(base, r.uniform(.9, 1.08)), r.randint(1, 99)))


def cypress(pen, x, yb, h, c=(60, 130, 70)):
    pen.rect(x - 9, yb - 40, x + 9, yb, (110, 75, 45), r=3)
    pen.blob([(x, yb - h), (x + h * .17, yb - h * .55), (x + h * .14, yb - 30), (x - h * .14, yb - 30), (x - h * .17, yb - h * .55)],
             Tex('leaves', c, int(x) % 97), n=8)


def pine(pen, x, yb, h, c=(52, 112, 80), snow=False):
    pen.rect(x - 12, yb - 50, x + 12, yb, (110, 75, 45), r=3)
    for i in range(3):
        t = i / 3
        w_ = h * (.42 - t * .1)
        top = yb - h * (.45 + t * .27) - h * .25
        bot = yb - 40 - h * t * .27
        pen.poly([(x, top), (x + w_, bot), (x - w_, bot)], c)
        if snow:
            pen.poly([(x, top), (x + w_ * .3, top + (bot - top) * .3), (x - w_ * .3, top + (bot - top) * .3)], (248, 250, 255), ink=None)


def round_tree(pen, x, yb, s, c=(84, 162, 76)):
    pen.rect(x - 16 * s, yb - 150 * s, x + 16 * s, yb, Tex('wood', (125, 82, 48), 3), r=5)
    with pen.group():
        for dx, dy, r in ((0, -230, 95), (-75, -170, 75), (75, -170, 75), (0, -150, 80)):
            pen.circle(x + dx * s, yb + dy * s, r * s, Tex('leaves', c, int(x) % 50))


def palm(pen, x, yb, h, lean=1):
    pts = [(x + lean * (h * .18) * (t ** 2), yb - h * t) for t in np.linspace(0, 1, 8)]
    pen.line(pts, 30, Tex('wood', (160, 120, 70), 2))
    tx, ty = pts[-1]
    for a in (-160, -120, -60, -20, -95, 200):
        r = math.radians(a)
        ex, ey = tx + math.cos(r) * h * .42, ty + math.sin(r) * h * .3 + h * .12
        mx, my = tx + math.cos(r) * h * .22, ty + math.sin(r) * h * .22 - 20
        pen.blob([(tx, ty), (mx, my - 18), (ex, ey), (mx, my + 18)], (70, 160, 80), n=5)
    pen.circle(tx, ty + 10, 16, (120, 80, 40))


def bush(pen, x, yb, s=1.0, c=(80, 150, 70)):
    with pen.group():
        for dx, dy, r in ((-50, -40, 48), (0, -62, 60), (50, -40, 48)):
            pen.circle(x + dx * s, yb + dy * s, r * s, Tex('leaves', c, int(x) % 40))


def cloud(pen, x, y, s=1.0):
    with pen.group():
        for dx, dy, r in ((-90, 10, 55), (-30, -30, 75), (50, -15, 62), (100, 15, 45), (0, 25, 60)):
            pen.circle(x + dx * s, y + dy * s, r * s, (255, 255, 255))
    pen.ellipse(x, y + 50 * s, 120 * s, 14 * s, (214, 230, 244), ink=None)


def house(pen, x, yb, w=260, h=240, wall='#F1DDB8', roof='#C8583C', seed=1, door=True):
    r = random.Random(seed)
    pen.rect(x - w / 2, yb - h, x + w / 2, yb, Tex('plaster', wall, seed), r=0)
    pen.rect(x - w / 2, yb - 30, x + w / 2, yb, Tex('stone', shade(wall, .78), seed + 1), r=0)
    rh = h * .55
    pen.poly([(x - w / 2 - 28, yb - h + 6), (x, yb - h - rh), (x + w / 2 + 28, yb - h + 6)], Tex('tiles', roof, seed + 2))
    if r.random() < .6:
        pen.rect(x + w * .2, yb - h - rh * .9, x + w * .32, yb - h - rh * .25, Tex('brick', (170, 90, 70), seed), r=2)
    ww = w * .2
    for wx in (x - w * .27, x + w * .27):
        if door and abs(wx - x) < 1:
            continue
        pen.rect(wx - ww / 2, yb - h * .72, wx + ww / 2, yb - h * .38, (130, 190, 225), r=3)
        pen.stroke([(wx, yb - h * .72), (wx, yb - h * .38)], 3, INK)
        pen.rect(wx - ww / 2 - 16, yb - h * .73, wx - ww / 2, yb - h * .37, shade(roof, .8), r=2)
        pen.rect(wx + ww / 2, yb - h * .73, wx + ww / 2 + 16, yb - h * .37, shade(roof, .8), r=2)
    if door:
        pen.rect(x - w * .1, yb - h * .5, x + w * .1, yb, Tex('planks', (128, 80, 48), seed), r=10)
        pen.circle(x + w * .06, yb - h * .25, 5, (230, 190, 70), iw=1.5)


def building(pen, x, yb, w, h, c, seed=1, lit=False):
    r = random.Random(seed)
    pen.rect(x - w / 2, yb - h, x + w / 2, yb, Tex('plaster', c, seed), r=0)
    pen.rect(x - w / 2 - 8, yb - h - 16, x + w / 2 + 8, yb - h, shade(c, .8), r=2)
    cols = max(2, int(w // 70))
    rows = max(2, int((h - 60) // 90))
    for i in range(cols):
        for j in range(rows):
            wx = x - w / 2 + (i + .5) * w / cols
            wy = yb - h + 40 + j * 90
            on = lit and r.random() < .55
            pen.rect(wx - 18, wy, wx + 18, wy + 52, (255, 222, 130) if on else (140, 195, 230), r=3, iw=2)


def column(pen, x, ytop, ybot, w=70, c=(236, 230, 220)):
    pen.rect(x - w / 2 - 14, ybot - 30, x + w / 2 + 14, ybot, Tex('marble', c, 3), r=3)
    pen.rect(x - w / 2, ytop + 30, x + w / 2, ybot - 30, Tex('marble', c, 4), r=0)
    for k in (-.25, 0, .25):
        pen.stroke([(x + k * w, ytop + 40), (x + k * w, ybot - 40)], 3, shade(c, .8))
    pen.rect(x - w / 2 - 14, ytop, x + w / 2 + 14, ytop + 30, Tex('marble', c, 5), r=3)


def window(pen, x, y, w, h, view=(140, 200, 235), frame=(245, 240, 230)):
    pen.rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2, frame, r=6)
    pen.rect(x - w / 2 + 14, y - h / 2 + 14, x + w / 2 - 14, y + h / 2 - 14, view, r=2)
    pen.ellipse(x - w * .15, y + h * .1, w * .25, h * .08, (255, 255, 255), ink=None)
    pen.stroke([(x, y - h / 2 + 14), (x, y + h / 2 - 14)], 8, frame)
    pen.stroke([(x - w / 2 + 14, y), (x + w / 2 - 14, y)], 8, frame)


def curtain(pen, x0, x1, y0, y1, c):
    n = 5
    pts = [(x0, y0), (x1, y0)]
    for i in range(n + 1):
        t = i / n
        pts.append((x1 - (x1 - x0) * t, y1 + (14 if i % 2 else -6)))
    pen.poly(pts, Tex('fabric', c, 2))
    for i in range(1, n):
        x = x0 + (x1 - x0) * i / n
        pen.stroke([(x, y0 + 20), (x, y1 - 10)], 4, shade(c, .75))


def lamp_post(pen, x, yb, h=420, on=False):
    pen.rect(x - 9, yb - h, x + 9, yb, (60, 64, 76), r=3)
    pen.rect(x - 26, yb - 20, x + 26, yb, (60, 64, 76), r=4)
    pen.poly([(x - 30, yb - h), (x + 30, yb - h), (x + 20, yb - h - 55), (x - 20, yb - h - 55)], (255, 226, 140) if on else (230, 230, 210))
    pen.rect(x - 34, yb - h - 70, x + 34, yb - h - 55, (60, 64, 76), r=3)


def fence(pen, x0, x1, yb, c=(232, 220, 196)):
    pen.rect(x0, yb - 80, x1, yb - 64, c, r=3)
    pen.rect(x0, yb - 40, x1, yb - 26, c, r=3)
    for x in np.arange(x0, x1 + 1, 64):
        pen.poly([(x - 12, yb), (x - 12, yb - 96), (x, yb - 110), (x + 12, yb - 96), (x + 12, yb)], c)


def awning_stall(pen, x, yb, c1, c2, seed=1, goods='fruit'):
    r = random.Random(seed)
    pen.rect(x - 150, yb - 300, x - 136, yb, (120, 80, 50), r=2)
    pen.rect(x + 136, yb - 300, x + 150, yb, (120, 80, 50), r=2)
    pen.rect(x - 160, yb - 140, x + 160, yb, Tex('planks', (180, 130, 80), seed), r=4)
    for i in range(8):
        xa = x - 180 + i * 45
        pen.poly([(xa, yb - 330), (xa + 45, yb - 330), (xa + 45, yb - 280), (xa + 22, yb - 262), (xa, yb - 280)], c1 if i % 2 else c2)
    for i in range(7):
        gx = x - 120 + i * 40
        if goods == 'fruit':
            pen.circle(gx, yb - 160, 22, r.choice([(230, 70, 60), (250, 170, 50), (120, 190, 70), (240, 210, 60)]))
        else:
            pen.rect(gx - 16, yb - 190, gx + 16, yb - 140, r.choice([(90, 150, 220), (230, 120, 90), (240, 200, 90)]), r=4)


def shelf(pen, x, y, w, items, seed=3):
    r = random.Random(seed)
    pen.rect(x - w / 2, y, x + w / 2, y + 18, Tex('wood', (150, 100, 60), seed), r=3)
    k = len(items)
    for i, it in enumerate(items):
        ix = x - w / 2 + (i + .5) * w / k
        c = r.choice([(90, 150, 220), (230, 110, 90), (240, 200, 90), (120, 190, 120), (180, 120, 200)])
        if it == 'book':
            hh = r.uniform(60, 90)
            pen.rect(ix - 13, y - hh, ix + 13, y, c, r=3, iw=2)
        elif it == 'jar':
            pen.rect(ix - 22, y - 70, ix + 22, y, (220, 235, 240), r=10, iw=2)
            pen.rect(ix - 18, y - 40, ix + 18, y - 4, c, r=6, ink=None)
        elif it == 'flask':
            pen.poly([(ix - 8, y - 90), (ix + 8, y - 90), (ix + 8, y - 60), (ix + 30, y), (ix - 30, y), (ix - 8, y - 60)], (220, 240, 245), iw=2)
            pen.poly([(ix - 20, y - 26), (ix + 20, y - 26), (ix + 30, y), (ix - 30, y)], c, ink=None)
        elif it == 'box':
            pen.rect(ix - 30, y - 56, ix + 30, y, c, r=4, iw=2)
        elif it == 'plant':
            pen.rect(ix - 20, y - 40, ix + 20, y, (200, 110, 70), r=4, iw=2)
            bush(pen, ix, y - 30, .45)


def frame_pic(pen, x, y, w, h, kind='landscape'):
    pen.rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2, Tex('wood', (170, 120, 60), 2), r=4)
    pen.rect(x - w / 2 + 14, y - h / 2 + 14, x + w / 2 - 14, y + h / 2 - 14, (160, 210, 240), r=0, iw=2)
    pen.poly([(x - w / 2 + 14, y + h / 2 - 14), (x - w / 6, y - h / 8), (x + w / 8, y + h / 6), (x + w / 4, y), (x + w / 2 - 14, y + h / 2 - 14)], (100, 170, 90), iw=2)


# ------------------------------------------------------------------ sets
SETS = {}


def _set(name, interior=False):
    def deco(fn):
        fn.interior = interior
        SETS[name] = fn
        return fn
    return deco


def _sky_layers(b, night=False, n=5):
    pc = b.pen(.06, iw=2.4, extra=700, drift=7.0)
    r = b.rnd
    for i in range(n):
        cloud(pc, r.uniform(-650, 1700), r.uniform(150, 700), r.uniform(.8, 1.4))


@_set('town')
def s_town(b):
    _sky_layers(b)
    far = b.pen(.15)
    mountains(far, b, (120, 140, 160), n=5, hmin=250, hmax=480, seed=3, y0=1080)
    hills(far, 1150, (110, 170, 90), n=6, seed=4)
    ground(far, 1180, Tex('grass', (110, 170, 90), 2))
    mid = b.pen(.45)
    ground(mid, 1290, Tex('grass', (120, 175, 92), 3))
    xs = np.arange(-600, 1700, 290)
    walls = ['#F1DDB8', '#F4C9A0', '#EAD7C6', '#F6E6A8', '#D9E4E8']
    for i, x in enumerate(xs):
        house(mid, x, 1300, 240 + (i % 3) * 30, 220 + (i % 2) * 70, walls[i % 5], '#C8583C' if i % 2 else '#B5482F', seed=i + 3)
        if i % 2:
            cypress(mid, x + 150, 1305, 300)
    st = b.pen(1.0)
    ground(st, BACK, Tex('cobble', (186, 168, 146), 5))
    ground(st, BACK, Tex('stone', (160, 145, 130), 6), BACK + 22)
    lamp_post(st, -320, BACK + 40)
    lamp_post(st, 1400, BACK + 40)


@_set('village')
def s_village(b):
    _sky_layers(b)
    far = b.pen(.15)
    mountains(far, b, (110, 135, 150), n=4, seed=5, y0=1060)
    hills(far, 1150, (120, 180, 95), n=5, seed=6)
    ground(far, 1180, Tex('grass', (120, 180, 95), 3))
    mid = b.pen(.45)
    ground(mid, 1280, Tex('grass', (130, 185, 95), 4))
    house(mid, -200, 1290, 280, 230, '#EFDDBB', '#9A5A3A', seed=11)
    house(mid, 1250, 1290, 260, 210, '#F2D7B0', '#A8553A', seed=12)
    for x in (100, 420, 900):
        round_tree(mid, x, 1295, .9)
    fence(mid, -500, 1700, 1310)
    st = b.pen(1.0)
    ground(st, BACK, Tex('grass', (128, 182, 92), 7))
    st.poly([(380, BACK), (700, BACK), (1100, 2400), (-20, 2400)], Tex('dirt', (186, 150, 104), 3))
    bush(st, -280, BACK + 60, 1.1)
    bush(st, 1380, BACK + 70, 1.2)


@_set('field')
def s_field(b):
    _sky_layers(b, n=6)
    far = b.pen(.15)
    hills(far, 1130, (130, 190, 100), n=6, rmin=300, rmax=520, seed=8)
    ground(far, 1170, Tex('grass', (130, 190, 100), 4))
    mid = b.pen(.45)
    ground(mid, 1270, Tex('grass', (140, 195, 98), 5))
    round_tree(mid, 900, 1290, 1.3)
    for x in (-300, 0, 1300):
        bush(mid, x, 1290, .8)
    st = b.pen(1.0)
    ground(st, BACK, Tex('grass', (132, 188, 90), 8))
    r = random.Random(3)
    for _ in range(40):
        x, y = r.uniform(-700, 1800), r.uniform(BACK + 30, 2300)
        st.circle(x, y, 9, r.choice([(250, 240, 120), (250, 150, 170), (255, 255, 255)]), iw=1.5)


@_set('castle')
def s_castle(b):
    _sky_layers(b)
    far = b.pen(.15)
    hills(far, 1150, (100, 160, 90), n=5, seed=9)
    ground(far, 1180, Tex('grass', (100, 160, 90), 3))
    mid = b.pen(.45)
    ground(mid, 1290, Tex('grass', (110, 165, 90), 4))
    sc = (176, 170, 160)
    mid.rect(-150, 820, 1230, 1300, Tex('stone', sc, 3), r=0)
    for i in range(30):
        x = -150 + i * 46
        mid.rect(x, 790, x + 26, 822, Tex('stone', sc, 4), r=0)
    for x in (-150, 270, 810, 1230):
        mid.rect(x - 90, 620, x + 90, 1300, Tex('stone', shade(sc, .95), 5), r=0)
        mid.poly([(x - 110, 625), (x, 420), (x + 110, 625)], Tex('tiles', (70, 90, 160), 6))
        mid.rect(x - 22, 760, x + 22, 830, (40, 30, 40), r=20)
        mid.line([(x, 420), (x, 340)], 6, (90, 70, 50))
        mid.poly([(x + 3, 340), (x + 80, 360), (x + 3, 385)], (220, 60, 60))
    mid.rect(470, 1060, 610, 1300, (60, 40, 30), r=60)
    mid.rect(480, 1070, 600, 1300, Tex('planks', (120, 80, 50), 5), r=55)
    st = b.pen(1.0)
    ground(st, BACK, Tex('stone', (168, 160, 150), 9))


@_set('palace', interior=True)
def s_palace(b):
    far = b.pen(.6)
    ground(far, -1000, Tex('marble', (236, 226, 206), 2))
    for x in (-150, 260, 820, 1230):
        curtain(far, x - 120, x + 120, -200, 1250, (170, 40, 60))
    far.rect(-500, 1180, 1600, 1330, Tex('marble', (214, 200, 176), 3), r=0)
    mid = b.pen(.82)
    for x in (-260, 120, 960, 1340):
        column(mid, x, 80, 1340, 110)
    mid.rect(440, 990, 640, 1340, (190, 40, 60), r=18)
    mid.rect(410, 1170, 670, 1220, (240, 200, 70), r=8)
    mid.poly([(430, 990), (540, 880), (650, 990)], (240, 200, 70))
    st = b.pen(1.0)
    ground(st, BACK, Tex('marble', (240, 232, 214), 4))
    st.poly([(380, BACK), (700, BACK), (900, 2500), (180, 2500)], Tex('fabric', (180, 40, 60), 5))


@_set('desert')
def s_desert(b):
    _sky_layers(b, n=2)
    far = b.pen(.15)
    far.poly([(100, 1180), (360, 820), (620, 1180)], Tex('stone', (226, 190, 120), 2))
    far.poly([(360, 820), (620, 1180), (450, 1180)], (196, 160, 98), ink=None)
    far.poly([(700, 1180), (860, 960), (1020, 1180)], Tex('stone', (226, 190, 120), 3))
    hills(far, 1170, (232, 196, 132), n=5, seed=12, tex='sand')
    ground(far, 1190, Tex('sand', (232, 196, 132), 4))
    mid = b.pen(.45)
    ground(mid, 1280, Tex('sand', (238, 202, 138), 5), wav=24)
    palm(mid, -200, 1300, 420)
    palm(mid, 1300, 1300, 380, -1)
    st = b.pen(1.0)
    ground(st, BACK, Tex('sand', (240, 206, 140), 6), wav=10)
    st.blob([(-300, 1530), (-200, 1460), (-60, 1480), (-40, 1540)], Tex('rock', (170, 140, 110), 3))


@_set('beach')
def s_beach(b):
    _sky_layers(b, n=4)
    far = b.pen(.15)
    far.ellipse(1100, 1150, 300, 80, Tex('grass', (90, 160, 90), 1))
    ground(far, 1150, Tex('water', (60, 150, 210), 2))
    mid = b.pen(.45, bob=4)
    ground(mid, 1240, Tex('water', (70, 165, 215), 3))
    st = b.pen(1.0)
    ground(st, BACK, Tex('sand', (240, 214, 160), 4), wav=14)
    palm(st, -330, BACK + 60, 560)
    st.ellipse(1350, BACK + 140, 90, 30, (230, 80, 80))


@_set('ship')
def s_ship(b):
    _sky_layers(b, n=4)
    far = b.pen(.15)
    ground(far, 1100, Tex('water', (60, 140, 200), 2))
    mid = b.pen(.5, bob=5)
    ground(mid, 1180, Tex('water', (64, 150, 205), 3))
    mid.rect(500, -300, 530, 1300, Tex('wood', (130, 85, 50), 2), r=4)
    mid.poly([(540, 0), (1050, 300), (1000, 1000), (540, 1080)], Tex('fabric', (248, 244, 230), 3))
    mid.poly([(490, 100), (60, 500), (120, 1000), (490, 1040)], Tex('fabric', (240, 234, 218), 4))
    st = b.pen(1.0)
    ground(st, BACK, Tex('planks', (176, 122, 72), 5))
    st.rect(-700, BACK - 120, 1800, BACK - 100, Tex('wood', (140, 90, 50), 3), r=4)
    for x in range(-680, 1800, 110):
        st.rect(x - 9, BACK - 120, x + 9, BACK, Tex('wood', (140, 90, 50), 3), r=3)
    st.rect(1250, BACK + 60, 1400, BACK + 220, Tex('wood', (150, 100, 55), 6), r=30)


@_set('jungle')
def s_jungle(b):
    far = b.pen(.15)
    ground(far, -1000, (120, 180, 140))
    hills(far, 900, (70, 140, 90), n=7, seed=15, tex='leaves')
    ground(far, 1100, Tex('leaves', (60, 130, 80), 2))
    mid = b.pen(.45)
    for x in np.arange(-500, 1700, 220):
        palm(mid, x, 1300, 520 + (int(x) % 3) * 60, 1 if int(x) % 2 else -1)
        bush(mid, x + 100, 1300, 1.3, (60, 140, 70))
    ground(mid, 1290, Tex('leaves', (70, 140, 70), 4))
    st = b.pen(1.0)
    ground(st, BACK, Tex('dirt', (130, 100, 70), 6))
    bush(st, -300, BACK + 70, 1.4, (60, 140, 70))
    bush(st, 1400, BACK + 70, 1.4, (60, 140, 70))
    fr = b.pen(1.35)
    for x, y, a in ((-480, 300, 30), (1500, 500, 150), (-450, 1900, -20), (1550, 1950, 200)):
        r = math.radians(a)
        fr.blob([(x, y), (x + math.cos(r) * 340 - 60, y + math.sin(r) * 340), (x + math.cos(r) * 520, y + math.sin(r) * 520),
                 (x + math.cos(r) * 340 + 60, y + math.sin(r) * 340 + 40)], (60, 130, 70), n=6)


@_set('city')
def s_city(b):
    _sky_layers(b, n=3)
    far = b.pen(.15)
    r = random.Random(4)
    for x in np.arange(-150, 1300, 120):
        h = r.uniform(300, 650)
        far.rect(x, 1200 - h, x + 110, 1250, shade((150, 170, 200), r.uniform(.85, 1.05)), r=0)
    ground(far, 1230, (130, 150, 170))
    mid = b.pen(.45)
    cs = ['#E9B872', '#8DB4D6', '#E58F7A', '#B4C99A', '#D9C2E8']
    for i, x in enumerate(np.arange(-600, 1750, 260)):
        building(mid, x, 1300, 230, 520 + (i * 137) % 380, cs[i % 5], seed=i)
    ground(mid, 1290, (150, 150, 160))
    st = b.pen(1.0)
    ground(st, BACK, Tex('stone', (196, 192, 186), 5))
    st.rect(-800, BACK + 330, 1900, 2600, Tex('dirt', (90, 92, 100), 3), r=0)
    for x in range(-700, 1900, 260):
        st.rect(x, BACK + 470, x + 130, BACK + 490, (240, 240, 240), r=4, iw=0)
    lamp_post(st, -260, BACK + 40)
    lamp_post(st, 1340, BACK + 40)


@_set('office', interior=True)
def s_office(b):
    far = b.pen(.6)
    ground(far, -1000, Tex('plaster', (214, 226, 232), 2))
    window(far, 300, 650, 600, 640, (150, 200, 235))
    far.rect(-200, 1250, 1300, 1330, (190, 200, 210), r=0)
    frame_pic(far, 870, 560, 260, 200)
    mid = b.pen(.82)
    shelf(mid, 1050, 880, 360, ['book', 'book', 'box', 'plant', 'book'])
    mid.rect(-120, 1000, 80, 1340, (200, 110, 70), r=10)
    bush(mid, -20, 1010, 1.2)
    st = b.pen(1.0)
    ground(st, BACK, Tex('planks', (196, 150, 104), 4))
    st.rect(700, BACK - 160, 1500, BACK + 10, Tex('wood', (150, 100, 60), 4), r=6)
    st.rect(1000, BACK - 360, 1240, BACK - 180, (60, 60, 72), r=10)
    st.rect(1015, BACK - 345, 1225, BACK - 195, (120, 200, 240), r=4, iw=0)
    st.rect(1105, BACK - 180, 1135, BACK - 160, (60, 60, 72), r=2)


@_set('room', interior=True)
def s_room(b):
    far = b.pen(.6)
    ground(far, -1000, Tex('wallpaper', (238, 216, 184), 2))
    window(far, 760, 640, 420, 520)
    curtain(far, 520, 600, 340, 960, (90, 150, 130))
    curtain(far, 920, 1000, 340, 960, (90, 150, 130))
    frame_pic(far, 140, 600, 240, 190)
    far.rect(-200, 1260, 1300, 1330, (200, 170, 130), r=0)
    mid = b.pen(.82)
    mid.rect(-150, 1080, 420, 1340, (200, 90, 80), r=30)
    mid.rect(-180, 980, 450, 1120, (210, 100, 90), r=40)
    mid.rect(1150, 860, 1166, 1340, (70, 70, 80), r=4)
    mid.poly([(1080, 860), (1240, 860), (1205, 760), (1115, 760)], (250, 220, 150))
    st = b.pen(1.0)
    ground(st, BACK, Tex('planks', (186, 136, 92), 6))
    st.ellipse(540, BACK + 330, 520, 110, Tex('fabric', (120, 160, 200), 3))


@_set('lab', interior=True)
def s_lab(b):
    far = b.pen(.6)
    ground(far, -1000, Tex('stone', (220, 236, 238), 2))
    far.rect(150, 380, 930, 860, (40, 70, 60), r=6)
    far.rect(150, 380, 930, 860, None, r=6, ink=(150, 100, 60), iw=10)
    for i, t in enumerate(('E = mc²', 'H₂O + ?', '1 + 1 = 2')):
        far.text(540, 470 + i * 140, t, 70, (240, 240, 230), 'xbold')
    mid = b.pen(.82)
    shelf(mid, -100, 880, 360, ['flask', 'jar', 'flask', 'jar'], 5)
    shelf(mid, 1180, 820, 360, ['jar', 'flask', 'book', 'flask'], 6)
    st = b.pen(1.0)
    ground(st, BACK, Tex('marble', (226, 232, 236), 5))
    st.rect(-650, BACK - 140, -60, BACK + 20, (230, 235, 240), r=6)
    for x, c in ((-520, (240, 90, 120)), (-380, (120, 220, 120)), (-240, (110, 170, 250))):
        st.poly([(x - 14, BACK - 260), (x + 14, BACK - 260), (x + 14, BACK - 210), (x + 46, BACK - 140), (x - 46, BACK - 140), (x - 14, BACK - 210)], (225, 240, 245), iw=2.4)
        st.poly([(x - 30, BACK - 180), (x + 30, BACK - 180), (x + 46, BACK - 140), (x - 46, BACK - 140)], c, ink=None)


@_set('classroom', interior=True)
def s_class(b):
    far = b.pen(.6)
    ground(far, -1000, Tex('plaster', (236, 228, 200), 2))
    far.rect(100, 380, 980, 900, (40, 80, 60), r=6)
    far.rect(100, 380, 980, 900, None, r=6, ink=(150, 100, 60), iw=10)
    far.rect(-200, 1250, 1300, 1330, (180, 150, 110), r=0)
    mid = b.pen(.82)
    for x in (-250, 1300):
        mid.rect(x - 110, 1150, x + 110, 1180, Tex('wood', (170, 120, 70), 2), r=4)
        mid.rect(x - 90, 1180, x - 76, 1340, (90, 90, 100), r=3)
        mid.rect(x + 76, 1180, x + 90, 1340, (90, 90, 100), r=3)
    st = b.pen(1.0)
    ground(st, BACK, Tex('planks', (200, 160, 112), 5))


@_set('bridge')
def s_bridge(b):
    _sky_layers(b)
    far = b.pen(.15)
    mountains(far, b, (120, 140, 160), n=4, seed=17, y0=1050)
    hills(far, 1140, (110, 170, 90), n=5, seed=18)
    ground(far, 1170, Tex('grass', (110, 170, 90), 2))
    mid = b.pen(.45, bob=3)
    ground(mid, 1200, Tex('water', (80, 160, 210), 3))
    mid.poly([(-700, 1190), (-120, 1190), (40, 1300), (-700, 1300)], Tex('grass', (120, 175, 90), 4))
    mid.poly([(1800, 1190), (1150, 1190), (1000, 1300), (1800, 1300)], Tex('grass', (120, 175, 90), 5))
    mid.poly([(-160, 1010), (1240, 1010), (1240, 1060), (1040, 1060), (980, 1000 + 160), (100, 1160), (40, 1060), (-160, 1060)], Tex('stone', (180, 170, 156), 6))
    mid.ellipse(540, 1200, 400, 150, (80, 160, 210), ink=None)
    st = b.pen(1.0)
    ground(st, BACK, Tex('grass', (120, 176, 88), 6))
    st.poly([(-800, BACK + 200), (1900, BACK + 160), (1900, 2600), (-800, 2600)], Tex('dirt', (176, 146, 106), 4))


@_set('market')
def s_market(b):
    _sky_layers(b, n=3)
    far = b.pen(.15)
    hills(far, 1150, (120, 175, 95), n=5, seed=19)
    ground(far, 1180, Tex('grass', (120, 175, 95), 2))
    mid = b.pen(.45)
    ground(mid, 1290, Tex('stone', (190, 175, 150), 3))
    for i, x in enumerate(np.arange(-500, 1700, 300)):
        house(mid, x, 1080, 260, 260, ['#F1DDB8', '#F4C9A0', '#EAD7C6'][i % 3], '#B5482F', seed=i + 20, door=False)
    for i, x in enumerate((-200, 250, 840, 1290)):
        awning_stall(mid, x, 1300, (230, 80, 70), (250, 245, 235), seed=i, goods='fruit' if i % 2 else 'box')
    st = b.pen(1.0)
    ground(st, BACK, Tex('cobble', (190, 170, 146), 6))


@_set('mountain')
def s_mountain(b):
    _sky_layers(b, n=3)
    far = b.pen(.15)
    mountains(far, b, (130, 150, 175), n=4, hmin=600, hmax=900, seed=21, y0=1150)
    ground(far, 1180, Tex('snow', (238, 244, 250), 2))
    mid = b.pen(.45)
    ground(mid, 1280, Tex('snow', (240, 246, 252), 3), wav=30)
    for x in np.arange(-500, 1700, 180):
        pine(mid, x, 1300, 340 + (int(x) % 4) * 40, snow=True)
    st = b.pen(1.0)
    ground(st, BACK, Tex('snow', (244, 248, 252), 4), wav=8)
    st.blob([(1250, 1560), (1300, 1470), (1460, 1480), (1500, 1570)], Tex('rock', (150, 150, 162), 3))


@_set('shop', interior=True)
def s_shop(b):
    far = b.pen(.6)
    ground(far, -1000, Tex('wallpaper', (220, 236, 222), 2))
    for y in (520, 760, 1000):
        shelf(far, 540, y, 1100, ['box', 'jar', 'box', 'jar', 'box', 'book', 'jar', 'box', 'jar'], int(y))
    far.rect(-200, 1250, 1300, 1330, (170, 200, 180), r=0)
    mid = b.pen(.82)
    mid.rect(380, 1000, 1500, 1340, Tex('wood', (170, 110, 60), 3), r=8)
    mid.rect(1150, 860, 1380, 1000, (80, 85, 100), r=10)
    mid.rect(1180, 880, 1350, 940, (140, 230, 160), r=4, iw=0)
    st = b.pen(1.0)
    ground(st, BACK, Tex('marble', (232, 228, 220), 4))


@_set('bank', interior=True)
def s_bank(b):
    far = b.pen(.6)
    ground(far, -1000, Tex('marble', (226, 220, 206), 2))
    far.circle(540, 820, 340, Tex('metal', (170, 176, 188), 2))
    far.circle(540, 820, 250, Tex('metal', (150, 156, 170), 3))
    for a in range(0, 360, 60):
        r = math.radians(a)
        far.line([(540, 820), (540 + math.cos(r) * 150, 820 + math.sin(r) * 150)], 22, (110, 116, 130))
    far.circle(540, 820, 60, (240, 200, 70))
    mid = b.pen(.82)
    for x in (-250, 100, 980, 1330):
        column(mid, x, 60, 1340, 100, (236, 230, 214))
    st = b.pen(1.0)
    ground(st, BACK, Tex('marble', (236, 228, 210), 5))
    for i in range(6):
        st.rect(1200 + (i % 3) * 30, BACK + 80 - i * 36, 1350 + (i % 3) * 30, BACK + 112 - i * 36, (246, 196, 52), r=6, iw=2.4)


@_set('studio', interior=True)
def s_studio(b):
    far = b.pen(.6)
    ground(far, -1000, (66, 190, 180))
    cx, cy = 540, 760
    for i in range(18):
        a0, a1 = i * 20, i * 20 + 10
        pts = [(cx, cy)] + [(cx + 3000 * math.cos(math.radians(a)), cy + 3000 * math.sin(math.radians(a))) for a in (a0, a1)]
        far.poly(pts, (92, 206, 196), ink=None)
    st = b.pen(1.0)
    ground(st, BACK, Tex('plaster', (246, 210, 90), 2))
    st.ellipse(540, BACK + 170, 560, 120, Tex('plaster', (250, 226, 120), 3))


@_set('space')
def s_space(b):
    far = b.pen(.1)
    ground(far, -1000, (14, 18, 46))
    r = random.Random(5)
    for _ in range(220):
        x, y = r.uniform(-200, 1300), r.uniform(-200, 2100)
        far.circle(x, y, r.choice((2, 3, 4)), (255, 250, 220), ink=None)
    far.circle(860, 420, 180, Tex('plaster', (220, 130, 90), 3))
    far.ellipse(860, 420, 300, 50, None, (240, 210, 160), 10)
    mid = b.pen(.5)
    mid.circle(-60, 900, 120, Tex('rock', (150, 160, 200), 4))
    st = b.pen(1.0)
    ground(st, BACK, Tex('rock', (170, 170, 186), 5), wav=20)
    for x, y, rr in ((100, BACK + 120, 70), (1300, BACK + 200, 90), (700, BACK + 420, 50)):
        st.ellipse(x, y, rr * 1.6, rr * .5, Tex('rock', (130, 130, 146), 6))


SET_NAMES = sorted(SETS)
_BUILT = {}
CACHE = os.environ.get('CARTOON_CACHE', os.path.expanduser('~/.cache/cartoon-short/sets'))


def _src_hash():
    h = hashlib.sha1()
    for fn in ('world.py', 'gfx.py'):
        with open(os.path.join(os.path.dirname(__file__), fn), 'rb') as fh:
            h.update(fh.read())
    return h.hexdigest()[:10]


_HASH = _src_hash()


def _cdir(name, light_name, seed):
    return os.path.join(CACHE, f'{name}-{light_name}-{seed}-{_HASH}')


def cached(name, light_name, seed=1):
    return (name, light_name, seed) in _BUILT or os.path.exists(os.path.join(_cdir(name, light_name, seed), 'meta.json'))


def build(name, light_name, seed=1):
    """-> (sky RGBA W x H, [Layer...], light) cached in memory and on disk per (set, light, seed)."""
    key = (name, light_name, seed)
    if key in _BUILT:
        return _BUILT[key]
    fn = SETS[name]
    lt = light(light_name if not (fn.interior and light_name == 'day') else 'indoor')
    d = _cdir(*key)
    mpath = os.path.join(d, 'meta.json')
    if os.path.exists(mpath):
        with open(mpath) as fh:
            meta = json.load(fh)
        sky = Image.fromarray(np.load(os.path.join(d, 'sky.npy')), 'RGBA')
        layers = [Layer(m['p'], m['X0'], m['Y0'], Image.fromarray(np.load(os.path.join(d, f'l{i}.npy')), 'RGBA'), m['drift'], m['bob'])
                  for i, m in enumerate(meta)]
    else:
        b = Builder(seed)
        fn(b)
        sky = grade(sky_image(lt, fn.interior), dict(lt, haze=0), 0) if not fn.interior else sky_image(lt, True)
        layers = b.layers(lt)
        try:
            os.makedirs(d, exist_ok=True)
            np.save(os.path.join(d, 'sky.npy'), np.asarray(sky))
            for i, L in enumerate(layers):
                np.save(os.path.join(d, f'l{i}.npy'), np.asarray(L.img))
            with open(mpath + '.tmp', 'w') as fh:
                json.dump([dict(p=L.p, X0=L.X0, Y0=L.Y0, drift=L.drift, bob=L.bob) for L in layers], fh)
            os.replace(mpath + '.tmp', mpath)
        except OSError:
            pass
    out = (sky, layers, lt)
    _BUILT[key] = out
    return out
