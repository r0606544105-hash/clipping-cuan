"""Frame compositor for "One a Day" (first-step): camera, set, actor, jug,
rep counter, captions and finish."""
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'common'))

from drawing import Painter, text_sprite, clamp, ease, mix, color, rgb, WHITE, GOLD
from poses import limb
import world as W
import story as S
from rig import smooth

CORE = '#f7f7f4'
GOLDC = '#ffc94a'


# ------------------------------------------------------------------ cameras (zoom, centre x, centre y)
HOOK = (1.95, 420, 650)
PUSH = (1.52, 258, 585)
PUSH2 = (1.58, 254, 592)
KNEELC = (1.66, 240, 585)
MARKC = (2.05, 262, 640)
REVEAL = (1.48, 300, 580)
JUGC = (1.80, 425, 640)
END = (1.58, 366, 606)


def lerp_cam(a, b, q):
    return tuple(mix(x, y, q) for x, y in zip(a, b))


def camera(t):
    a, b, name = S.segment(t)
    if name == 'c1':
        if t < 1.4:
            return lerp_cam(HOOK, lerp_cam(HOOK, PUSH, .08), smooth(t/1.4))
        if t < 3.4:
            return lerp_cam(lerp_cam(HOOK, PUSH, .08), PUSH, smooth((t-1.4)/1.3))
        if t < 4.3:
            return lerp_cam(PUSH, KNEELC, smooth((t-3.4)/.9))
        return lerp_cam(KNEELC, MARKC, smooth((t-4.3)/.5))
    if name != 'final':
        return lerp_cam(PUSH, PUSH2, (t-a)/(b-a))
    if t < 11.3:
        return lerp_cam(PUSH2, PUSH, smooth((t-10)/1.3))
    if t < 12.6:
        return lerp_cam(PUSH, REVEAL, smooth((t-11.3)/1.2))
    if t < 15.6:
        return lerp_cam(REVEAL, JUGC, smooth((t-12.6)/1.4))
    return lerp_cam(JUGC, END, smooth((t-15.6)/1.6))


def painter(im, t):
    z, cx, cy = camera(t)
    sc = im.width/540
    return Painter(im, z, (270-cx*z, im.height/sc/2-cy*z))


# ------------------------------------------------------------------ actor
def arm_r(s):
    k = 1 + .22*s.get('fit', 0)
    return [8.2*k, 7.9*k, 7.0], [7.45*k, 7.45*k, 6.6]


def actor_layer(size, s, p0, t):
    im = Image.new('RGBA', size)
    p = p0.clone(im)
    near_r, far_r = arm_r(s)
    limb(p, [s['farshoulder'], s['farelbow'], s['farhand']], far_r, CORE)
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
    limb(p, [s['shoulder'], s['elbow'], s['hand']], near_r, CORE)
    x, y = s['head']
    p.ellipse((x-35.2, y-35.2, x+35.2, y+35.2), CORE)
    hair(p, s)
    return im


def hair(p, s):
    hx, hy = s['head']; sx, sy = s['shoulder']
    up = math.atan2(hy-sy, hx-sx)
    f = s['facing']; r = 35.2
    c = '#2d3754'
    back = up - f*math.radians(86); front = up + f*math.radians(30)
    pts = []
    n = 18
    for k in range(n+1):
        th = mix(back, front, k/n)
        pts.append((hx+math.cos(th)*(r+1.2), hy+math.sin(th)*(r+1.2)))
    for k in range(n, -1, -1):
        th = mix(back, front, k/n)
        q = math.sin(math.pi*k/n)
        pts.append((hx+math.cos(th)*(r-9*q-.5), hy+math.sin(th)*(r-9*q-.5)))
    p.poly(pts, c)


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


def near_forearm(p, s):
    near_r, _ = arm_r(s)
    limb(p, [s['elbow'], s['hand']], near_r[1:], CORE)


def draw_counter(p, t):
    c = S.counter(t)
    if not c:
        return
    n, age = c
    big = n == 100
    z = 1.0
    if age < .10:
        z = mix(.6, 1.18 if big else 1.12, 1-(1-age/.10)**3)
    elif age < .30:
        z = mix(1.18 if big else 1.12, 1., ease((age-.10)/.20))
    a = ease(age/.06)
    if S.seg_name(t) == 'c1':
        a *= 1-ease((t-S.KNEEL[1])/.3)
    if S.seg_name(t) == 'final' and t > S.JUMP_IN[0]:
        a *= 1-ease((t-S.JUMP_IN[0])/.3)
    size = (34 if not big else 40)*z
    x, y = 330, 452
    col = GOLDC
    w = (52 if n < 10 else 66 if n < 100 else 84)*z
    p.rect((x-w/2, y-24*z, x+w/2, y+30*z), '#1a1410', radius=10*z, a=.55*a)
    W.world_text(p, (x+1.4, y+1.6), str(n), size, '#1a1208', a=.55*a)
    W.world_text(p, (x, y), str(n), size, col, a=a)
    W.world_text(p, (x, y+size*.62), 'push-ups' if n != 1 else 'push-up', 9, '#fff4dc', a=.9*a)


# ------------------------------------------------------------------ scene
def draw_scene(im, t):
    p = painter(im, t)
    W.draw_room(p, t)
    W.draw_dispenser(p, t)
    s = S.him_state(t)
    halo = rgb(W.C('halo', t))
    composite_actor(im, s, p, halo, t)
    W.draw_jug(p, t, front=True)
    if S.holding_jug(t):
        near_forearm(p, s)
    W.draw_held_chalk(p, t)
    W.dust_puff(p, t)
    W.sweat(p, t, s)
    draw_counter(p, t)


# ------------------------------------------------------------------ captions
CAPTIONS = [
    dict(start=.20, end=1.26, alpha=1.0, hit=.84, lines=[(338, 60, [('Too ', WHITE), ('heavy.', '#ff8a6a')])]),
    dict(start=3.96, end=4.78, alpha=1.0, hit=4.40, lines=[(338, 60, [('Just ', WHITE), ('one.', GOLDC)])]),
    dict(start=16.30, end=20.30, alpha=1.0, hit=16.9,
         lines=[(330, 54, [('Small steps,', WHITE)]), (440, 62, [('big ', WHITE), ('years.', GOLDC)])]),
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
