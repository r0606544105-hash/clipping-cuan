"""Frame compositor for "Five More Minutes": camera, set, actor, props, captions, finish."""
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'common'))

from drawing import Painter, text_sprite, clamp, ease, mix, color, rgb, WHITE
from poses import limb
import world as W
import story as S
from rig import smooth

CORE = '#f7f7f4'
CYAN = '#8ff0ff'
CORAL = '#ff9c8c'
GOLD = '#ffc24a'

# ------------------------------------------------------------------ camera
CU = (2.4, 156, 690)
WIDE = (.95, 322, 500)
REACT = (1.32, 468, 560)
MONT0 = (1.12, 262, 600)
MONT1 = (1.18, 256, 610)
OTS = (1.6, 484, 520)
END = (1.04, 388, 520)


def lerp_cam(a, b, q):
    return tuple(mix(x, y, q) for x, y in zip(a, b))


def camera(t):
    if t < .55:
        return lerp_cam(CU, (2.45, 158, 690), t/.55)
    if t < 1.45:
        return lerp_cam((2.45, 158, 690), WIDE, ease((t-.55)/.9))
    if t < 4.92:
        return WIDE
    if t < 6.0:
        return lerp_cam(WIDE, REACT, ease((t-4.92)/.7))
    if t < 8.0:
        return WIDE
    if t < 12.9:
        if t < 8.6:
            return lerp_cam(WIDE, MONT0, ease((t-8.0)/.6))
        return lerp_cam(MONT0, MONT1, smooth((t-8.6)/4.0))
    if t < 13.62:
        return MONT1
    if t < 15.90:
        return lerp_cam(MONT1, WIDE, ease((t-13.62)/.9))
    if t < 17.05:
        return lerp_cam(OTS, (1.65, 486, 520), (t-15.90)/1.15)
    if t < 17.30:
        return CU
    if t < 18.40:
        return lerp_cam(CU, WIDE, ease((t-17.30)/.42))
    return lerp_cam(WIDE, END, ease((t-18.40)/1.1))


def painter(im, t):
    z, cx, cy = camera(t)
    return Painter(im, z, (270-cx*z, 480-cy*z))


# ------------------------------------------------------------------ actor
def hair(p, s, t):
    hx, hy = s['head']; sx, sy = s['shoulder']
    ux, uy = hx-sx, hy-sy
    d = math.hypot(ux, uy) or 1
    up = math.atan2(uy/d, ux/d)
    f = s['facing']
    a = s['age']
    r = 35.2
    c = color(color('#2d3754', '#7d8696', smooth(a/.5)), '#bcc3ce', smooth((a-.5)/.4))
    back = up - f*math.radians(80)
    front = up + f*math.radians(32*(1-.45*a))
    pts = []
    n = 18
    for k in range(n+1):
        th = mix(back, front, k/n)
        pts.append((hx+math.cos(th)*(r+1.2), hy+math.sin(th)*(r+1.2)))
    for k in range(n, -1, -1):
        th = mix(back, front, k/n)
        q = math.sin(math.pi*k/n)
        rr = r - mix(9, 6, a)*q - .5
        pts.append((hx+math.cos(th)*rr, hy+math.sin(th)*rr))
    p.poly(pts, c)
    if a > .3:
        for k in range(3):
            th = mix(back, front, .25+.25*k)
            x0, y0 = hx+math.cos(th)*(r-2), hy+math.sin(th)*(r-2)
            x1, y1 = hx+math.cos(th)*(r+6), hy+math.sin(th)*(r+6)
            p.line([(x0, y0), (x1+2*f, y1-1)], '#d9dde4', 1.6, a=clamp((a-.3)/.4))
        p.line(pts[:n+1], '#5d6676', 1.3, a=.9*clamp((a-.25)/.4))


def actor_layer(size, s, t, p0):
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
    hair(p, s, t)
    return im


def composite_actor(im, s, t, p0, halo, strength):
    layer = actor_layer(im.size, s, t, p0)
    box = layer.getbbox()
    if not box:
        return
    pad = round(im.width/540*21*p0.zoom)
    box = (max(0, box[0]-pad), max(0, box[1]-pad), min(im.width, box[2]+pad), min(im.height, box[3]+pad))
    crop = layer.crop(box); mask = crop.getchannel('A')
    for radius, alpha in [(9, .12), (3.5, .24)]:
        glow = mask.filter(ImageFilter.GaussianBlur(radius*im.width/540*p0.zoom)).point(lambda v: round(v*alpha*strength))
        im.paste(halo, box[:2], glow)
    im.paste(crop, box[:2], mask)


def near_arm(p, s):
    limb(p, [s['shoulder'], s['elbow'], s['hand']], [8.2, 7.9, 7.0], CORE)


def motes(p, t):
    c = color('#9fe8ff', '#ffd98a', W.warmth(t))
    for k in range(22):
        x = 260 + (k*37.7 + 6*math.sin(t*.7+k)) % 300
        y = 300 + (k*53.3 - t*9*(1+k % 3)) % 520
        a = .18 + .22*W.warmth(t) + .1*W.daylight(t)
        p.ellipse((x-1.1, y-1.1, x+1.1, y+1.1), c, a=a*(.5+.5*math.sin(t*2+k)))


# ------------------------------------------------------------------ captions
CAPTIONS = [
    dict(start=.46, end=1.45, alpha=1.0, hit=.70,
         lines=[(160, 56, [('Five more', WHITE)]), (224, 76, [('minutes.', CYAN)])]),
    dict(start=1.90, end=2.62, alpha=.88, lines=[(160, 58, [('Five more…', CYAN)])]),
    dict(start=2.66, end=3.34, alpha=.72, lines=[(160, 48, [('…five more.', CYAN)])]),
    dict(start=6.28, end=7.00, alpha=.62, lines=[(160, 40, [('Five more minutes.', CYAN)])]),
    dict(start=15.95, end=17.05, alpha=1.0, hit=16.30,
         lines=[(160, 42, [('Five more minutes', WHITE)]), (218, 56, [('cost me years.', CORAL)])]),
    dict(start=18.70, end=20.20, alpha=1.0, hit=18.95,
         lines=[(162, 52, [('First ring.', WHITE)]), (232, 84, [('Get up.', GOLD)])]),
]


def caption_transform(t, c, i):
    age = t-c['start']-i*.07
    if age < 0 or t >= c['end']:
        return None
    enter = clamp(age/.22)
    if age < .11:
        z = mix(.86, 1.06, 1-(1-clamp(age/.11))**3)
    else:
        z = mix(1.06, 1, ease((age-.11)/.16))
    alpha = ease(age/.08)
    if c['end'] < 20:
        alpha *= 1-ease((t-(c['end']-.12))/.12)
    pulse = clamp((t-c.get('hit', 99))/.34)
    if i == len(c['lines'])-1 and 0 < pulse < 1:
        z *= 1+.06*math.sin(math.pi*pulse)**2
    return z, 14*(1-enter)**3, alpha*c['alpha']


def draw_captions(im, t):
    p = Painter(im)
    for c in CAPTIONS:
        if not c['start'] <= t < c['end']:
            continue
        for i, (y, size, spans) in enumerate(c['lines']):
            tr = caption_transform(t, c, i)
            if tr is None:
                continue
            z, dy, alpha = tr
            src = text_sprite(tuple(spans), round(size*p.scale), True)
            src = src.resize((max(1, round(src.width*z)), max(1, round(src.height*z))), Image.Resampling.LANCZOS)
            if alpha < .999:
                src = src.copy(); src.putalpha(src.getchannel('A').point(lambda v: round(v*alpha)))
            x, yy = p.p((270, y+dy))
            im.paste(src, (round(x-src.width/2), round(yy-src.height/2)), src)


# ------------------------------------------------------------------ finish
@lru_cache(maxsize=2)
def finish_maps(w, h):
    yy, xx = np.mgrid[:h, :w]
    shade = .03+.10*((xx/w-.5)/.5)**2+.08*np.maximum(0, (yy/h-.72)/.28)+.10*np.maximum(0, (.12-yy/h)/.12)
    grain = np.random.default_rng(731).normal(0, .9, (h, w, 1)).astype(np.float32)
    return shade.astype(np.float32)[:, :, None], grain


def finish(im, t):
    a = np.asarray(im).astype(np.float32)
    h, w = a.shape[:2]
    shade, grain = finish_maps(w, h)
    dim = .12*smooth((t-S.CLOCK_DIES)/.4)*(1-smooth((t-13.7)/.6)) + .08*smooth((t-14.2)/1.0)*(t < 17.05)
    a = (a+grain)*(1-shade)*(1-dim) + np.array([10, 16, 28], np.float32)*shade
    warm = W.warmth(t)
    if warm > 0:
        a = a*(1-.10*warm) + np.array([255, 196, 120], np.float32)*.10*warm
    # the alarm that wakes him for real: a brief flash on the cut
    flash = .30*(1-clamp((t-17.05)/.14)) if t >= 17.05 else 0
    if flash > 0:
        a = a*(1-flash) + 255*flash
    return Image.fromarray(np.clip(a, 0, 255).astype('uint8'))


# ------------------------------------------------------------------ frame
def frame(t, width=1080):
    h = round(width*16/9)
    im = Image.new('RGB', (width, h), '#0d1424')
    p = painter(im, t)
    s = S.state(t)
    W.draw_room(p, t)
    W.draw_window(p, t)
    W.draw_curtains(p, t)
    W.light_beam(p, t)
    motes(p, t)
    W.draw_nightstand(p, t)
    text, col, lit, dead = S.clock_display(t)
    ring, phase = S.ring_amount(t)
    W.draw_clock(p, t, text, col, ring, lit, phase, dead)
    W.draw_bed(p, t)
    lift = S.blanket_lift(t)
    bed = S.in_bed(t)
    if not bed:
        W.draw_bed(p, t, front=True)
    halo = color((175, 236, 255), (255, 226, 170), W.warmth(t))
    composite_actor(im, s, t, p, halo, .75)
    if bed:
        W.blanket_cover(p, t, lift)
        near_arm(p, s)
        hx, hy = s['hand']
        p.ellipse((hx-7, hy-7, hx+7, hy+7), CORE)
    W.ring_marks(p, t, ring, phase)
    im = finish(im, t)
    draw_captions(im, t)
    return im
