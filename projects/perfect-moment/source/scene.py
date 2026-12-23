"""Frame compositor for "Only Now" (perfect-moment): camera, garden, house, light, actor, weather, captions."""
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'common'))

from drawing import Painter, text_sprite, clamp, ease, mix, WHITE
from poses import limb
import world as W
import story as S
from rig import smooth

CORE = '#f7f7f4'
GOLDC = '#ffc94a'
ICE, HOT, LEAFC, PINK, BLUE = '#8fdcff', '#ffb98a', '#ffd98a', '#ff9ccb', '#9ec9ff'
HAIR = '#2d3754'

# ------------------------------------------------------------------ cameras (zoom, centre x, centre y)
HOOK = (2.02, 304, 603)
C1B = (1.95, 288, 596)
M0, M1 = (1.92, 289, 596), (1.97, 289, 598)
P0, P1 = (1.98, 300, 645), (2.06, 302, 647)
R0, R1 = (2.02, 296, 646), (2.20, 299, 652)
RLOOK = (2.02, 288, 642)
RUP = (2.02, 298, 612)
RDOOR = (2.0, 298, 604)
RKITE = (2.10, 294, 610)
RWALK = (1.72, 372, 612)
RSOAK = (1.74, 412, 608)
RARMS = (1.62, 424, 600)
REND = (1.42, 432, 560)
REND2 = (1.47, 434, 566)


def lc(a, b, q):
    return tuple(mix(x, y, q) for x, y in zip(a, b))


def track(t, ks):
    if t <= ks[0][0]:
        return ks[0][1]
    for (a, c0), (b, c1) in zip(ks, ks[1:]):
        if a <= t < b:
            return lc(c0, c1, smooth((t-a)/(b-a)))
    return ks[-1][1]


def camera(t):
    nm, a = S.seg_name(t), S.seg_start(t)
    if nm == 'c1':
        c = track(t, [(0., HOOK), (1.2, HOOK), (2.0, C1B), (3.7, lc(C1B, (1.98, 286, 598), .8))])
    elif nm == 'wind':                                    # room for the kite that streams out behind him
        c = track(t, [(a, (1.92, 289, 596)), (a+.18, (1.92, 288, 596)), (a+.55, (1.90, 268, 595)), (a+1.0, (1.92, 268, 596)), (a+1.4, (1.96, 280, 598))])
    elif nm in S.MONTAGE:
        c = lc(M0, M1, (t-a)/1.4)
    elif nm == 'perfect':
        c = lc(P0, P1, (t-a)/1.4)
    else:
        c = track(t, [(a, R0), (10.95, R1), (11.35, RLOOK), (11.6, RLOOK), (12.25, RUP), (12.9, RDOOR), (13.7, RDOOR), (14.2, RKITE), (14.5, RKITE), (15.45, RWALK), (15.95, RSOAK),
                      (16.35, RARMS), (17.35, REND), (20., REND2)])
    dy = 0.
    for te in S.slams()+[b for _, b, _w in S.STOMPS]+[x[0] for x in S.SPLASHES[-1:]]:
        u = t-te
        if 0 <= u < .4 and te >= a:
            dy += 2.4*math.sin(u*50)*math.exp(-u*11)
    return c[0], c[1], c[2]+dy


def painter(im, t):
    z, cx, cy = camera(t)
    sc = im.width/540
    return Painter(im, z, (270-cx*z, im.height/sc/2-cy*z))


# ------------------------------------------------------------------ actor
def draw_far(p, s):
    limb(p, [s['farshoulder'], s['farelbow'], s['farhand']], [7.45, 7.45, 6.6], CORE)


def draw_actor(p, s):
    limb(p, [s['hip'], s['farknee'], s['farfoot']], [10.6, 8.9, 7.98], CORE)
    limb(p, [s['hip'], s['knee'], s['foot']], [11.34, 9.55, 8.4], CORE)
    sign = s['facing']
    for (x, y), pitch in ((s['farfoot'], s['farfoot_pitch']), (s['foot'], s['foot_pitch'])):
        a = math.radians(pitch)

        def tr(dx, dy):
            return x+dx*sign*math.cos(a)-dy*math.sin(a), y+dx*sign*math.sin(a)+dy*math.cos(a)
        p.path([('M', *tr(-7, -3)), ('Q', *tr(3, -3), *tr(7, 0)), ('Q', *tr(17, 1), *tr(18, 7)),
                ('Q', *tr(18, 9), *tr(14, 9)), ('L', *tr(-7, 9)), ('Q', *tr(-11, 5), *tr(-7, -3))], CORE)
    limb(p, [s['neck'], s['shoulder'], s['hip']], [9.2, 11.0, 11.34], CORE, rounding=.18)
    x, y = s['head']
    p.ellipse((x-35.2, y-35.2, x+35.2, y+35.2), CORE)
    hair(p, s)


def hair(p, s):
    hx, hy = s['head']; sx, sy = s['shoulder']
    up = math.atan2(hy-sy, hx-sx)
    f = s['facing']; r = 35.2
    back = up-f*math.radians(86); front = up+f*math.radians(30)
    pts, n = [], 18
    for k in range(n+1):
        th = mix(back, front, k/n)
        pts.append((hx+math.cos(th)*(r+1.2), hy+math.sin(th)*(r+1.2)))
    for k in range(n, -1, -1):
        th = mix(back, front, k/n); q = math.sin(math.pi*k/n)
        pts.append((hx+math.cos(th)*(r-9*q-.5), hy+math.sin(th)*(r-9*q-.5)))
    p.poly(pts, HAIR)


def far_in_front(t):
    """palm test (c1) and brow wipe (heat): the far hand must stay visible over kite and head"""
    return S.seg_name(t) == 'heat' and t > S.seg_start(t)+S.M_SHUT[1]+.1


def draw_fg(p, s, t):
    k = S.kite(t)
    if k['behind']:
        W.draw_kite(p, k, t)
    if not far_in_front(t):
        draw_far(p, s)
    draw_actor(p, s)
    if not k['behind']:
        W.draw_kite(p, k, t)
    W.draw_string(p, t, s['hand'])
    limb(p, [s['shoulder'], s['elbow'], s['hand']], [8.2, 7.9, 7.0], CORE)
    x, y = s['hand']; r = 7.
    if k['fly'] <= 0:
        p.ellipse((x-r-1, y-r-1, x+r+1, y+r+1), '#8d7f86'); p.ellipse((x-r, y-r, x+r, y+r), CORE)
        limb(p, [S_mid(s['elbow'], s['hand']), s['hand']], [7.4, 7.0], CORE)
    if far_in_front(t):
        limb(p, [s['farshoulder'], s['farelbow'], s['farhand']], [7.45, 8.8, 8.0], '#b59c96')
        draw_far(p, s)
    W.draw_on_him(p, t, s)


def S_mid(a, b):
    return (mix(a[0], b[0], .5), mix(a[1], b[1], .5))


# ------------------------------------------------------------------ light
def light_maps(t, w, h):
    """(set light, actor light) as arrays at w x h: hallway / garden, and daylight falling in through the door."""
    lw, lh = 135, 240
    a, b, k = W.light(t)
    z, cx, cy = camera(t)
    xs = ((np.arange(lw)+.5)/lw*540-270)/z+cx; ys = ((np.arange(lh)+.5)/lh*960-480)/z+cy
    xx, yy = np.meshgrid(xs, ys)
    roof = np.interp(xs, [-60, 160, 364, 365], [-60, 188, 428, 430])       # everything under the roof line left of the wall is inside
    ins = (xx < 326)*(yy > roof[None, :])
    ins = np.asarray(Image.fromarray((ins*255).astype('uint8')).filter(ImageFilter.GaussianBlur(.5*z)), np.float32)/255
    soft = 1/(1+np.exp((xx-326)/9))                       # the light turns gradually over his body in the doorway
    A, B = np.array(a, np.float32), np.array(b, np.float32)
    d = np.clip((318-xx)/150, 0, 1)
    wedge = np.exp(-((yy-(690+40*d))/(120+30*d))**2)*(1-d)**1.3*k
    day = B*1.05
    I = A+(np.maximum(day, A)-A)*(wedge*.9)[..., None]
    setl = B+(I-B)*ins[..., None]
    lift = .42
    body = B+(I-B)*soft[..., None].astype(np.float32)
    act = body+(np.array([1, 1, 1], np.float32)-body)*lift
    act = act*np.array([1, 1, 1.01], np.float32)

    def up(x):
        return np.stack([np.asarray(Image.fromarray(x[..., c].astype(np.float32)).resize((w, h), Image.Resampling.BILINEAR)) for c in range(3)], -1)
    return up(setl.astype(np.float32)), up(np.minimum(act, 1.03).astype(np.float32))


def _down(layer, ss):
    return layer if ss == 1 else layer.convert('RGBa').reduce(ss).convert('RGBA')


def draw_scene(w, h, t, ss=1):
    im = Image.new('RGB', (w*ss, h*ss), '#08090d')
    p = painter(im, t)
    W.draw_garden(p, t)
    W.draw_weather(p, t, 0)
    W.draw_house(p, t)
    W.draw_door(p, t)
    s = S.him_state(t)
    for k in ('foot', 'farfoot'):                        # contact shadows
        x, y = s[k][0]+4, s[k][1]
        a = .30*clamp(1-(S.ANKLE-y)/40)
        p.ellipse((x-17, S.SOLE-1.5, x+17, S.SOLE+4), '#1c1a2a', a=a)
    im = im.reduce(ss) if ss > 1 else im
    setl, act = light_maps(t, w, h)
    im = Image.fromarray(np.clip(np.asarray(im, np.float32)*setl, 0, 255).astype('uint8'))
    if S.kite(t)['fly'] > 0:                              # the flying kite is behind him and in front of the sky
        fx = Image.new('RGBA', (w*ss, h*ss)); W.kite_body(painter(fx, t), S.kite(t), t)
        fx = _down(fx, ss); im.paste(fx, (0, 0), fx)
    duck_front = t > 15.4
    if not duck_front:
        _over(im, t, w, h, ss, W.draw_duck)
    layer = Image.new('RGBA', (w*ss, h*ss))
    draw_fg(painter(layer, t), s, t)
    layer = _down(layer, ss)
    box = layer.getbbox()
    mask = layer.getchannel('A')
    pad = round(w/540*20*p.zoom)
    bx = (max(0, box[0]-pad), max(0, box[1]-pad), min(w, box[2]+pad), min(h, box[3]+pad))
    cm = mask.crop(bx)
    sh = cm.filter(ImageFilter.GaussianBlur(w/540*4.5*p.zoom)).point(lambda v: round(v*.42))
    im.paste((22, 24, 48), bx[:2], sh)                    # separates the white figure from snow and bright sky
    rgbm = np.asarray(layer.convert('RGB').crop(bx), np.float32)*act[bx[1]:bx[3], bx[0]:bx[2]]
    im.paste(Image.fromarray(np.clip(rgbm, 0, 255).astype('uint8')), bx[:2], cm)
    if duck_front:
        _over(im, t, w, h, ss, W.draw_duck)

    def fx(p, t):
        W.draw_cobweb(p, t, s); W.draw_weather(p, t, 1); W.draw_splashes(p, t); W.draw_plink(p, t); W.draw_puffs(p, t); W.draw_quacks(p, t)
    _over(im, t, w, h, ss, fx)
    return im


def _over(im, t, w, h, ss, fn):
    fx = Image.new('RGBA', (w*ss, h*ss))
    fn(painter(fx, t), t)
    if fx.getbbox():
        fx = _down(fx, ss)
        im.paste(fx, (0, 0), fx)


# ------------------------------------------------------------------ captions
# each line: (y px in the 1080x1920 frame, size, spans, delay s)
def _two(a, b, l1, c1, l2, c2, d=.22, s1=58, s2=50):
    return dict(start=a, end=b, hit=a+d+.35, lines=[(334, s1, [(l1, c1)], 0.), (440, s2, [(l2, c2)], d)])


CAPTIONS = [
    dict(start=.10, end=1.10, hit=.45, lines=[(340, 68, [("Let's go!", GOLDC)], 0.)]),
    _two(1.42, 3.62, 'Not perfect.', BLUE, "I'll wait.", WHITE, .82),
    _two(3.80, 5.06, 'Too cold.', ICE, 'Day 94', WHITE),
    _two(5.20, 6.46, 'Too hot.', HOT, 'Day 187', WHITE),
    _two(6.60, 7.86, 'Too windy.', LEAFC, 'Day 263', WHITE),
    _two(8.00, 9.26, 'Perfect!', GOLDC, 'Day 300', WHITE),
    _two(9.55, 11.55, 'Day 365.', WHITE, 'Still waiting.', BLUE, .55, 58, 54),
    dict(start=17.10, end=20.3, hit=17.9, lines=[(326, 40, [('No perfect moment', WHITE)], 0.), (424, 66, [('only now.', GOLDC)], .55)]),
]


def caption_transform(t, c, i):
    age = t-c['start']-c['lines'][i][3]
    if age < 0 or t >= c['end']:
        return None
    enter = clamp(age/.22)
    z = mix(.86, 1.06, 1-(1-clamp(age/.11))**3) if age < .11 else mix(1.06, 1, ease((age-.11)/.16))
    alpha = ease(age/.08)
    if c['end'] < 20:
        alpha *= 1-ease((t-(c['end']-.12))/.12)
    pulse = clamp((t-c['hit'])/.34)
    if i == len(c['lines'])-1 and 0 < pulse < 1:
        z *= 1+.05*math.sin(math.pi*pulse)**2
    return z, 12*(1-enter)**3, alpha


def _caption_sprites(t, width):
    out = []
    sc = width/540
    for c in CAPTIONS:
        if not c['start'] <= t < c['end']:
            continue
        for i, (y, size, spans, _d) in enumerate(c['lines']):
            tr = caption_transform(t, c, i)
            if tr is None:
                continue
            z, dy, alpha = tr
            src = text_sprite(tuple(spans), round(size*sc), True)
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
    shade = .02+.08*((xx/w-.5)/.5)**2+.05*np.maximum(0, (yy/h-.8)/.2)+.12*np.maximum(0, (.24-yy/h)/.24)
    grain = np.random.default_rng(731).normal(0, .9, (h, w, 1)).astype(np.float32)
    return shade.astype(np.float32)[:, :, None], grain


def finish(im):
    a = np.asarray(im).astype(np.float32)
    h, w = a.shape[:2]
    shade, grain = finish_maps(w, h)
    a = (a+grain)*(1-shade)+np.array([10, 8, 8], np.float32)*shade
    return Image.fromarray(np.clip(a, 0, 255).astype('uint8'))


def frame(t, width=1080, ss=1):
    im = finish(draw_scene(width, round(width*16/9), t, ss))
    draw_captions(im, t)
    return im


def frame_ss(t, width=1080, ss=2):
    return frame(t, width, ss)
