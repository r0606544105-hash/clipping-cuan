"""Frame compositor for "Boss vs Manager vs Employee" (comeback cut).

Stage 540 x 960 (rendered at 1080 x 1920).  Three stacked lanes; in each lane
the actor is drawn in world units (floor SOLE = 827) through its own camera.
All text sits in x 18..190 (left column) or centred in the header, clear of
the Shorts/TikTok right-hand button rail and the bottom caption overlay.
"""
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'common'))

from drawing import Painter, clamp, mix, color, rgb
from poses import limb
from rig import smooth
import story as S

CORE = '#f7f7f4'
BG = (9, 10, 13)
ACCENT = {'boss': '#ffc23d', 'manager': '#b58cff', 'employee': '#7fdcff'}
LANES = {'boss': (186, 388), 'manager': (396, 598), 'employee': (606, 808)}
Z = .66
ACT_X = 117.5                     # world x 125 (chair back) -> stage 200
FONT_DIR = ROOT/'common/assets/fonts'


@lru_cache(maxsize=16)
def ttf(name, px):
    return ImageFont.truetype(str(FONT_DIR/name), max(1, px))


@lru_cache(maxsize=512)
def sprite(text, px, fill, glow, face='Anton.ttf', track=0):
    """Text sprite at output resolution: shadow, coloured bloom, crisp fill."""
    f = ttf(face, px)
    chars = list(text)
    widths = [f.getlength(c) + track for c in chars]
    pad = round(px*.5)
    asc, desc = f.getmetrics()
    w = math.ceil(sum(widths)) + 2*pad
    h = asc + desc + 2*pad
    ink = Image.new('RGBA', (w, h)); bloom = Image.new('RGBA', (w, h)); shade = Image.new('RGBA', (w, h))
    di, db, ds = ImageDraw.Draw(ink), ImageDraw.Draw(bloom), ImageDraw.Draw(shade)
    x = pad
    for c, cw in zip(chars, widths):
        ds.text((x + px*.02, pad + px*.05), c, font=f, fill=(0, 0, 0, 200))
        if glow:
            db.text((x, pad), c, font=f, fill=(*rgb(glow), 150), stroke_width=max(1, round(px*.03)),
                    stroke_fill=(*rgb(glow), 150))
        di.text((x, pad), c, font=f, fill=(*rgb(fill), 255))
        x += cw
    shade = shade.filter(ImageFilter.GaussianBlur(px*.05))
    bloom = bloom.filter(ImageFilter.GaussianBlur(px*.22))
    out = Image.alpha_composite(Image.alpha_composite(shade, bloom), ink)
    return out.crop(out.getbbox())


def put(im, spr, x, y, anchor='mm', alpha=1., scale=1.):
    """Paste a sprite at stage coords (x, y)."""
    if alpha <= 0.003:
        return
    if scale != 1:
        spr = spr.resize((max(1, round(spr.width*scale)), max(1, round(spr.height*scale))), Image.LANCZOS)
    if alpha < 1:
        spr = spr.copy()
        spr.putalpha(spr.getchannel('A').point(lambda v: round(v*alpha)))
    k = im.width/540
    px, py = x*k, y*k
    ax = {'l': 0, 'm': .5, 'r': 1}[anchor[0]]
    ay = {'t': 0, 'm': .5, 'b': 1}[anchor[1]]
    im.paste(spr, (round(px - spr.width*ax), round(py - spr.height*ay)), spr)


def lane_painter(im, actor):
    y0, y1 = LANES[actor]
    floor = y1 - 13
    shake = 0.
    return Painter(im, Z, (ACT_X + shake*.4, floor - S.SOLE*Z + shake))


T = [0.]


# ------------------------------------------------------------------ backdrop
@lru_cache(maxsize=4)
def backdrop(w, h):
    k = w/540
    a = np.zeros((h, w, 3), np.float32) + np.array(BG, np.float32)
    yy, xx = np.mgrid[:h, :w]
    v = 1 - .55*np.clip(((xx/w - .5)**2*1.6 + (yy/h - .48)**2*1.1), 0, 1)
    a *= v[:, :, None]
    im = Image.fromarray(np.clip(a, 0, 255).astype('uint8'))
    d = ImageDraw.Draw(im, 'RGBA')
    for actor, (y0, y1) in LANES.items():
        d.rounded_rectangle((10*k, y0*k, 530*k, y1*k), radius=10*k, fill=(16, 18, 23, 255),
                            outline=(40, 44, 52, 255), width=max(1, round(1*k)))
        # floor plane
        fy = (y1 - 13)*k
        d.rectangle((11*k, fy, 529*k, (y1 - 1)*k), fill=(12, 13, 17, 255))
        d.line((11*k, fy, 529*k, fy), fill=(70, 76, 88, 255), width=max(1, round(1.2*k)))
    return im


def lane_light(im, actor, lvl, t):
    """Spotlight cone + accent edge, scaled by the lane level."""
    y0, y1 = LANES[actor]
    k = im.width/540
    acc = ACCENT[actor]
    if S.night(actor, t):
        acc = '#ffd59a'
    layer = Image.new('RGBA', (round(520*k), round((y1 - y0)*k)))
    d = ImageDraw.Draw(layer, 'RGBA')
    cx = 300*k - 10*k
    c = rgb(acc)
    for i in range(9):
        q = i/8
        wtop, wbot = 18*k + 8*k*q, 120*k + 110*k*q
        a = round(10*(1 - q)*lvl)
        d.polygon([(cx - wtop, 0), (cx + wtop, 0), (cx + wbot, layer.height), (cx - wbot, layer.height)],
                  fill=(*c, a))
    layer = layer.filter(ImageFilter.GaussianBlur(6*k))
    im.paste(layer, (round(10*k), round(y0*k)), layer)
    p = Painter(im)
    p.rect((10, y0 + 8, 13.5, y1 - 8), acc, a=.85*lvl, radius=1.5)
    p.glow(cx/k + 10, y1 - 13, 120, acc, .10*lvl)
    p.glow(cx/k + 10, y0 + 4, 46, acc, .35*lvl)


# ------------------------------------------------------------------ actor
def actor_layer(size, s, p0, band):
    im = Image.new('RGBA', size)
    p = p0.clone(im)
    limb(p, [s['farshoulder'], s['farelbow'], s['farhand']], [7.45, 7.45, 6.6], CORE)
    limb(p, [s['hip'], s['farknee'], s['farfoot']], [10.6, 8.9, 7.98], CORE)
    limb(p, [s['hip'], s['knee'], s['foot']], [11.34, 9.55, 8.4], CORE)
    sign = s.get('facing', 1)
    for (x, y), pitch in ((s['farfoot'], s.get('farfoot_pitch', 0)), (s['foot'], s.get('foot_pitch', 0))):
        a = math.radians(pitch)

        def tr(dx, dy):
            return x+dx*sign*math.cos(a)-dy*math.sin(a), y+dx*sign*math.sin(a)+dy*math.cos(a)
        p.path([('M', *tr(-7, -3)), ('Q', *tr(3, -3), *tr(7, 0)), ('Q', *tr(17, 1), *tr(18, 7)),
                ('Q', *tr(18, 9), *tr(14, 9)), ('L', *tr(-7, 9)), ('Q', *tr(-11, 5), *tr(-7, -3))], CORE)
    limb(p, [s['neck'], s['shoulder'], s['hip']], [9.2, 11.0, 11.34], CORE, rounding=.18)
    limb(p, [s['shoulder'], s['elbow'], s['hand']], [8.2, 7.9, 7.0], CORE)
    x, y = s['head']
    p.ellipse((x-35.2, y-35.2, x+35.2, y+35.2), CORE)
    headband(p, s, band)
    return im


def headband(p, s, c):
    """A sweatband in the lane colour: identity at phone size."""
    hx, hy = s['head']; sx, sy = s['shoulder']
    up = math.atan2(hy - sy, hx - sx)
    r = 35.6
    pts_o, pts_i = [], []
    a0, a1 = up - math.radians(62), up + math.radians(70)
    for i in range(17):
        th = mix(a0, a1, i/16)
        pts_o.append((hx + math.cos(th - math.pi/2*0)*0, 0))
    # band = thin ring segment across the forehead, perpendicular to 'up'
    nx, ny = math.cos(up), math.sin(up)          # head axis (towards crown)
    off = 9.0                                    # band centre: a little above the head centre
    pts = []
    for i in range(25):
        u = -1 + 2*i/24
        half = math.sqrt(max(0, r*r - (off + 6*0)**2))
        px_ = hx + nx*off + (-ny)*u*half
        py_ = hy + ny*off + nx*u*half
        pts.append((px_, py_))
    top = [(x + nx*5.5, y + ny*5.5) for x, y in pts]
    bot = [(x - nx*5.5, y - ny*5.5) for x, y in pts[::-1]]
    # clip to the head circle by shrinking ends
    def clipc(q):
        x, y = q
        dx, dy = x - hx, y - hy
        d = math.hypot(dx, dy)
        if d > r:
            return (hx + dx*r/d, hy + dy*r/d)
        return q
    p.poly([clipc(q) for q in top + bot], c)


def composite_actor(im, s, p0, halo, strength, band):
    layer = actor_layer(im.size, s, p0, band)
    box = layer.getbbox()
    if not box:
        return
    k = im.width/540
    pad = round(k*26*p0.zoom)
    box = (max(0, box[0]-pad), max(0, box[1]-pad), min(im.width, box[2]+pad), min(im.height, box[3]+pad))
    crop = layer.crop(box); mask = crop.getchannel('A')
    for radius, alpha in ((11, .30), (4, .45)):
        g = mask.filter(ImageFilter.GaussianBlur(radius*k*p0.zoom)).point(lambda v: round(v*alpha*strength))
        im.paste(Image.new('RGBA', crop.size, (*rgb(halo), 255)), box[:2], g)
    im.paste(crop, box[:2], crop)


# ------------------------------------------------------------------ office set and props (world units)
WOOD = {'boss': ('#4a3324', '#3a281c'), 'manager': ('#30343e', '#262a33'), 'employee': ('#2e333c', '#252a31')}


def own_office(t):
    return S.seg_name(t) == 'b6'


def employee_home(t):
    return S.seg_name(t) == 'b5'


def window(p, actor, t, lvl):
    x0, y0, x1, y1 = 420, 596, 486, 694
    nightw = S.night(actor, t)
    if nightw:
        sky = ('#0d1630', '#1b2748')
    elif S.rainy(actor, t):
        sky = ('#20252e', '#3a414d')
    elif actor == 'employee' and own_office(t):
        sky = ('#2a4f7a', '#6aa6d6')
    else:
        sky = ('#24456b', '#5a8fc0')
    for i in range(8):
        q = i/7
        p.rect((x0, mix(y0, y1, q), x1, mix(y0, y1, min(1, q + 1/7)) + .5), color(sky[0], sky[1], q))
    if nightw:
        p.ellipse((466, 608, 478, 620), '#f2f0dc')
        p.glow(472, 614, 22, '#f2f0dc', .35)
        for sx, sy in ((430, 612), (446, 626), (436, 650), (458, 640)):
            p.ellipse((sx - .9, sy - .9, sx + .9, sy + .9), '#e8edf7', a=.8)
    elif S.rainy(actor, t):
        for k in range(14):
            ph = (t*2.4 + k*.137) % 1
            x = x0 + 4 + (k*37) % (x1 - x0 - 8)
            y = y0 + ph*(y1 - y0)
            p.line([(x, y), (x - 2, y + 9)], '#aab4c4', 1.1, a=.6)
    elif actor == 'employee' and own_office(t):
        for bx, bw, bh in ((424, 9, 40), (435, 12, 62), (449, 8, 34), (459, 13, 52), (474, 10, 44)):
            p.rect((bx, y1 - bh, bx + bw, y1), '#1c2c44')
            for wy in range(int(y1 - bh + 5), int(y1 - 3), 8):
                p.rect((bx + 2, wy, bx + 4, wy + 3), '#ffd98a', a=.7)
    else:
        p.ellipse((432, 606, 446, 620), '#ffe7a8', a=.9)
        p.glow(439, 613, 26, '#ffe7a8', .3)
    p.rect((x0 - 3, y0 - 3, x1 + 3, y0), '#3c414c')
    p.rect((x0 - 3, y1, x1 + 3, y1 + 4), '#3c414c')
    p.rect((x0 - 3, y0, x0, y1), '#3c414c'); p.rect((x1, y0, x1 + 3, y1), '#3c414c')
    p.rect(((x0 + x1)/2 - 1.2, y0, (x0 + x1)/2 + 1.2, y1), '#3c414c')


def chair(p, actor, s, t):
    big = actor == 'boss' or (actor == 'employee' and own_office(t))
    c = '#5a3a26' if actor == 'boss' else ('#1f3c4c' if big else '#2a2f38')
    sx, sy = s['shoulder']
    hx, hy = s['hip']
    top_y = sy - (30 if big else 6)
    bx_top = sx - 22 if s['shoulder'][0] < hx else hx - 30
    bx_bot = hx - 32
    p.poly([(bx_bot - 8, 762), (bx_bot + 6, 762), (bx_top + 6, top_y), (bx_top - 9, top_y + 4)], c)
    if big:
        p.ellipse((bx_top - 12, top_y - 10, bx_top + 10, top_y + 10), c)
    p.rect((hx - 34, 752, hx + 34, 764), c, radius=4)
    p.rect((hx - 3, 764, hx + 3, 806), '#1a1d23')
    p.line([(hx - 26, 812), (hx + 26, 812)], '#1a1d23', 5)
    for wx in (hx - 26, hx + 26):
        p.ellipse((wx - 5, 812, wx + 5, 822), '#14161b')


def desk(p, actor, t):
    top, front = WOOD[actor]
    if actor == 'employee' and employee_home(t):
        top, front = '#3b3027', '#2f261f'
    if actor == 'employee' and own_office(t):
        top, front = '#3a3226', '#2c251c'
    x0, y, x1 = S.DESK
    p.rect((x0 + 6, y + 6, x1 - 2, S.SOLE - 1), front)
    p.rect((x0, y, x1, y + 7), top, radius=2)
    p.rect((x0 + 10, y + 18, x1 - 12, y + 20), '#000000', a=.25)


def nameplate(p, text, x, c):
    p.rect((x, 724, x + 34, 740), '#2b2416')
    p.rect((x + 2, 726, x + 32, 738), c)
    LABELS.append((p, text, x + 17, 732))


LABELS = []


def monitor(p, x, glow, lvl, slide=0., alpha=1.):
    x += slide
    p.rect((x + 4, 712, x + 8, 740), '#1b1e24', a=alpha)
    p.rect((x - 6, 737, x + 18, 740), '#1b1e24', a=alpha)
    p.poly([(x - 2, 662), (x + 8, 660), (x + 9, 716), (x - 1, 718)], '#22262e', a=alpha)
    p.poly([(x - 4, 664), (x - 1, 663), (x - .5, 716), (x - 3.5, 717)], glow, a=.9*alpha)
    p.glow(x - 18, 690, 44, glow, .22*lvl*alpha)


def laptop(p, x, glow, lvl, a=1.):
    p.rect((x, 735, x + 44, 740), '#9aa1ad', a=a, radius=1)
    p.poly([(x + 40, 737), (x + 45, 737), (x + 54, 700), (x + 49, 699)], '#7d8492', a=a)
    p.poly([(x + 40, 736), (x + 42, 736), (x + 50.5, 701), (x + 48.5, 700.5)], glow, a=.9*a)
    p.glow(x + 30, 712, 40, glow, .25*lvl*a)


def lamp(p, lvl):
    p.rect((362, 734, 382, 740), '#2c2a26')
    p.line([(372, 736), (358, 694), (334, 682)], '#3a3631', 3)
    p.poly([(326, 676), (344, 676), (348, 690), (322, 690)], '#d8b36a')
    p.glow(334, 716, 70, '#ffcf80', .30*lvl)


def mug(p, x, y, t, steam=True, c='#f2efe8'):
    p.rect((x - 5, y - 6, x + 5, y + 6), c, radius=1.5)
    p.line([(x + 5, y - 3), (x + 9, y - 1), (x + 9, y + 2), (x + 5, y + 3)], c, 1.6)
    if steam:
        for k in range(2):
            ph = t*1.6 + k*1.7
            yy = y - 10 - (ph % 1)*14
            p.line([(x - 2 + 4*k, yy + 6), (x - 2 + 4*k + 2*math.sin(ph*6), yy)], '#d9dde4', 1.2, a=.4*(1 - ph % 1))


def phone_at(p, xy, c='#151922', screen='#9fd6ff'):
    x, y = xy
    p.rect((x - 3, y - 9, x + 4, y + 6), c, radius=1.5)
    p.rect((x - 2, y - 7.5, x + 3, y + 4.5), screen, a=.8, radius=1)


def paper_stack(p, x, n, drop=0.):
    for i in range(n):
        y = 738 - i*2.6 - drop*(1 + i*.15)
        dx = 3*math.sin(i*1.7)
        p.rect((x + dx, y - 2, x + 40 + dx, y), '#e9eaee' if i % 2 else '#d9dce3')


def plant(p, x):
    p.rect((x - 9, 800, x + 9, 826), '#7a4a32', radius=2)
    for k, (dx, dy) in enumerate(((-12, -30), (10, -34), (-4, -44), (14, -18), (-14, -16))):
        p.ellipse((x + dx - 7, 798 + dy - 4, x + dx + 7, 798 + dy + 10), '#3f8a5a' if k % 2 else '#4fa36a')
        p.line([(x, 800), (x + dx, 798 + dy + 4)], '#2f6b45', 1.6)


def box(p, x):
    p.poly([(x, 712), (x + 46, 712), (x + 42, 740), (x + 4, 740)], '#a07a4c')
    p.rect((x - 2, 708, x + 48, 714), '#8a673f')
    p.rect((x + 10, 700, x + 14, 712), '#4fa36a')          # small plant sticking out
    p.ellipse((x + 6, 692, x + 18, 704), '#4fa36a')
    p.rect((x + 26, 698, x + 38, 712), '#e9eaee')          # papers


def coins(p, t):
    x0, y0 = 300, 700
    bursts = []
    if S.LAUNCH <= t < S.LAUNCH + 1:
        bursts.append((S.LAUNCH, 16))
    if S.seg_name(t) == 'b6':
        tt = 29.5; per = .45
        while tt <= t:
            bursts.append((tt, 2)); tt += per; per = max(.14, per*.9)
        if S.OVERTAKE:
            bursts.append((S.OVERTAKE, 18))
    for b0, n in bursts:
        dt = t - b0
        if not 0 <= dt < .9:
            continue
        for k in range(n):
            ang = -math.pi/2 + (k - (n - 1)/2)*(.2 if n > 4 else .5)
            v = 120 + 18*(k % 3)
            x = x0 + math.cos(ang)*v*dt
            y = y0 + math.sin(ang)*v*dt + 260*dt*dt
            a = 1 - smooth((dt - .6)/.3)
            p.ellipse((x - 5, y - 5, x + 5, y + 5), '#ffd24a', a=a)
            p.ellipse((x - 2.4, y - 2.4, x + 2.4, y + 2.4), '#e0a91c', a=a)


def sweat(p, t, s, rate=1.8):
    hx, hy = s['head']
    for k in range(3):
        ph = (t*rate + k*.33) % 1
        x = hx + (-22 + 22*k)
        y = hy - 30 + ph*40
        p.ellipse((x - 2.2, y - 3.2, x + 2.2, y + 3.2), '#bfe8ff', a=.8*(1 - ph))


def tears(p, t, s):
    hx, hy = s['head']
    for k in range(2):
        ph = (t*1.1 + k*.5) % 1
        p.ellipse((hx + 14 - 2, hy + 6 + ph*30 - 3, hx + 14 + 2, hy + 6 + ph*30 + 3), '#9fd6ff', a=.8*(1 - ph))


def crash_screen(p, x, t):
    """Laptop screen goes red with an X, glitching."""
    dt = t - S.CRASH
    on = (math.sin(t*40) > -.3) or dt > .6
    c = '#ff3d45' if on else '#3a0d10'
    p.poly([(x + 40, 736), (x + 42, 736), (x + 50.5, 701), (x + 48.5, 700.5)], c, a=.95)
    p.glow(x + 30, 712, 70, '#ff3d45', .45*(1 - .5*smooth(dt/1.2)))


def prop_hand(p, actor, s, t):
    n = S.seg_name(t)
    if actor == 'boss':
        if n in ('b2', 'b3', 'b5') or (n == 'b6' and t < S.PANIC):
            hx, hy = s['hand']
            mug(p, hx + 2, hy - 4, t, steam=True, c='#f6e7c8')
    if actor == 'manager' and n not in ('b1', 'b4') and not (n == 'b6' and t > 31.9):
        phone_at(p, s['farhand'])
    if actor == 'employee' and n == 'b1' and S.PITCH[0] <= t < S.PITCH[1] + .2:
        hx, hy = s['hand']
        p.rect((hx - 4, hy - 34, hx + 22, hy - 2), '#f4f1e6', radius=1)
        p.line([(hx + 1, hy - 26), (hx + 17, hy - 26)], '#7fdcff', 1.6)
        p.ellipse((hx + 4, hy - 22, hx + 14, hy - 12), '#ffd24a')
        p.glow(hx + 9, hy - 18, 30, '#ffe7a6', .5)


def lane_set(p, actor, t, lvl, s):
    window(p, actor, t, lvl)
    if actor == 'boss' or (actor == 'employee' and own_office(t)):
        plant(p, 410)
    chair(p, actor, s, t)


def lane_front(p, actor, t, lvl, s):
    desk(p, actor, t)
    n = S.seg_name(t)
    if actor == 'boss':
        nameplate(p, 'CEO', 330, '#d9b24a')
        if n not in ('b2', 'b3', 'b5') and not (n == 'b6' and t < S.PANIC):
            mug(p, 372, 732, t, steam=False, c='#b8925a')
    elif actor == 'manager':
        monitor(p, 318, '#c9b6ff', lvl)
        paper_stack(p, 344, 6, 0)
    else:
        if n == 'b1':
            monitor(p, 318, '#cfe8ff', lvl)
        elif n == 'b2':
            monitor(p, 318, '#cfe8ff', lvl)
            laptop(p, 262, '#ffe2b0', lvl)
            lamp(p, lvl)
            dt = t - S.DUMP
            if dt >= -.35:
                drop = max(0., -dt)*240 if dt < 0 else 0.
                paper_stack(p, 340, 26, drop)
        elif n == 'b3':
            laptop(p, 262, '#ffe2b0', lvl)
            lamp(p, lvl)
            paper_stack(p, 340, 26)
            if t >= S.CRASH:
                crash_screen(p, 262, t)
        elif n == 'b4':
            box(p, 300)
        elif n == 'b5':
            g = '#ffe2b0' if t < S.LAUNCH else '#bff2ff'
            if t >= S.RESTART - .3:
                laptop(p, 262, g, lvl, a=smooth((t - S.RESTART + .3)/.3))
            lamp(p, lvl)
        else:
            laptop(p, 262, '#bff2ff', lvl)
            laptop(p, 318, '#bff2ff', lvl)
            nameplate(p, 'CEO', 370, '#7fdcff')


def rain_lane(im, actor, t):
    y0, y1 = LANES[actor]
    p = Painter(im)
    p.rect((11, y0 + 1, 529, y1 - 14), '#0a0d14', a=.35, radius=9)
    rng = np.random.default_rng(7)
    xs = rng.uniform(14, 526, 70); ph0 = rng.uniform(0, 1, 70); sp = rng.uniform(1.6, 2.4, 70)
    for x, a0, v in zip(xs, ph0, sp):
        q = (t*v + a0) % 1
        y = y0 + 4 + q*(y1 - y0 - 18)
        p.line([(x, y), (x - 3, y + 12)], '#9aa7ba', 1.0, a=.45)


# ------------------------------------------------------------------ text
def fmt(n):
    return f'${n:,}'


EVENTS = {a: S.count_events(a) for a in S.ACTORS}


def pop_of(actor, t):
    best = None
    for et, v in EVENTS[actor]:
        if et <= t:
            best = et
        else:
            break
    if best is None:
        return 0.
    return math.exp(-(t - best)/.07)


def draw_label(im, actor, t, y0, a, acc):
    k = im.width/540
    text = S.label(actor, t)
    for tc, old, new in S.LABEL_SWAPS:
        if actor == 'employee' and tc - .55 <= t < tc:
            spr = sprite(old, round(19*k), acc, acc, track=round(1.2*k))
            put(im, spr, 22, y0 + 30, 'lm', a)
            w = spr.width/k*smooth((t - tc + .55)/.4)
            Painter(im).rect((22, y0 + 29, 22 + w, y0 + 32), '#ff5a5a', a=a)
            return
        if actor == 'employee' and tc <= t < tc + .5:
            q = smooth((t - tc)/.25)
            c = '#ff5a5a' if new == 'FIRED' else '#ffffff'
            put(im, sprite(text, round(19*k), c, acc, track=round(1.2*k)), 22, y0 + 30, 'lm', a, 1 + .35*(1 - q))
            return
    c = '#ff5a5a' if text == 'FIRED' else acc
    put(im, sprite(text, round(19*k), c, c, track=round(1.2*k)), 22, y0 + 30, 'lm', a)


def lane_text(im, actor, t, lvl):
    y0, y1 = LANES[actor]
    k = im.width/540
    acc = ACCENT[actor]
    if actor == 'employee' and S.label(actor, t) == 'BOSS':
        acc = color(acc, '#ffe7a6', .35)
    a = .35 + .65*lvl
    draw_label(im, actor, t, y0, a, acc)
    pop = pop_of(actor, t)
    n = S.seg_name(t)
    if actor == 'employee' and n != 'b6':
        v = S.progress(t)
        crashed = (n == 'b3' and t >= S.CRASH) or n == 'b4' or (n == 'b5' and t < S.RESTART)
        fill = '#ff5a5a' if crashed else '#ffffff'
        jit = 0.
        if n == 'b3' and S.CRASH <= t < S.CRASH + .5:
            jit = 4*math.sin(t*90)
        stall = n == 'b3' and S.STALL <= t < S.CRASH or n == 'b5' and S.STALL2[0] <= t < S.LAUNCH
        beat = 1 + (.06*abs(math.sin(t*9)) if stall else 0)
        put(im, sprite(f'{v}%', round(46*k), fill, '#ff3d45' if crashed else acc), 22 + jit, y0 + 78, 'lm', a,
            (1 + .06*pop)*beat)
        # progress bar
        p = Painter(im)
        p.rect((22, y0 + 104, 192, y0 + 112), '#262a33', radius=3)
        w = 170*v/100
        bc = '#ff3d45' if crashed or stall else acc
        if w > 0:
            p.rect((22, y0 + 104, 22 + w, y0 + 112), bc, radius=3)
        if v == 100:
            p.glow(22 + w, y0 + 108, 30, acc, .6)
        cy = y0 + 136
    else:
        num = S.count(actor, t)
        fall = S.falling(actor, t)
        fill = '#ff6b6b' if fall else '#ffffff'
        big = 1.0
        if actor == 'employee' and S.OVERTAKE and S.OVERTAKE <= t < S.OVERTAKE + .6:
            big = 1 + .35*math.exp(-(t - S.OVERTAKE)/.18)
        size = 46 if num < 1_000_000 else 36
        spr = sprite(fmt(num), round(size*k), fill, '#ff3d45' if fall else acc)
        put(im, spr, 22, y0 + 78, 'lm', a, (1 + .08*pop)*big)
        if fall:
            x = 22 + spr.width/k + 8
            Painter(im).poly([(x, y0 + 70), (x + 14, y0 + 70), (x + 7, y0 + 84)], '#ff5a5a', a=a)
        if actor == 'employee':
            x = 22 + spr.width/k + 8
            Painter(im).poly([(x, y0 + 86), (x + 14, y0 + 86), (x + 7, y0 + 72)], '#7dffb0', a=a)
        cy = y0 + 122
    for c0, c1, who, text, ck in S.CAPTIONS:
        if who != actor or not (c0 <= t < c1 + .2):
            continue
        q = smooth((t - c0)/.22)
        out = 1 - smooth((t - c1)/.2)
        lines = wrap(text, 20)
        fill = {'accent': acc, 'red': '#ff5a5a'}.get(ck, '#f2f3f5')
        for i, line in enumerate(lines):
            put(im, sprite(line, round(17*k), fill, fill if ck != 'white' else None,
                           face='Poppins-Bold.ttf'), 22, cy + 23*i + 6*(1 - q), 'lm', q*out*(.4 + .6*lvl))


def wrap(text, n):
    words, lines, cur = text.split(), [], ''
    for w in words:
        if cur and len(cur) + 1 + len(w) > n:
            lines.append(cur); cur = w
        else:
            cur = (cur + ' ' + w).strip()
    if cur:
        lines.append(cur)
    return lines


def header(im, t):
    k = im.width/540
    s0, s1, name, word = S.segment(t)
    q = smooth((t - s0)/.22) if name != 'b1' else smooth((t - .05)/.3)
    red = name in ('b3', 'b4')
    size = 56 if len(word) <= 10 else 46
    c = '#ff6b6b' if red else '#f4f5f7'
    g = '#ff3d45' if red else '#9aa3b5'
    shake = 0.
    if name == 'b3' and S.CRASH <= t < S.CRASH + .4:
        shake = 5*math.sin(t*95)
    put(im, sprite(word, round(size*k), c, g, track=round(2*k)), 270 + shake, 110 + 8*(1 - q), 'mm', q,
        1 + .25*(1 - q))
    h0, h1, text = S.HOOK
    if h0 <= t < h1 + .3:
        a = smooth((t - h0)/.3)*(1 - smooth((t - h1)/.3))
        put(im, sprite(text, round(22*k), '#d9dde4', None, face='Poppins-Bold.ttf'), 270, 162, 'mm', a)
    e0, etext = S.ENDING
    if t > e0:
        a = smooth((t - e0)/.35)
        put(im, sprite(etext, round(24*k), '#d8f6ff', '#7fdcff', face='Poppins-Bold.ttf'), 270, 162, 'mm', a)


def title_card(im, t):
    c = S.card(t)
    if not c:
        return
    c0, c1, _ = c
    d = c1 - c0
    q = (t - c0)/d
    a = math.sin(math.pi*clamp(q))**.6
    im.paste(Image.new('RGB', im.size, BG), (0, 0), Image.new('L', im.size, round(255*a)))
    p = Painter(im)
    x = -60 + 660*smooth(q)
    p.rect((x - 120, 478, x + 120, 480), '#e8ecf2', a=.8*a)


def tension_fx(im, t):
    v = S.tension(t)
    if v <= 0:
        return
    k = im.width/540
    beat = .55 + .45*abs(math.sin(t*math.pi*(2.0 if S.seg_name(t) == 'b3' else 2.6)))
    w, h = im.size
    yy, xx = np.mgrid[:h:4, :w:4]
    r = np.clip(((xx/w - .5)**2*2.2 + (yy/h - .5)**2*1.4)*1.8, 0, 1)
    m = (r**1.6*255*.55*v*beat).astype('uint8')
    mask = Image.fromarray(m).resize(im.size, Image.BILINEAR)
    im.paste(Image.new('RGB', im.size, (120, 8, 14)), (0, 0), mask)


def flash(im, t, t0, d, c='#ffffff', amt=.5):
    dt = t - t0
    if 0 <= dt < d:
        im.paste(Image.new('RGB', im.size, c), (0, 0), Image.new('L', im.size, round(255*amt*(1 - dt/d))))


# ------------------------------------------------------------------ frame
def lane_shake(actor, t):
    if actor == 'employee':
        for t0, d, amp in ((S.CRASH, .45, 5.), (S.DUMP, .3, 3.), (S.LAUNCH, .3, 3.)):
            dt = t - t0
            if 0 <= dt < d:
                return amp*math.sin(dt*85)*(1 - dt/d)
    if actor == 'manager':
        dt = t - S.DUMP
        if 0 <= dt < .3:
            return 2.5*math.sin(dt*80)*(1 - dt/.3)
    if actor == 'boss':
        dt = t - S.FIRED_T
        if 0 <= dt < .3:
            return 2.5*math.sin(dt*80)*(1 - dt/.3)
    return 0.


def frame(t, width=1080):
    T[0] = t
    h = round(width*16/9)
    im = backdrop(width, h).copy()
    n = S.seg_name(t)
    for actor in S.ACTORS:
        lvl = S.lane_level(actor, t)
        y0, y1 = LANES[actor]
        if S.night(actor, t):
            Painter(im).rect((11, y0 + 1, 529, y1 - 14), '#050816', a=.55, radius=9)
        if S.rainy(actor, t):
            Painter(im).rect((11, y0 + 1, 529, y1 - 14), '#0b0f18', a=.5, radius=9)
        lane_light(im, actor, lvl, t)
        p = lane_painter(im, actor)
        sh = lane_shake(actor, t)
        if sh:
            p = Painter(im, Z, (ACT_X + sh*.6, y1 - 13 - S.SOLE*Z + sh*.4))
        s = S.body(actor, t)
        LABELS.clear()
        lane_set(p, actor, t, lvl, s)
        acc = ACCENT[actor]
        halo = acc
        strength = .55 + .45*lvl
        if actor == 'employee' and (n == 'b4' or (n == 'b5' and t < S.LIFT[0])):
            halo = '#7d8796'; strength *= .7
        if actor == 'employee' and n == 'b3' and t >= S.CRASH:
            halo = color(acc, '#ff3d45', .7)
        if actor == 'employee' and S.OVERTAKE and t >= S.OVERTAKE:
            q = smooth((t - S.OVERTAKE)/.5)
            halo = color(acc, '#ffe7a6', .4*q)
            strength *= 1 + .6*math.exp(-(t - S.OVERTAKE)/.3)
        composite_actor(im, s, p, halo, strength, acc)
        lane_front(p, actor, t, lvl, s)
        prop_hand(p, actor, s, t)
        if actor == 'employee':
            coins(p, t)
            if (n == 'b3' and t > 13.8) or (n == 'b5' and S.STALL2[0] - .5 < t < S.LAUNCH):
                sweat(p, t, s, 2.2)
            if n == 'b4' and t > 20.2:
                tears(p, t, s)
        if actor == 'manager' and n == 'b6' and t > 31.6:
            sweat(p, t, s)
        if actor == 'boss' and n == 'b6' and t > S.PANIC:
            sweat(p, t, s, 2.4)
        for pp, text, cx, cy in LABELS:
            sx, sy = pp.p((cx, cy))
            k = im.width/540
            put(im, sprite(text, round(9*k), '#1b1a14', None), sx/k, sy/k, 'mm', 1.)
        if S.rainy(actor, t):
            rain_lane(im, actor, t)
        if actor == 'employee':
            for t0, d, c, amt in ((S.CRASH, .5, '#ff3d45', .45), (S.LAUNCH, .5, '#ffffff', .45),
                                  (S.OVERTAKE or 99, .4, '#ffffff', .25)):
                dt = t - t0
                if 0 <= dt < d:
                    Painter(im).rect((10, y0, 530, y1), c, a=amt*(1 - dt/d), radius=10)
        if lvl < 1:
            Painter(im).rect((10, y0, 530, y1), BG, a=(1 - lvl)*.62, radius=10)
        lane_text(im, actor, t, lvl)
    tension_fx(im, t)
    header(im, t)
    title_card(im, t)
    out = im
    if t > 33.4:                                  # slow push towards the employee's lane
        z = 1 + .10*smooth((t - 33.4)/2.4)
        cx, cy = 270*width/540, 640*width/540
        w2, h2 = width/z, h/z
        cy = min(max(cy, h2/2), h - h2/2)
        box_ = (cx - w2/2, cy - h2/2, cx + w2/2, cy + h2/2)
        out = out.resize((width, h), Image.LANCZOS, box=box_)
    return out
