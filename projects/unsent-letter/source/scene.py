"""Frame compositor for "Say It" (unsent-letter): camera, set, actors, props, captions and finish."""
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
REDC = '#ff8a6a'
HAIR_HIM = '#2d3754'
HAIR_FRIEND = '#a8582e'


# ------------------------------------------------------------------ cameras (zoom, centre x, centre y)
HOOK = (2.40, 332, 664)
C1 = (1.58, 340, 636)
BOXC = (1.78, 352, 646)
C1E = (1.64, 338, 640)
WINC = (1.70, 330, 612)
WIDE = (1.50, 296, 690)
DOORC = (1.78, 290, 634)
HUGC = (1.72, 272, 588)


def lerp_cam(a, b, q):
    return tuple(mix(x, y, q) for x, y in zip(a, b))


def camera(t):
    a, b, name = S.segment(t)
    if name == 'c1':
        if t < 1.3:
            return lerp_cam(HOOK, lerp_cam(HOOK, C1, .12), smooth(t/1.3))
        if t < 2.3:
            return lerp_cam(lerp_cam(HOOK, C1, .12), C1, smooth((t-1.3)/1.0))
        if t < 3.1:
            return lerp_cam(C1, BOXC, smooth((t-2.6)/.5))
        return lerp_cam(BOXC, C1E, smooth((t-3.8)/.8))
    if name in ('m0', 'm1', 'm2', 'm3'):
        return lerp_cam(C1, C1E, (t-a)/(b-a))
    if name == 'last':
        if t < 10.5:
            return lerp_cam(C1, C1E, (t-a)/(b-a))
        if t < 11.2:
            return lerp_cam(C1E, WINC, smooth((t-10.5)/.5))
        if t < 11.3:
            return WINC
        return lerp_cam(WINC, WIDE, smooth((t-11.3)/.45))
    if t < 16.2:
        return lerp_cam(DOORC, lerp_cam(DOORC, HUGC, .15), smooth((t-12.4)/3.8))
    return lerp_cam(lerp_cam(DOORC, HUGC, .15), HUGC, smooth((t-16.2)/3.4))


def painter(im, t):
    z, cx, cy = camera(t)
    sc = im.width/540
    return Painter(im, z, (270-cx*z, im.height/sc/2-cy*z))


# ------------------------------------------------------------------ actor
ARM_R = ([8.2, 7.9, 7.0], [7.45, 7.45, 6.6])


def actor_layer(size, s, p0, t, hair_c):
    im = Image.new('RGBA', size)
    p = p0.clone(im)
    near_r, far_r = ARM_R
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
    hair(p, s, hair_c)
    return im


def hair(p, s, c):
    hx, hy = s['head']; sx, sy = s['shoulder']
    up = math.atan2(hy-sy, hx-sx)
    f = s['facing']; r = 35.2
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


def composite_actor(im, s, p0, halo, t, hair_c=HAIR_HIM, strength=.55, rim=0.):
    layer = actor_layer(im.size, s, p0, t, hair_c)
    box = layer.getbbox()
    if not box:
        return
    pad = round(im.width/540*21*p0.zoom)
    box = (max(0, box[0]-pad), max(0, box[1]-pad), min(im.width, box[2]+pad), min(im.height, box[3]+pad))
    crop = layer.crop(box); mask = crop.getchannel('A')
    if rim > 0:
        # thin dark contour: keeps two overlapping white figures readable (hug)
        k = max(3, round(im.width/540*p0.zoom*1.6)) | 1
        edge = mask.filter(ImageFilter.MaxFilter(k)).point(lambda v: round(v*rim))
        im.paste((40, 34, 52), box[:2], edge)
    for radius, alpha in [(9, .12), (3.5, .24)]:
        glow = mask.filter(ImageFilter.GaussianBlur(radius*im.width/540*p0.zoom)).point(lambda v: round(v*alpha*strength))
        im.paste(halo, box[:2], glow)
    im.paste(crop, box[:2], mask)


# ------------------------------------------------------------------ scene
def draw_scene(im, t):
    p = painter(im, t)
    s = S.him_state(t)
    if S.interior(t):
        halo = rgb('#ffd8a0')
        W.draw_room(p, t)
        W.draw_chair(p, t)
        W.draw_desk_back(p, t)
        W.draw_floor_heap(p, t)
        W.draw_desk_top(p, t)
        W.draw_paper(p, t)
        W.draw_box(p, t, 'back')
        composite_actor(im, s, p, halo, t)
        W.draw_box(p, t, 'front')
        W.draw_pen(p, t)
        W.draw_letter(p, t)
        W.draw_avalanche(p, t)
    else:
        W.draw_street(p, t)
        f = S.friend_state(t)
        po = S.porch(t)
        halo = rgb(color('#a8b8e0', '#ffd8a0', po))
        W.draw_door_panel(p, t)
        if f:
            composite_actor(im, f, p, rgb('#ffd8a0'), t, HAIR_FRIEND)
        rim = .85*smooth((t-S.F_STEP[0])/.4) if f else 0.
        composite_actor(im, s, p, halo, t, rim=rim)
        W.draw_letter(p, t)
        W.draw_knock_lines(p, t, s)


# ------------------------------------------------------------------ captions
# each line: (y px in the 1080x1920 frame, size, spans, delay s)
CAPTIONS = [
    dict(start=2.00, end=4.50, alpha=1.0, hit=S.LID_SHUT[1],
         lines=[(352, 52, [("I'll send it", WHITE)], 0.), (462, 60, [('tomorrow.', GOLDC)], 1.56)]),
    dict(start=10.88, end=11.50, alpha=1.0, hit=11.06, lines=[(326, 62, [('Too ', WHITE), ('late?', REDC)], 0.)]),
    dict(start=16.86, end=20.30, alpha=1.0, hit=17.2,
         lines=[(332, 60, [('Say it', GOLDC)], 0.), (414, 41, [("before it's too late.", WHITE)], .30)]),
]


def caption_transform(t, c, i):
    age = t-c['start']-c['lines'][i][3]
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
        for i, (y, size, spans, _d) in enumerate(c['lines']):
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
