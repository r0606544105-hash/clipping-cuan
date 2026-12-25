"""Frame compositor for "Motivation vs Discipline vs Obsession: 365 Days".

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
ACCENT = {'motivation': '#ffc23d', 'discipline': '#7fdcff', 'obsession': '#ff3d45'}
LABEL = {'motivation': 'MOTIVATION', 'discipline': 'DISCIPLINE', 'obsession': 'OBSESSION'}
LANES = {'motivation': (186, 388), 'discipline': (396, 598), 'obsession': (606, 808)}
Z = .70
ACT_X = 168                       # stage x of world x = 0 offset (world 50 -> stage 203)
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
    if actor == 'obsession':
        dt = T[0] - S.O_COLLAPSE
        if 0 <= dt < .35 and S.seg_name(T[0]) == 'd240':
            shake = 3.5*math.sin(dt*70)*(1 - dt/.35)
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
    if actor == 'obsession':
        acc = color(acc, '#6b6f78', S.obsession_burnt(t))
    if actor == 'discipline' and S.seg_name(t) == 'd365':
        acc = color(acc, '#ffe7b0', smooth((t - 28.4)/1.2))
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


# ------------------------------------------------------------------ props and effects
def phone(im, p, s, t, lvl):
    x, y = s['hand']
    p.rect((x - 4, y - 13, x + 6, y + 5), '#1c2230', radius=2)
    p.rect((x - 2.6, y - 11.5, x + 4.6, y + 3.5), '#cfe9ff', a=.95, radius=1.5)
    hx, hy = s['head']
    p.glow(x + 6, y - 10, 46, '#9fd6ff', .45*lvl)
    p.glow(hx + 18, hy + 12, 30, '#9fd6ff', .25*lvl)


def sweat(p, actor, t, s):
    """Drops thrown off the head at the top of each rep (obsession, day 120/240)."""
    name = S.seg_name(t)
    if actor != 'obsession' or name not in ('d120', 'd240') or S.obsession_burnt(t) > .5:
        return
    for r0, ln in S.reps_of(actor, t):
        dt = t - (r0 + ln*.45)
        if 0 <= dt < .45:
            hx, hy = s['head']
            for k, (vx, vy) in enumerate(((60, -90), (-35, -110), (95, -60))):
                x = hx + vx*dt
                y = hy - 20 + vy*dt + 420*dt*dt
                if y < S.SOLE - 4:
                    p.ellipse((x - 2.6, y - 3.6, x + 2.6, y + 3.6), '#bfe8ff', a=.8*(1 - dt/.45))


def dust(p, t, x0, t0, c='#c9ced8'):
    dt = t - t0
    if 0 <= dt < .7:
        for k in range(9):
            a = -math.pi + k*math.pi/8
            r = 10 + 90*smooth(dt/.7)*(.6 + .4*((k*37) % 5)/4)
            x = x0 + math.cos(a)*r*1.4
            y = S.SOLE - 6 + math.sin(a)*r*.25
            p.ellipse((x - 7, y - 4, x + 7, y + 4), c, a=.35*(1 - dt/.7))


def rain(im, t, lvl):
    k = im.width/540
    d = ImageDraw.Draw(im, 'RGBA')
    rng = np.random.default_rng(7)
    xs = rng.uniform(-60, 560, 150); ys = rng.uniform(0, 960, 150); sp = rng.uniform(900, 1300, 150)
    for x, y, v in zip(xs, ys, sp):
        yy = (y + v*t) % 1000 - 40
        xx = x - (yy*.18)
        if 186 <= yy <= 808:
            d.line(((xx)*k, yy*k, (xx - 4.5)*k, (yy + 22)*k), fill=(170, 200, 230, round(70*lvl)),
                   width=max(1, round(1.1*k)))


def motes(p, t, lvl):
    rng = np.random.default_rng(11)
    for i in range(46):
        x0, y0, sp, ph = rng.uniform(15, 525), rng.uniform(190, 805), rng.uniform(4, 11), rng.uniform(0, 6.3)
        y = 190 + (y0 - 190 - sp*t) % 615
        x = x0 + 6*math.sin(t*.7 + ph)
        a = (.25 + .25*math.sin(t*2 + ph))*lvl
        p.ellipse((x - 1.3, y - 1.3, x + 1.3, y + 1.3), '#ffe9c4', a=a)


# ------------------------------------------------------------------ text
def fmt(n):
    return f'{n:,}'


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


EVENTS = {a: S.count_events(a) for a in S.ACTORS}


def lane_text(im, actor, t, lvl):
    y0, y1 = LANES[actor]
    k = im.width/540
    acc = ACCENT[actor]
    burnt = S.obsession_burnt(t) if actor == 'obsession' else 0
    acc_now = color(acc, '#80848c', burnt)
    a = .35 + .65*lvl
    put(im, sprite(LABEL[actor], round(19*k), acc_now, acc_now, track=round(1.2*k)), 22, y0 + 30, 'lm', a)
    n = S.count(actor, t)
    pop = pop_of(actor, t)*(1 - burnt)
    num_fill = '#ffffff' if not burnt else color('#ffffff', '#9a9ea6', burnt)
    glow = acc_now
    put(im, sprite(fmt(n), round(50*k), num_fill, glow), 22, y0 + 78, 'lm', a, 1 + .10*pop)
    # lane caption: up to two lines, left column, appears with a short rise
    for c0, c1, who, text, ck in S.CAPTIONS:
        if who != actor or not (c0 <= t < c1 + .2):
            continue
        q = smooth((t - c0)/.22)
        out = 1 - smooth((t - c1)/.2)
        lines = wrap(text, 15)
        fill = acc_now if ck == 'accent' else '#f2f3f5'
        for i, line in enumerate(lines):
            put(im, sprite(line, round(21*k), fill, fill if ck == 'accent' else None,
                           face='Poppins-Bold.ttf'), 22, y0 + 124 + 26*i + 6*(1 - q), 'lm', q*out*(.4 + .6*lvl))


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
    if name == 'd365' and t > 30.0:
        a = smooth((t - 30.0)/.35)
        put(im, sprite('Show up anyway.', round(24*k), '#ffe7b0', '#ffcf73', face='Poppins-Bold.ttf'),
            270, 166, 'mm', a)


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
        lane_light(im, actor, lvl, t)
        p = lane_painter(im, actor)
        s = S.body(actor, t)
        acc = ACCENT[actor]
        strength = .55 + .45*lvl
        halo = acc
        if actor == 'obsession':
            burnt = S.obsession_burnt(t)
            flick = 1 + .25*math.sin(t*23)*(name in ('d120', 'd240'))*(1 - burnt)
            halo = color(acc, '#5d6168', burnt)
            strength *= (1.25*flick)*(1 - .55*burnt)
        if actor == 'discipline' and name == 'd365':
            halo = color(acc, '#ffe7b0', smooth((t - 28.4)/1.2))
        band = color(acc, '#777b84', S.obsession_burnt(t)) if actor == 'obsession' else acc
        composite_actor(im, s, p, halo, strength, band)
        if actor == 'motivation' and name in ('d30', 'd240', 'd365'):
            phone(im, p, s, t, lvl)
        sweat(p, actor, t, s)
        if actor == 'motivation':
            for drop in (S.M_D1_DROP, S.M_D120_DROP):
                dust(p, t, 220, drop + .28)
        if actor == 'obsession':
            dust(p, t, 230, S.O_COLLAPSE + .14, '#ffb3b3')
        # dim the lane
        if lvl < 1:
            y0, y1 = LANES[actor]
            Painter(im).rect((10, y0, 530, y1), BG, a=(1 - lvl)*.62, radius=10)
        lane_text(im, actor, t, lvl)
    if name == 'd120':
        s0 = S.segment(t)[0]
        rain(im, t, smooth((t - s0)/.4))
    if name == 'd365':
        motes(Painter(im), t, smooth((t - 24.6)/.8))
    header(im, t)
    title_card(im, t)
    out = im
    if t > 29.4:                                  # slow push towards the discipline lane
        z = 1 + .10*smooth((t - 29.4)/2.0)
        cx, cy = 270*width/540, 470*width/540
        w2, h2 = width/z, h/z
        cy = min(max(cy, h2/2), h - h2/2)
        box = (cx - w2/2, cy - h2/2, cx + w2/2, cy + h2/2)
        out = out.resize((width, h), Image.LANCZOS, box=box)
    return out
