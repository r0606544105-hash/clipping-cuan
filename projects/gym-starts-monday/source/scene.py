"""Frame compositor for "Gym Starts Monday": camera, set, actor (with the growing
belly), props (chips bag, shoes), light, captions and finish."""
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
CORAL = '#ff8a7a'


# ------------------------------------------------------------------ cameras (zoom, centre x, centre y)
HOOK = (1.98, 480, 664)
STD = (1.80, 478, 646)
C2_PUSH = (1.88, 470, 654)
F_PUSH = (1.90, 486, 656)
F_SHOES = (1.94, 446, 670)
F_TIE = (1.86, 424, 666)
F_RISE = (1.74, 426, 650)
F_DOOR = (1.52, 318, 640)
F_END = (1.48, 322, 648)


def lerp_cam(a, b, q):
    return tuple(mix(x, y, q) for x, y in zip(a, b))


def camera(t):
    a, b, name = S.segment(t)
    if name == 'c1':
        return lerp_cam(HOOK, STD, ease((t-.9)/1.0))
    if name == 'c2':
        return lerp_cam(STD, C2_PUSH, smooth((t-3.0)/1.1)) if t < 4.3 else lerp_cam(C2_PUSH, STD, ease((t-4.3)/.8))
    if name != 'final':
        u = (t-a)/(b-a)
        z, x, y = STD
        return (z*(1+.025*u), x, y)
    if t < 11.5:
        return lerp_cam(STD, F_PUSH, smooth((t-9.75)/1.6))
    if t < 12.5:
        return lerp_cam(F_PUSH, F_SHOES, ease((t-11.5)/.9))
    if t < 14.5:
        return lerp_cam(F_SHOES, F_TIE, ease((t-12.5)/.9))
    if t < 15.6:
        return lerp_cam(F_TIE, F_RISE, ease((t-14.5)/1.0))
    if t < 17.4:
        return lerp_cam(F_RISE, F_DOOR, smooth((t-15.6)/1.8))
    return lerp_cam(F_DOOR, F_END, smooth((t-17.4)/2.6))


def painter(im, t):
    z, cx, cy = camera(t)
    sc = im.width/540
    return Painter(im, z, (270-cx*z, im.height/sc/2-cy*z))


# ------------------------------------------------------------------ actor
def hair(p, s):
    hx, hy = s['head']; sx, sy = s['shoulder']
    up = math.atan2(hy-sy, hx-sx)
    f = s['facing']; m = s['mess']; r = 35.2
    c = '#2d3754'
    back = up - f*math.radians(84); front = up + f*math.radians(32)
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
    nt = 2 + round(5*m)
    for k in range(nt):
        q = (k+.5)/nt
        th = mix(back+.15, front-.1, q)
        ln = 4 + 8*m*(.6+.4*math.sin(k*2.3))
        bend = 5*m*math.sin(k*1.7+1)
        b0 = (hx+math.cos(th-.09)*(r-1), hy+math.sin(th-.09)*(r-1))
        b1 = (hx+math.cos(th+.09)*(r-1), hy+math.sin(th+.09)*(r-1))
        tip = (hx+math.cos(th)*(r+ln)+bend*math.cos(th+1.57), hy+math.sin(th)*(r+ln)+bend*math.sin(th+1.57))
        p.poly([b0, tip, b1], c)


def belly(s):
    """Belly: a round bulge on the front of the lower torso; grows with the Mondays."""
    g = s.get('sag', 0.)
    if g <= 0:
        return None
    hx, hy = s['hip']; sx, sy = s['shoulder']
    ux, uy = sx-hx, sy-hy
    d = math.hypot(ux, uy); ux, uy = ux/d, uy/d
    f = s['facing']
    # forward normal (toward the facing side)
    nx, ny = -uy, ux
    if nx*f < 0:
        nx, ny = -nx, -ny
    r = 11 + 13*g
    c = (hx + ux*d*.40 + nx*(4 + 12*g), hy + uy*d*.40 + ny*(4 + 12*g))
    return c, r


def actor_layer(size, s, p0):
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
    b = belly(s)
    if b:
        (cx, cy), r = b
        p.ellipse((cx-r, cy-r*.92, cx+r, cy+r*.92), CORE)
    limb(p, [s['shoulder'], s['elbow'], s['hand']], [8.2, 7.9, 7.0], CORE)
    x, y = s['head']
    p.ellipse((x-35.2, y-35.2, x+35.2, y+35.2), CORE)
    hair(p, s)
    return im


def composite_actor(im, s, p0, halo, strength=.55):
    layer = actor_layer(im.size, s, p0)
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


def dim(im, amount, tint=(0, 0, 0)):
    a = np.asarray(im).astype(np.float32)
    a = a*(1-amount) + np.array(tint, np.float32)*amount
    im.paste(Image.fromarray(np.clip(a, 0, 255).astype('uint8')))


# ------------------------------------------------------------------ scene
def draw_scene(im, t):
    p = painter(im, t)
    W.draw_room(p, t)
    W.draw_couch(p, t)
    W.draw_wrappers(p, t)
    s = S.him_state(t)
    wn, wf = S.wearing(t)
    d = S.dust(t)
    new = S.seg_name(t) in ('c1', 'c2')
    if not wf:
        W.draw_shoe(p, S.SHOE_F, 0, t, d, tag=new)
    if not wn:
        W.draw_shoe(p, S.SHOE_N, 0, t, d, tag=new)
    if not (wn and wf):
        W.cobweb(p, t, d)
    m = W.mode(t)
    halo = {'eve': '#ffd8a8', 'morning': '#e8eef5', 'dawn': '#9fb4e0'}[m]
    halo = color(halo, '#ffd08a', W.door_light(t))
    composite_actor(im, s, p, rgb(halo))
    bow = S.laces_tied(t)
    if wf:
        W.draw_shoe(p, s['farfoot'], s['farfoot_pitch'], t, d, bow=bow)
    if wn:
        W.draw_shoe(p, s['foot'], s['foot_pitch'], t, d, bow=bow)
    if wn or wf:
        # hands tying the laces stay in front of the shoes
        if S.BEND[0] <= t < S.SIT_UP:
            limb(p, [s['farshoulder'], s['farelbow'], s['farhand']], [7.45, 7.45, 6.6], CORE)
            limb(p, [s['shoulder'], s['elbow'], s['hand']], [8.2, 7.9, 7.0], CORE)
    bag = S.bag_state(t, s)
    W.draw_bag(p, bag, t)
    if bag[3] == 'hand':
        # his near hand is drawn over the bag when it is not inside it
        hx, hy = s['hand']
        if math.dist((hx, hy), (bag[0], bag[1])) > 16:
            limb(p, [s['shoulder'], s['elbow'], s['hand']], [8.2, 7.9, 7.0], CORE)
    W.dust_puff(p, t)
    W.couch_puff(p, t)
    if m == 'dawn':
        dim(im, .10*(1-W.door_light(t)), (6, 10, 24))


# ------------------------------------------------------------------ captions
CAPTIONS = [
    dict(start=.30, end=2.30, alpha=1.0, hit=.55,
         lines=[(330, 44, [('Gym starts', WHITE)]), (440, 54, [('Monday.', CORAL)])]),
    dict(start=4.30, end=5.18, alpha=1.0, hit=4.55, lines=[(370, 50, [('Next ', WHITE), ('Monday.', CORAL)])]),
    dict(start=6.80, end=7.46, alpha=.95, hit=7.0, lines=[(370, 44, [('Next Monday…', WHITE)])]),
    dict(start=17.55, end=20.30, alpha=1.0, hit=18.2,
         lines=[(330, 54, [('Monday', WHITE)]), (434, 50, [('is ', WHITE), ('today.', GOLD)])]),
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
            # caption y is given in 1920-px frame units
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
    a = (a+grain)*(1-shade) + np.array([4, 6, 12], np.float32)*shade
    return Image.fromarray(np.clip(a, 0, 255).astype('uint8'))


def frame(t, width=1080):
    h = round(width*16/9)
    im = Image.new('RGB', (width, h), '#08090d')
    draw_scene(im, t)
    im = finish(im)
    draw_captions(im, t)
    return im
