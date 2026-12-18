"""Frame compositor for "Saving It for Someday": camera, set, actor (ageing hair,
worn shirt), box and items, light, captions and finish."""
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
GOLD = '#ffc24a'
ORANGE = '#ffa04a'


# ------------------------------------------------------------------ cameras (zoom, centre x, centre y)
HOOK = (2.06, 324, 600)
STD = (1.92, 332, 608)
M_PUSH = (1.98, 334, 606)
F_OPEN = (1.98, 336, 608)
F_TICKET = (2.00, 336, 700)
F_SAG = (2.00, 330, 640)
F_SUN = (1.90, 330, 606)
F_DANCE = (1.84, 326, 604)
F_END = (1.92, 322, 608)


def lerp_cam(a, b, q):
    return tuple(mix(x, y, q) for x, y in zip(a, b))


def camera(t):
    a, b, name = S.segment(t)
    if name == 'c1':
        return lerp_cam(HOOK, STD, ease((t-1.0)/1.4))
    if name != 'final':
        u = (t-a)/(b-a)
        return lerp_cam(STD, M_PUSH, u)
    if t < 9.6:
        return lerp_cam(STD, F_OPEN, smooth((t-8.2)/1.2))
    if t < 11.8:
        return lerp_cam(F_OPEN, F_TICKET, smooth((t-10.6)/.8))
    if t < 12.6:
        return lerp_cam(F_TICKET, F_SAG, smooth((t-11.8)/.7))
    if t < 14.2:
        return lerp_cam(F_SAG, F_SUN, smooth((t-12.6)/1.2))
    if t < 17.0:
        return lerp_cam(F_SUN, F_DANCE, smooth((t-14.2)/1.0))
    return lerp_cam(F_DANCE, F_END, smooth((t-17.0)/3.0))


def painter(im, t):
    z, cx, cy = camera(t)
    sc = im.width/540
    return Painter(im, z, (270-cx*z, im.height/sc/2-cy*z))


# ------------------------------------------------------------------ actor
HAIR = ['#2d3754', '#6a6e7a', '#a4a8b0', '#c2c5cb']


def hair_col(g):
    k = min(2, int(g*3)); q = g*3-k
    return color(HAIR[k], HAIR[k+1], q)


def hair(p, s):
    hx, hy = s['head']; sx, sy = s['shoulder']
    up = math.atan2(hy-sy, hx-sx)
    f = s['facing']; g = s.get('age', 0); r = 35.2
    c = hair_col(g)
    back = up - f*math.radians(86 - 14*g); front = up + f*math.radians(30 - 26*g)   # recedes with age
    th_max = mix(9, 5, g)
    pts = []
    n = 18
    for k in range(n+1):
        th = mix(back, front, k/n)
        pts.append((hx+math.cos(th)*(r+1.2), hy+math.sin(th)*(r+1.2)))
    for k in range(n, -1, -1):
        th = mix(back, front, k/n)
        q = math.sin(math.pi*k/n)
        pts.append((hx+math.cos(th)*(r-th_max*q-.5), hy+math.sin(th)*(r-th_max*q-.5)))
    p.poly(pts, c)
    if g > .6:      # a couple of wispy strands
        for k in range(3):
            th = mix(back, front, .3+.2*k)
            p.line([(hx+math.cos(th)*r, hy+math.sin(th)*r), (hx+math.cos(th+.08)*(r+6), hy+math.sin(th+.08)*(r+6))], c, 1.2)


def actor_layer(size, s, p0, t):
    im = Image.new('RGBA', size)
    p = p0.clone(im)
    limb(p, [s['farshoulder'], s['farelbow'], s['farhand']], [7.45, 7.45, 6.6], CORE)
    W.shirt_sleeve(p, s, t, near=False)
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
    W.shirt_torso(p, s, t)
    limb(p, [s['shoulder'], s['elbow'], s['hand']], [8.2, 7.9, 7.0], CORE)
    W.shirt_sleeve(p, s, t, near=True)
    x, y = s['head']
    p.ellipse((x-35.2, y-35.2, x+35.2, y+35.2), CORE)
    hair(p, s)
    return im


def composite_actor(im, s, p0, halo, t, strength=.55):
    layer = actor_layer(im.size, s, p0, t)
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


def hands_over(p, s, two):
    """Re-draw the forearms/hands over a held prop (grip)."""
    limb(p, [s['elbow'], s['hand']], [7.9, 7.0], CORE)
    if two:
        limb(p, [s['farelbow'], s['farhand']], [7.45, 6.6], CORE)


# ------------------------------------------------------------------ scene
def draw_scene(im, t):
    p = painter(im, t)
    W.draw_room(p, t)
    W.draw_dresser(p, t)
    W.draw_box_back(p, t)
    s = S.him_state(t)
    halo = color('#ffe2b8', '#c8ccd8', W.grey(t))
    composite_actor(im, s, p, rgb(halo), t)
    held = S.held_item(t)
    inside = False
    if held:
        hy = (s['hand'][1] + s['farhand'][1])/2 if held[1] == 'two' else s['hand'][1]
        inside = hy > S.BOX[2]+4 and S.BOX[0] < s['hand'][0] < S.BOX[1]+8
        if inside:
            W.draw_held(p, s, t, *held)
            hands_over(p, s, held[1] == 'two')
    W.draw_box_front(p, t)
    if held and not inside:
        W.draw_held(p, s, t, *held)
        hands_over(p, s, held[1] == 'two')
    tk = S.ticket_state(t)
    if tk and tk[0] != 'shirt':
        x, y, ang, where = tk
        stamp_a = 1.
        W.draw_ticket(p, (x, y), ang, t, scale=1.45, stamp=True, stamp_a=stamp_a)
    W.draw_moth(p, t)
    W.dust_puff(p, t)
    W.snap_spark(p, t, s)
    W.sun_motes(p, t)


# ------------------------------------------------------------------ captions
CAPTIONS = [
    dict(start=.25, end=2.60, alpha=1.0, hit=.70,
         lines=[(324, 50, [('Too nice', WHITE)]), (430, 58, [('for today.', ORANGE)])]),
    dict(start=4.80, end=5.66, alpha=1.0, hit=5.05, lines=[(366, 54, [('Some', WHITE), ('day…', ORANGE)])]),
    dict(start=16.75, end=20.30, alpha=1.0, hit=17.3,
         lines=[(324, 56, [('Someday', WHITE)]), (430, 54, [('is ', WHITE), ('not a day.', GOLD)])]),
]


def caption_transform(t, c, i):
    age = t-c['start']-i*.14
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
    return z, 12*(1-enter)**3, alpha*c['alpha']


def _caption_sprites(t, width):
    p = Painter(Image.new('RGB', (8, 8)))
    p.scale = width/540
    out = []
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
            x, yy = width/2, (y+dy)*width/1080
            out.append((src, round(x-src.width/2), round(yy-src.height/2)))
    return out


def draw_captions(im, t):
    for src, x, y in _caption_sprites(t, im.width):
        im.paste(src, (x, y), src)


def caption_ink(t, width=1080, thr=140):
    out = []
    for src, x, y in _caption_sprites(t, width):
        bb = src.getchannel('A').point(lambda v: 255 if v >= thr else 0).getbbox()
        if bb:
            out.append((x+bb[0], y+bb[1], x+bb[2], y+bb[3]))
    return out


# ------------------------------------------------------------------ finish
@lru_cache(maxsize=2)
def finish_maps(w, h):
    yy, xx = np.mgrid[:h, :w]
    shade = .03+.10*((xx/w-.5)/.5)**2 + .05*np.maximum(0, (yy/h-.8)/.2)
    grain = np.random.default_rng(731).normal(0, .9, (h, w, 1)).astype(np.float32)
    return shade.astype(np.float32)[:, :, None], grain


def finish(im):
    a = np.asarray(im).astype(np.float32)
    h, w = a.shape[:2]
    shade, grain = finish_maps(w, h)
    a = (a+grain)*(1-shade) + np.array([10, 8, 8], np.float32)*shade
    return Image.fromarray(np.clip(a, 0, 255).astype('uint8'))


def frame(t, width=1080):
    h = round(width*16/9)
    im = Image.new('RGB', (width, h), '#08090d')
    draw_scene(im, t)
    im = finish(im)
    draw_captions(im, t)
    return im
