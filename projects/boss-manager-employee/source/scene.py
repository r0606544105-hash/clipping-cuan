"""Frame compositor for "Boss vs Manager vs Employee: 365 Days" (VERSUS 365 series).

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
    if actor == 'manager':
        dt = T[0] - S.SLAM
        if 0 <= dt < .3 and S.seg_name(T[0]) == 'd30':
            shake = 2.5*math.sin(dt*80)*(1 - dt/.3)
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


def employee_home(t):
    return S.seg_name(t) in ('d30', 'd120')


def own_office(t):
    return S.seg_name(t) == 'd365' or (S.seg_name(t) == 'd240' and t >= S.QUIT + .9)


def window(p, actor, t, lvl):
    x0, y0, x1, y1 = 420, 596, 486, 694
    nightw = S.night(actor, t)
    if nightw:
        sky = ('#0d1630', '#1b2748')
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
    big = actor == 'boss' or (actor == 'employee' and S.seg_name(t) == 'd365')
    c = '#5a3a26' if actor == 'boss' else ('#1f3c4c' if big else '#2a2f38')
    sx, sy = s['shoulder']
    hx, hy = s['hip']
    # backrest follows the back (leans with a reclining body)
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


def papers(p, n, t):
    jump = 0.
    dt = t - S.SLAM
    if S.seg_name(t) == 'd30' and 0 <= dt < .5:
        jump = 14*math.sin(math.pi*dt/.5)
    for i in range(n):
        y = 738 - i*2.6 - (jump*(i/n) if i > 1 else 0)
        dx = 3*math.sin(i*1.7)
        p.rect((344 + dx, y - 2, 384 + dx, y), '#e9eaee' if i % 2 else '#d9dce3')


def plant(p, x):
    p.rect((x - 9, 800, x + 9, 826), '#7a4a32', radius=2)
    for k, (dx, dy) in enumerate(((-12, -30), (10, -34), (-4, -44), (14, -18), (-14, -16))):
        p.ellipse((x + dx - 7, 798 + dy - 4, x + dx + 7, 798 + dy + 10), '#3f8a5a' if k % 2 else '#4fa36a')
        p.line([(x, 800), (x + dx, 798 + dy + 4)], '#2f6b45', 1.6)


def bills(p, t, s):
    dt = t - S.BILLS
    if not (0 <= dt < 2.2) or S.seg_name(t) != 'd120':
        return
    x0, y0 = s['hand']
    for k in range(14):
        ang = -math.pi/2 + (k - 6.5)*.16
        v = 140 + 25*(k % 3)
        x = x0 + math.cos(ang)*v*dt*.9 + 10*math.sin(dt*5 + k)
        y = y0 + math.sin(ang)*v*dt + 90*dt*dt
        y = min(y, S.SOLE - 3)
        rot = math.sin(dt*6 + k)*.6
        w, h = 9, 5
        cs, sn = math.cos(rot), math.sin(rot)
        pts = [(x + cs*dx - sn*dy, y + sn*dx + cs*dy) for dx, dy in ((-w, -h), (w, -h), (w, h), (-w, h))]
        p.poly(pts, '#6fcf7f', a=.95*(1 - smooth((dt - 1.7)/.5)))


def coins(p, t, s):
    """Coins pop off the employee's laptop when money comes in."""
    x0, y0 = 300, 700
    bursts = []
    if S.seg_name(t) == 'd120':
        bursts.append((S.FIRST_CLIENT, 7))
    if S.seg_name(t) in ('d240', 'd365'):
        start = S.QUIT + 1.0 if S.seg_name(t) == 'd240' else 24.7
        per = .5 if S.seg_name(t) == 'd240' else .32
        tt = start
        while tt <= t:
            bursts.append((tt, 2)); tt += per
    if S.OVERTAKE and S.seg_name(t) == 'd365':
        bursts.append((S.OVERTAKE, 16))
    for b0, n in bursts:
        dt = t - b0
        if not 0 <= dt < .9:
            continue
        for k in range(n):
            ang = -math.pi/2 + (k - (n - 1)/2)*(.22 if n > 4 else .5)
            v = 120 + 18*(k % 3)
            x = x0 + math.cos(ang)*v*dt
            y = y0 + math.sin(ang)*v*dt + 260*dt*dt
            a = 1 - smooth((dt - .6)/.3)
            p.ellipse((x - 5, y - 5, x + 5, y + 5), '#ffd24a', a=a)
            p.ellipse((x - 2.4, y - 2.4, x + 2.4, y + 2.4), '#e0a91c', a=a)


def manager_sweat(p, t, s):
    if S.seg_name(t) != 'd120':
        return
    hx, hy = s['head']
    for k in range(3):
        ph = (t*1.8 + k*.33) % 1
        x = hx + (-22 + 22*k)
        y = hy - 30 + ph*40
        p.ellipse((x - 2.2, y - 3.2, x + 2.2, y + 3.2), '#bfe8ff', a=.8*(1 - ph))


def prop_hand(p, actor, s, t):
    """Objects carried in the hands (drawn after the body)."""
    name = S.seg_name(t)
    if actor == 'boss':
        if name == 'd30':
            phone_at(p, s['hand'])
        else:
            hx, hy = s['hand']
            mug(p, hx + 2, hy - 4, t, steam=True, c='#f6e7c8')
    if actor == 'manager':
        phone_at(p, s['farhand'])
    if actor == 'employee' and name == 'd365' and t >= S.LEAN_BACK[0] + .3:
        hx, hy = s['hand']
        mug(p, hx + 2, hy - 4, t, steam=True, c='#d8f6ff')


def lane_set(p, actor, t, lvl, s):
    """Background props (behind the actor)."""
    window(p, actor, t, lvl)
    if actor == 'employee' and own_office(t) or actor == 'boss':
        plant(p, 410)
    chair(p, actor, s, t)


def lane_front(p, actor, t, lvl, s):
    desk(p, actor, t)
    name = S.seg_name(t)
    if actor == 'boss':
        nameplate(p, 'CEO', 330, '#d9b24a')
        mug(p, 372, 732, t, steam=False, c='#b8925a')
    elif actor == 'manager':
        monitor(p, 318, '#c9b6ff', lvl)
        papers(p, {'d1': 4, 'd30': 9, 'd120': 16, 'd240': 22, 'd365': 26}[name], t)
    else:
        if name == 'd1':
            monitor(p, 318, '#cfe8ff', lvl)
        elif name in ('d30', 'd120'):
            laptop(p, 262, '#ffe2b0', lvl)
            lamp(p, lvl)
        elif name == 'd240':
            q = clamp((t - S.QUIT - .15)/.6)
            if t < S.QUIT + 1.2:
                monitor(p, 318, '#cfe8ff', lvl, slide=70*smooth(q), alpha=1 - smooth((t - S.QUIT - .6)/.5))
            pop = smooth((t - S.QUIT - .9)/.3)
            if pop > 0:
                laptop(p, 262, '#bff2ff', lvl, a=pop)
                laptop(p, 318, '#bff2ff', lvl, a=pop)
        else:
            laptop(p, 262, '#bff2ff', lvl)
            nameplate(p, 'CEO', 330, '#7fdcff')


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


LABEL_SWAPS = [(S.QUIT + .35, 'EMPLOYEE', 'FOUNDER')] + ([(S.OVERTAKE, 'FOUNDER', 'BOSS')] if S.OVERTAKE else [])


def draw_label(im, actor, t, y0, a, acc):
    k = im.width/540
    text, _ = S.label(actor, t)
    for tc, old, new in LABEL_SWAPS:
        if actor == 'employee' and tc - .55 <= t < tc:
            # the old label gets crossed out, then swaps
            spr = sprite(old, round(19*k), acc, acc, track=round(1.2*k))
            put(im, spr, 22, y0 + 30, 'lm', a)
            w = spr.width/k*smooth((t - tc + .55)/.4)
            Painter(im).rect((22, y0 + 29, 22 + w, y0 + 32), '#ff5a5a', a=a)
            return
        if actor == 'employee' and tc <= t < tc + .5:
            q = smooth((t - tc)/.25)
            put(im, sprite(text, round(19*k), '#ffffff', acc, track=round(1.2*k)), 22, y0 + 30, 'lm', a,
                1 + .35*(1 - q))
            return
    put(im, sprite(text, round(19*k), acc, acc, track=round(1.2*k)), 22, y0 + 30, 'lm', a)


def lane_text(im, actor, t, lvl):
    y0, y1 = LANES[actor]
    k = im.width/540
    acc = ACCENT[actor]
    if actor == 'employee' and S.label(actor, t)[0] == 'BOSS':
        acc = color(acc, '#ffe7a6', .35)
    a = .35 + .65*lvl
    draw_label(im, actor, t, y0, a, acc)
    n = S.count(actor, t)
    pop = pop_of(actor, t)
    big = 1.0
    if actor == 'employee' and S.OVERTAKE and S.OVERTAKE <= t < S.OVERTAKE + .6:
        big = 1 + .35*math.exp(-(t - S.OVERTAKE)/.18)
    size = 46 if n < 1_000_000 else 34
    put(im, sprite(fmt(n), round(size*k), '#ffffff', acc), 22, y0 + 78, 'lm', a, (1 + .08*pop)*big)
    for c0, c1, who, text, ck in S.CAPTIONS:
        if who != actor or not (c0 <= t < c1 + .2):
            continue
        q = smooth((t - c0)/.22)
        out = 1 - smooth((t - c1)/.2)
        lines = wrap(text, 20)
        fill = acc if ck == 'accent' else '#f2f3f5'
        for i, line in enumerate(lines):
            put(im, sprite(line, round(17*k), fill, fill if ck == 'accent' else None,
                           face='Poppins-Bold.ttf'), 22, y0 + 122 + 23*i + 6*(1 - q), 'lm', q*out*(.4 + .6*lvl))


def wrap(text, n):
    words = text.split(' ')
    lines, cur = [], ''
    for w in words:
        if cur and len(cur) + 1 + len(w) > n:
            lines.append(cur); cur = w
        else:
            cur = (cur + ' ' + w).strip()
    lines.append(cur)
    return lines[:2]


def header(im, t):
    k = im.width/540
    s0, s1, name, day = S.segment(t)
    q = smooth((t - s0)/.25) if name != 'd1' else smooth((t - .05)/.3)
    put(im, sprite(f'DAY {day}', round(62*k), '#f4f5f7', '#9aa3b5', track=round(3*k)), 270, 110 + 8*(1 - q), 'mm', q)
    h0, h1, text = S.HOOK
    if h0 <= t < h1 + .3:
        a = smooth((t - h0)/.3)*(1 - smooth((t - h1)/.3))
        put(im, sprite(text, round(24*k), '#d9dde4', None, face='Poppins-Bold.ttf'), 270, 166, 'mm', a)
    e0, etext = S.ENDING
    if t > e0:
        a = smooth((t - e0)/.35)
        put(im, sprite(etext, round(26*k), '#d8f6ff', '#7fdcff', face='Poppins-Bold.ttf'), 270, 166, 'mm', a)


def title_card(im, t):
    c = S.card(t)
    if not c:
        return
    c0, c1, day = c
    k = im.width/540
    fade_in = smooth((t - c0)/.16)
    fade_out = 1 - smooth((t - (c1 - .14))/.14)
    a = fade_in*fade_out
    im.paste(Image.new('RGB', im.size, BG), (0, 0), Image.new('L', im.size, round(255*a)))
    tq = smooth((t - c0 - .10)/.25)*fade_out
    put(im, sprite(f'{day} DAYS LATER', round(44*k), '#f4f5f7', '#8f98aa', track=round(4*k)), 270, 470, 'mm', tq,
        1 + .04*(t - c0))
    p = Painter(im)
    w = 70*smooth((t - c0 - .2)/.35)
    p.rect((270 - w, 500, 270 + w, 501.4), '#9aa3b5', a=.7*tq)


# ------------------------------------------------------------------ frame
def frame(t, width=1080):
    T[0] = t
    h = round(width*16/9)
    im = backdrop(width, h).copy()
    name = S.seg_name(t)
    for actor in S.ACTORS:
        lvl = S.lane_level(actor, t)
        y0, y1 = LANES[actor]
        if S.night(actor, t):
            Painter(im).rect((11, y0 + 1, 529, y1 - 14), '#050816', a=.55, radius=9)
        lane_light(im, actor, lvl, t)
        p = lane_painter(im, actor)
        s = S.body(actor, t)
        LABELS.clear()
        lane_set(p, actor, t, lvl, s)
        acc = ACCENT[actor]
        halo = acc
        strength = .55 + .45*lvl
        if actor == 'employee' and S.OVERTAKE and t >= S.OVERTAKE:
            q = smooth((t - S.OVERTAKE)/.5)
            halo = color(acc, '#ffe7a6', .4*q)
            strength *= 1 + .6*math.exp(-(t - S.OVERTAKE)/.3)
        composite_actor(im, s, p, halo, strength, acc)
        lane_front(p, actor, t, lvl, s)
        prop_hand(p, actor, s, t)
        if actor == 'boss':
            bills(p, t, s)
        if actor == 'manager':
            manager_sweat(p, t, s)
        if actor == 'employee':
            coins(p, t, s)
        for pp, text, cx, cy in LABELS:
            sx, sy = pp.p((cx, cy))
            k = im.width/540
            put(im, sprite(text, round(9*k), '#1b1a14', None), sx/k, sy/k, 'mm', 1.)
        if actor == 'employee' and S.OVERTAKE and 0 <= t - S.OVERTAKE < .4:
            Painter(im).rect((10, y0, 530, y1), '#ffffff', a=.22*(1 - (t - S.OVERTAKE)/.4), radius=10)
        if lvl < 1:
            Painter(im).rect((10, y0, 530, y1), BG, a=(1 - lvl)*.62, radius=10)
        lane_text(im, actor, t, lvl)
    header(im, t)
    title_card(im, t)
    out = im
    if t > 29.4:                                  # slow push towards the employee's lane
        z = 1 + .10*smooth((t - 29.4)/2.0)
        cx, cy = 270*width/540, 640*width/540
        w2, h2 = width/z, h/z
        cy = min(max(cy, h2/2), h - h2/2)
        box = (cx - w2/2, cy - h2/2, cx + w2/2, cy + h2/2)
        out = out.resize((width, h), Image.LANCZOS, box=box)
    return out

