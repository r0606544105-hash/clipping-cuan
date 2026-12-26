"""Environment detail for the 1,000-steps world: stone texture, puddles, light pools, depth layers,
clouds, fog, layered rain with splashes, foreground foliage, lens drops, embers, contact shadows,
Ego's live stream UI.  All drawing is deterministic (seeded by world position or frame)."""
import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from drawing import Painter, clamp, mix, color, rgb
from rig import smooth
from fx import sprite, put
import story as S

R0 = np.random.default_rng(7)
N = len(S.RISERS) + 2
TREAD = [dict(j1=R0.uniform(15, 50), j2=R0.uniform(55, 95), moss=R0.uniform() < .35, mx=R0.uniform(5, 80),
              puddle=R0.uniform() < .4, px=R0.uniform(20, 70), pw=R0.uniform(18, 34),
              tone=R0.uniform(-.08, .08), chip=R0.uniform() < .3, cx=R0.uniform(10, 90)) for _ in range(N)]
CLOUDS = [(R0.uniform(-100, 640), R0.uniform(40, 420), R0.uniform(90, 220), R0.uniform(.4, 1.0), R0.uniform(4, 12))
          for _ in range(16)]
DROPS = [(R0.uniform(30, 510), R0.uniform(60, 900), R0.uniform(5, 14), R0.uniform(0, 10)) for _ in range(14)]
TREES = [(R0.uniform(-1500, 9000), R0.uniform(.7, 1.3)) for _ in range(90)]


def tread_list():
    """(x0, x1, y, i) for every tread: the flat run after each riser, then the top platform."""
    out = []
    for i, r in enumerate(S.RISERS):
        nxt = S.RISERS[i + 1] if i + 1 < len(S.RISERS) else S.X_TOP + 2600
        out.append((r, nxt, S.gy(r + 1), i))
    return out


TREADS = tread_list()


def mood(a):
    return S.storm(a), S.dawn(a)


# ------------------------------------------------------------------ sky additions
def clouds(im, a, cam):
    st, dw = mood(a)
    p = Painter(im)
    base_c = color(color('#141b33', '#20242d', st), '#e9a08e', dw)
    lit = color(color('#3a4670', '#3a3f4a', st), '#ffd0a0', dw)
    dens = .35 + .65*st
    ox = cam[0]*.004
    for i, (x, y, w, al, sp) in enumerate(CLOUDS):
        if i > 6 + int(10*dens):
            break
        xx = (x + a*sp*(1 + 2*st) - ox*60) % 900 - 180
        yy = y - (cam[1] + 1300)*.004
        for k in range(4):
            dx = (k - 1.5)*w*.32
            p.ellipse((xx + dx - w*.35, yy - w*.16 + 10*math.sin(k*2 + i), xx + dx + w*.35, yy + w*.16), base_c, a=al*.5*dens)
        p.ellipse((xx - w*.45, yy - w*.2, xx + w*.45, yy - w*.05), lit, a=al*.18*dens)


def depth_layer(im, a, cam, d, kind):
    """A layer at depth d (0 far .. 1 world): it moves d times as much as the world."""
    cx, cy, z, _ = cam
    zz = z*d
    p = Painter(im, zz, (270 - cx*zz, 520 - cy*zz))
    st, dw = mood(a)
    x_lo = (-60 - p.offset[0])/zz; x_hi = (600 - p.offset[0])/zz
    if kind == 'cliff':
        rock = color(color('#141a2b', '#16181e', st), '#4a3446', dw)
        fog = color(color('#2a3456', '#30343d', st), '#d99a8a', dw)
        pts = [(x_lo - 50, 6000)]
        for x in np.arange(x_lo - 50, x_hi + 60, 40):
            y = -x*.40 - 650 - 160*abs(math.sin(x/310)) - 60*math.sin(x/97 + 1)
            pts.append((x, y))
        pts.append((x_hi + 60, 6000))
        p.poly(pts, rock)
        p.poly(pts, fog, a=.18 + .25*st)
        for x, sc in TREES:
            if x_lo - 100 < x < x_hi + 100:
                y = -x*.40 - 650 - 160*abs(math.sin(x/310)) - 60*math.sin(x/97 + 1) + 8
                sway = (3 + 9*st)*math.sin(a*1.7 + x)
                h = 120*sc
                for k in range(4):
                    w = (40 - 8*k)*sc
                    ty = y - k*h*.24
                    p.poly([(x - w, ty), (x + sway*(k + 1)/4, ty - h*.42), (x + w, ty)], color(rock, '#0a0d16', .3))
                p.rect((x - 3*sc, y - 6, x + 3*sc, y + 20), '#0a0d16')
    else:   # far ridge with mist
        rock = color(color('#1b2340', '#1c1f27', st), '#7a5a78', dw)
        pts = [(x_lo - 50, 8000)]
        for x in np.arange(x_lo - 50, x_hi + 60, 60):
            y = -x*.25 - 900 - 260*abs(math.sin(x/520 + 2)) - 90*abs(math.sin(x/170))
            pts.append((x, y))
        pts.append((x_hi + 60, 8000))
        p.poly(pts, rock)


@lru_cache(maxsize=4)
def fog_sprite(w, h, seed):
    rng = np.random.default_rng(seed)
    n = rng.uniform(0, 1, (h//8 + 2, w//8 + 2)).astype(np.float32)
    im = Image.fromarray((n*255).astype('uint8')).resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(h/6))
    arr = np.asarray(im).astype(np.float32)/255
    y = np.linspace(-1, 1, h)[:, None]
    arr = arr*(1 - y**2)**1.5
    return arr


def fog(im, a, cam, near=False):
    st, dw = mood(a)
    amt = (.10 + .30*st + .12*dw) if not near else (.05 + .22*st)
    if amt < .03:
        return
    W, Hh = im.size
    fh = round(W*.55)
    arr = fog_sprite(W*2, fh, 3 if near else 5)
    c = np.array(rgb(color(color('#7b8bb8', '#9aa3b2', st), '#ffd8c0', dw)), np.float32)
    sp = 25 if near else 9
    off = int((a*sp*W/540 + cam[0]*cam[2]*(.6 if near else .2)*W/540) % W)
    band = arr[:, off:off + W]
    if band.shape[1] < W:
        band = np.concatenate([band, arr[:, :W - band.shape[1]]], axis=1)
    ys = [int(Hh*.62), int(Hh*.30)] if not near else [int(Hh*.80)]
    img = np.asarray(im).astype(np.float32)
    for k, y0 in enumerate(ys):
        y0 = y0 + int((cam[1] + 1300)*cam[2]*.05*(1 + k)) % 200 - 100
        y1 = min(Hh, y0 + fh); ya = max(0, y0)
        if y1 <= ya:
            continue
        m = band[ya - y0:y1 - y0, :, None]*amt*(1 - .4*k)
        img[ya:y1] = img[ya:y1]*(1 - m) + c*m
    im.paste(Image.fromarray(np.clip(img, 0, 255).astype('uint8')))


# ------------------------------------------------------------------ stairs detail
def stone_cols(a):
    st, dw = mood(a)
    top = color(color('#46506b', '#3c414c', st), '#8a6a6a', dw)
    face = color(color('#2b3247', '#272a33', st), '#5a4250', dw)
    joint = color('#0c0f16', '#1a1216', dw)
    moss = color(color('#2c4a34', '#263a2e', st), '#5f7a48', dw)
    return top, face, joint, moss


def stairs_detail(p, a, vis):
    x_lo, x_hi = vis[:2]
    top, face, joint, moss = stone_cols(a)
    st, dw = mood(a)
    y_lo, y_hi = vis[2], vis[3]
    for x0, x1, y, i in TREADS:
        if x1 < x_lo - 20 or x0 > x_hi + 20 or y > y_hi + 50 or y < y_lo - 600:
            continue
        x1v = min(x1, x0 + 1600)
        tr = TREAD[i % N]
        # block courses in the flank under this tread
        yy = y
        row = 0
        while yy < min(y_hi + 40, y + 520):
            off = 0 if row % 2 == 0 else 52
            for jx in np.arange(x0 + off, x1v, 105):
                if x0 < jx < x1v:
                    p.line([(jx, yy + 2), (jx, yy + S.RISE)], joint, 1.5, a=.55)
            p.line([(x0, yy + S.RISE), (x1v, yy + S.RISE)], joint, 1.5, a=.5)
            if (row + i) % 5 == 2:
                p.rect((x0 + 8, yy + 6, min(x1v, x0 + 60), yy + S.RISE - 4), '#000000', a=.10)
            yy += S.RISE; row += 1
        # tread top surface (a little depth) and the worn lip
        p.rect((x0, y - 9, x1v, y + 2), color(top, '#ffffff', max(0, tr['tone'])), a=.95)
        p.line([(x0, y - 9), (x1v, y - 9)], color(top, '#ffffff', .25), 1.2, a=.7)
        p.line([(x0, y + 2), (x1v, y + 2)], joint, 2, a=.6)
        if x1 - x0 < 200:
            p.line([(x0 + tr['j1'], y - 9), (x0 + tr['j1'] - 3, y + 2)], joint, 1.2, a=.6)
            if tr['chip']:
                cx = x0 + tr['cx']
                p.poly([(cx - 6, y + 2), (cx, y + 8), (cx + 7, y + 2)], joint, a=.6)
            if tr['moss']:
                mx = x0 + tr['mx']
                for k in range(5):
                    p.ellipse((mx + k*5 - 4, y - 12 - (k % 2)*3, mx + k*5 + 4, y - 4), moss, a=.85)
        # puddles (wet storm, still wet at dawn)
        wet = max(st, .6*dw if S.seg_name(a) in ('c5', 'c6') else 0)
        if tr['puddle'] and wet > .1 and x1 - x0 < 200:
            px = x0 + tr['px']; w = tr['pw']
            sky_c = color(color('#5a6a9a', '#6d7584', st), '#ffcf9a', dw)
            p.ellipse((px - w, y - 7, px + w, y - 2), sky_c, a=.55*wet)
            p.line([(px - w*.6, y - 5.5), (px + w*.2, y - 5.5)], '#ffffff', 1, a=.5*wet)
            if st > .3:
                ph = (a*1.7 + i*.37) % 1
                rw = w*(.2 + .8*ph)
                p.line([(px - rw, y - 4.5), (px + rw, y - 4.5)], '#dfe8ff', 1, a=.5*(1 - ph)*st)


def lantern_xs():
    return [-250.0] + [S.RISERS[k] + 60 for k in range(5, len(S.RISERS), 6)] + [S.X_TOP + 60]


LANTERN_X = lantern_xs()


def lantern_on(a):
    return 1 - smooth((S.dawn(a) - .6)/.35)


def light_pools(p, a, vis):
    on = lantern_on(a)
    if on < .02:
        return
    x_lo, x_hi = vis[:2]
    st, _ = mood(a)
    for i, x in enumerate(LANTERN_X):
        if not (x_lo - 400 < x < x_hi + 400):
            continue
        fl = .85 + .15*math.sin(a*9 + i*2.3)
        y = S.gy(x)
        p.glow(x + 20, y - 6, 260, '#ff9a3c', .22*on*fl)
        p.glow(x, y - 6, 90, '#ffc070', .35*on*fl)
        # reflection streak on the wet stone below the lantern
        if st > .2:
            for k in range(6):
                p.rect((x - 6 + k*.4, y + 2 + k*9, x + 6 - k*.4, y + 8 + k*9), '#ffb060', a=.18*on*st*(1 - k/6))


def embers(p, a, vis):
    on = lantern_on(a)
    if on < .05:
        return
    x_lo, x_hi = vis[:2]
    st, _ = mood(a)
    for i, x in enumerate(LANTERN_X):
        if not (x_lo - 100 < x < x_hi + 100):
            continue
        y0 = S.gy(x) - 180
        for k in range(7):
            ph = (a*.6 + k*.143 + i*.37) % 1
            ex = x + 18*math.sin(k*2.1 + a*2) + ph*(40 + 140*st)*(1 if k % 2 else -.4)
            ey = y0 - ph*160
            p.ellipse((ex - 1.6, ey - 1.6, ex + 1.6, ey + 1.6), '#ffb84d', a=on*(1 - ph)*.9)


def gate_detail(p, a):
    st, dw = mood(a)
    x0, y0 = S.X_GATE, S.Y_TOP
    c = color('#2a2f3e', '#3a2a36', dw)
    hi = color('#4a5266', '#d08a6a', dw)
    for side in (-1, 1):
        px = x0 + side*135
        for k in range(7):
            p.line([(px - 15, y0 - 40 - k*44), (px + 15, y0 - 40 - k*44)], '#0c0f16', 1.5, a=.6)
        p.line([(px + 15*side*-1, y0), (px + 15*side*-1, y0 - 330)], hi, 2, a=.7)
        # hanging lantern under the beam
        lx, ly = x0 + side*70, y0 - 270
        p.line([(lx, y0 - 285), (lx, ly - 14)], '#222630', 2)
        on = lantern_on(a)
        p.rect((lx - 12, ly - 14, lx + 12, ly + 16), '#ffd98a' if on > .3 else '#8a6a50', radius=6)
        if on > .02:
            p.glow(lx, ly, 70, '#ffb050', .6*on)
    # rope with paper strips swaying
    pts = [(x0 - 120 + k*20, y0 - 292 + 12*math.sin(math.pi*k/12)) for k in range(13)]
    p.line(pts, '#c9b48a', 3)
    for k in range(2, 12, 3):
        x, y = pts[k]
        sw = (4 + 10*st)*math.sin(a*3 + k)
        p.poly([(x - 5, y), (x + 5, y), (x + 5 + sw, y + 26), (x - 5 + sw, y + 26)], '#f2efe6')
    # low stone wall on the platform
    for x in np.arange(S.X_TOP + 20, S.X_TOP + 2400, 60):
        p.rect((x, y0 - 34, x + 52, y0), color(c, '#000000', .2))
        p.line([(x, y0 - 34), (x + 52, y0 - 34)], hi, 1.5, a=.6)


# ------------------------------------------------------------------ actors in the light
def contact_shadows(p, bodies):
    for actor, s in bodies.items():
        for key in ('foot', 'farfoot'):
            x, y = s[key]
            g = S.gy(x)
            h = g - 9 - y
            if -2 < h < 60:
                k = 1 - h/60
                p.ellipse((x - 18*k - 4, g - 3, x + 22*k + 4, g + 2), '#000000', a=.45*k)


def warm_rim(actor_x, a):
    on = lantern_on(a)
    d = min(abs(actor_x - x) for x in LANTERN_X)
    return on*clamp(1 - d/320)


# ------------------------------------------------------------------ rain, splashes, lens
def rain_layers(im, a, cam, t):
    st = S.storm(a)
    if st < .02:
        return
    p = Painter(im)
    rng = np.random.default_rng(1234)
    wind = (60 + 240*st)
    for layer, (n, speed, length, width, alpha) in enumerate(((260, 950, 18, .9, .30), (150, 1300, 30, 1.4, .40),
                                                              (26, 1900, 90, 3.2, .22))):
        cnt = int(n*st)
        u = rng.uniform(0, 1, n); v = rng.uniform(0, 1, n); sp = rng.uniform(.8, 1.2, n)
        par = (.12, .25, .6)[layer]
        for i in range(cnt):
            y = (v[i]*1100 + t*speed*sp[i] - cam[1]*cam[2]*par) % 1100 - 60
            x = (u[i]*700 + t*wind*sp[i]*(1 + layer*.4) - cam[0]*cam[2]*par) % 700 - 80
            dx = -length*wind/speed
            c = '#c9d6f2' if layer < 2 else '#e8eefc'
            p.line([(x, y), (x + dx*.6, y - length)], c, width, a=alpha)


def splashes(p, a, vis, t):
    st = S.storm(a)
    if st < .2:
        return
    x_lo, x_hi = vis[:2]
    rng = np.random.default_rng(int(t*60) + 11)
    for x0, x1, y, i in TREADS:
        if x1 < x_lo or x0 > x_hi:
            continue
        for _ in range(1 if x1 - x0 < 200 else 6):
            if rng.uniform() > .7*st:
                continue
            x = rng.uniform(x0 + 4, min(x1, x0 + 1600) - 4)
            r = rng.uniform(3, 7)
            for ang in (-60, -90, -120):
                aa = math.radians(ang)
                p.line([(x, y - 9), (x + math.cos(aa)*r, y - 9 + math.sin(aa)*r)], '#dfe8ff', 1, a=.6)


def lens_drops(im, a, t, cam):
    st = S.storm(a)
    if st < .4 or cam[2] < 1.25:
        return
    p = Painter(im)
    amt = clamp((st - .4)/.4)*clamp((cam[2] - 1.25)/.3)
    for x, y, r, ph in DROPS:
        yy = y + (t*8*(1 + ph % 3) if ph > 6 else 0)
        p.ellipse((x - r, yy - r*1.1, x + r, yy + r*1.1), '#0b0e16', a=.18*amt)
        p.ellipse((x - r*.8, yy - r*.9, x + r*.8, yy + r*.9), '#aab8d8', a=.10*amt)
        p.ellipse((x - r*.45, yy - r*.7, x - r*.05, yy - r*.25), '#ffffff', a=.55*amt)


# ------------------------------------------------------------------ foreground
@lru_cache(maxsize=2)
def foliage_sprite(k, seed):
    w, h = round(260*k), round(420*k)
    im = Image.new('RGBA', (w, h))
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(seed)
    for _ in range(26):
        bx = rng.uniform(.1, .9)*w; by = h
        ln = rng.uniform(.45, 1)*h; bend = rng.uniform(-.35, .35)*w
        pts = [(bx - 6*k, by), (bx + bend, by - ln), (bx + 6*k, by)]
        d.polygon(pts, fill=(6, 8, 12, 255))
    for _ in range(18):
        cx, cy = rng.uniform(0, w), rng.uniform(.2, .8)*h
        r = rng.uniform(14, 30)*k
        d.ellipse((cx - r, cy - r*.5, cx + r, cy + r*.5), fill=(6, 8, 12, 255))
    return im.filter(ImageFilter.GaussianBlur(7*k))


FG_SHOTS = ('race_track', 'dis_rain', 'run2_follow', 'storm_mot', 'start_wide', 'gate_wide', 'dawn_crane', 'crane_wide')


def foreground(im, t, cam):
    name = S.shot(t)[1][2]
    if name not in FG_SHOTS:
        return
    k = im.width/540
    spr = foliage_sprite(k, 3)
    st = S.storm(S.act(t))
    for i, base in enumerate((-60, 420, 980)):
        x = (base - cam[0]*cam[2]*1.35) % 1500 - 300
        sway = (2 + 8*st)*math.sin(t*2 + i)
        y = 960 - 300 + (i % 2)*40
        put(im, spr, x + sway, y + 210, 'mb', .92)


# ------------------------------------------------------------------ Ego's live stream
def live_ui(im, p0, a, t, bodies):
    if a >= S.DEAD_PHONE + .4 or S.seg_name(a) in ('c4', 'c5', 'c6'):
        return
    hx, hy = bodies['ego']['hand']
    sx, sy = p0.p((hx, hy))
    k = im.width/540
    sx /= k; sy /= k
    if not (-40 < sx < 580 and -40 < sy < 1000) or p0.zoom < .6:
        return
    v = S.viewers(a)
    txt = f'LIVE  {v/1000:.1f}K' if v >= 1000 else f'LIVE  {v}'
    chip = sprite(txt, round(11*k), '#ffffff', None, face='Poppins-Bold.ttf')
    w = chip.width/k + 18
    p = Painter(im)
    p.rect((sx - w/2, sy - 46, sx + w/2, sy - 26), '#ff2d55' if v > 0 else '#555a66', radius=10)
    put(im, chip, sx, sy - 36, 'mm')
    for t0, text in S.COMMENTS:
        dt = a - t0
        if 0 <= dt < 1.4:
            q = dt/1.4
            put(im, sprite(text, round(12*k), '#ffffff', '#ff6ad5', face='Poppins-Bold.ttf'),
                sx + 30 + 10*math.sin(t0*3), sy - 60 - q*90, 'lm', (1 - q)*.95)


# ------------------------------------------------------------------ lit actors
def light_actor(im, s, p0, a, halo, strength, band):
    """Actor with soft ambient shading: lit from above/behind, darker legs, tinted by the mood."""
    from fx import actor_layer
    layer = actor_layer(im.size, s, p0, band)
    box = layer.getbbox()
    if not box:
        return
    k = im.width/540
    pad = round(k*26*p0.zoom)
    box = (max(0, box[0]-pad), max(0, box[1]-pad), min(im.width, box[2]+pad), min(im.height, box[3]+pad))
    crop = layer.crop(box)
    mask = crop.getchannel('A')
    for radius, alpha in ((11, .30), (4, .45)):
        g = mask.filter(ImageFilter.GaussianBlur(radius*k*p0.zoom)).point(lambda v: round(v*alpha*strength))
        im.paste(Image.new('RGBA', crop.size, (*rgb(halo), 255)), box[:2], g)
    st, dw = mood(a)
    arr = np.asarray(crop).astype(np.float32)
    h = arr.shape[0]
    y = np.linspace(0, 1, h)[:, None, None]
    shade = 1 - .26*y**1.4                                        # legs fall into shadow
    amb = np.array(rgb(color(color('#c9d4ff', '#b8c0cc', st), '#ffd2a8', dw)), np.float32)/255
    rim = warm_rim(s['hip'][0], a)
    warm = np.array([1.0, .78, .5], np.float32)
    tint = (amb*(1 - .35*rim) + warm*.35*rim)*.45 + .55
    arr[..., :3] = arr[..., :3]*shade*tint
    # wet sheen highlight down the front edge during the storm
    if st > .3:
        m = arr[..., 3:4]/255
        edge = np.clip(m - np.roll(m, round(3*k*p0.zoom), axis=1), 0, 1)
        arr[..., :3] = arr[..., :3] + edge*90*st
    out = Image.fromarray(np.clip(arr, 0, 255).astype('uint8'), 'RGBA')
    im.paste(out, box[:2], out)
