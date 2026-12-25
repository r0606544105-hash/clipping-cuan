"""Frame compositor for "They Won't Wait" (headphones-on): camera, park, light, actor, dog, captions."""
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

np.seterr(over='ignore')
CORE = '#f7f7f4'
GOLDC = '#ffc94a'
ICE, HOT, LEAFC, PINK, BLUE = '#8fdcff', '#ffb98a', '#ffd98a', '#ff9ccb', '#9ec9ff'
HAIR = '#2d3754'

# ------------------------------------------------------------------ cameras (zoom, centre x, centre y)
C1A, C1B = (2.18, 316, 662), (2.12, 322, 660)
C2A, C2B = (1.90, 346, 642), (1.94, 346, 643)
C3A, C3B = (2.06, 322, 646), (2.12, 320, 649)
C4A, C4B = (1.84, 354, 638), (1.88, 354, 640)
L0C, L1C = (1.82, 354, 642), (1.86, 354, 644)
LKN, LPET, LSQ = (2.10, 368, 680), (2.40, 384, 706), (2.44, 386, 706)
LUP, LTHR, LCAT = (1.94, 366, 650), (1.72, 408, 632), (1.50, 460, 610)
LBK, LEND = (1.90, 352, 601), (1.96, 350, 607)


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
    nm, a = S.seg_name(t), S.seg_start(t); T = S
    if nm == 'y1':
        c = lc(C1A, C1B, smooth((t-.7)/1.6))
    elif nm != 'last':
        A_, B_ = dict(y2=(C2A, C2B), y3=(C3A, C3B), y4=(C4A, C4B))[nm]; c = lc(A_, B_, smooth((t-a)/1.7))
    else:
        c = track(t, [(a, L0C), (T.OFFH[0], L1C), (T.LOOK[1]+.1, L1C), (T.KNEEL[1]+.1, LKN), (T.PET[0]+.1, LKN), (T.SAG+.1, LPET), (T.SQ1, LPET), (T.WAKE, LSQ), (T.STANDUP[0]-.02, LSQ), (T.STANDUP[1]+.05, LUP), (T.TEASE, LUP),
                      (T.THROW+.12, LTHR), (T.BOUNCE+.05, LCAT), (17.5, LCAT), (18.45, LBK), (20., LEND)])
    return c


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
    p.poly(pts, HAIR); p.line(pts[:n+1], '#8b97dd', 1.7)


def draw_him(p, s, t):
    """far arm and phone, body, headphones, near arm"""
    far_front = S.seg_name(t) == 'last' and S.KNEEL[0] < t < S.STANDUP[0]
    if not far_front:
        W.draw_phone(p, t, s)
    draw_far(p, s)
    draw_actor(p, s)
    W.draw_shin_ivy(p, t, s)
    W.draw_phones(p, t, s)
    W.draw_on_head(p, t, s)


def draw_near_arm(p, s, t):
    b = S.ball(t)
    if b[4] == 'him':
        W.draw_ball(p, t, b)
    limb(p, [s['shoulder'], s['elbow'], s['hand']], [8.2, 7.9, 7.0], CORE)
    x, y = s['hand']; r = 7.
    p.ellipse((x-r-1, y-r-1, x+r+1, y+r+1), '#8d7f9a'); p.ellipse((x-r, y-r, x+r, y+r), CORE)
    limb(p, [S_mid(s['elbow'], s['hand']), s['hand']], [7.4, 7.0], CORE)


def S_mid(a, b):
    return (mix(a[0], b[0], .5), mix(a[1], b[1], .5))


def draw_dog_ball(p, t):
    b = S.ball(t)
    if b[4] is None:
        W.draw_ball(p, t, b)
    W.draw_dog(p, t, ball=b if b[4] == 'dog' else None)


# ------------------------------------------------------------------ light
SETL = dict(y1=(1., 1., 1.), y2=(1.02, 1.01, .97), y3=(1.0, .94, .90), y4=(.94, .97, 1.04))
ACTL = dict(y1=(1., 1., .99), y2=(1., 1., .97), y3=(1.02, .97, .90), y4=(.92, .96, 1.05))
GREYS, GOLDS, GREYA, GOLDA = (.90, .92, 1.0), (1.05, .98, .90), (.88, .90, 1.0), (1.04, .98, .88)


def tint(t, who):
    nm = S.seg_name(t)
    if nm != 'last':
        return dict(set=SETL, act=ACTL)[who][nm]
    return lc(*dict(set=(GREYS, GOLDS), act=(GREYA, GOLDA))[who], S.sun(t))


@lru_cache(maxsize=8)
def _world(z, cx, cy, lw=135, lh=240):
    xs = ((np.arange(lw)+.5)/lw*540-270)/z+cx; ys = ((np.arange(lh)+.5)/lh*960-480)/z+cy
    return [q.astype(np.float32) for q in np.meshgrid(xs, ys)]


def light_maps(t, w, h):
    """shade of the tree with moving flecks of sun on the ground; the subject stays clear"""
    xx, yy = _world(*camera(t)); nm = S.seg_name(t)
    top = np.clip((560-yy)/120, 0, 1)*.26
    k = dict(y1=.20, y2=.26, y3=.14, y4=0.).get(nm, .22*S.sun(t))
    fl = np.sin(xx*.11+1.2*math.sin(t*.9))*np.sin(xx*.047-yy*.21+.8*math.sin(t*.7+1))*np.clip((yy-786)/20, 0, 1)
    ground = 1-.16*np.exp(-((xx-300)/150)**2)*np.clip((yy-790)/20, 0, 1)
    base = ((1-top)*ground+k*np.clip(fl-.15, 0, 1))[..., None]*np.array(tint(t, 'set'), np.float32)
    ac = (1.-.12*np.clip((yy-700)/140, 0, 1))[..., None]*np.array(tint(t, 'act'), np.float32)

    def up(x):
        return np.stack([np.asarray(Image.fromarray(x[..., c].astype(np.float32)).resize((w, h), Image.Resampling.BILINEAR)) for c in range(3)], -1)
    return up(np.minimum(base, 1.25)), up(np.minimum(ac, 1.03))


def _down(layer, ss):
    return layer if ss == 1 else layer.convert('RGBa').reduce(ss).convert('RGBA')


def shadow(p, x, w, k=.30):
    p.ellipse((x-w, S.SOLE-2.5, x+w, S.SOLE+5), '#20203a', a=k)


def draw_scene(w, h, t, ss=1):
    im = Image.new('RGB', (w*ss, h*ss), '#33405e')
    p = painter(im, t); s = S.him(t); d = S.dog(t); b = S.ball(t); z = S.look(t)[0]
    W.draw_park(p, t); W.draw_trunk(p, t); W.draw_canopy(p, t)
    shadow(p, 264, 48, .26)
    for x, y in (s['foot'], s['farfoot']):
        shadow(p, x+4, 18, .30*clamp(1-(S.ANKLE-y)/40))
    shadow(p, d['x']+d['f']*4*z, 46*z*(1-.004*d['lift']), .32*clamp(1-d['lift']/75))
    if b[4] is None:
        shadow(p, b[0], 11, .34*clamp(1-(S.GROUND_B-b[1])/130))
    W.draw_falling(p, t, False)
    W.draw_bench(p, t)
    im = im.reduce(ss) if ss > 1 else im
    setl, act = light_maps(t, w, h)
    im = Image.fromarray(np.clip(np.asarray(im, np.float32)*setl, 0, 255).astype('uint8'))
    _over(im, t, w, h, ss, lambda p, t: W.draw_sound(p, t, s))
    _lit(im, t, w, h, ss, act, lambda p, t: draw_him(p, s, t), True)
    late = S.seg_name(t) == 'last' and t > S.KNEEL[1]-.2   # his hand goes over the dog; on the bench the dog is in front of his legs
    if not late:
        _lit(im, t, w, h, ss, act, lambda p, t: draw_near_arm(p, s, t), False)
    _lit(im, t, w, h, ss, act, draw_dog_ball, True)
    if late:
        _lit(im, t, w, h, ss, act, lambda p, t: draw_near_arm(p, s, t), False)
    _over(im, t, w, h, ss, lambda p, t: (W.draw_marks(p, t), W.draw_falling(p, t, True)))
    return im


def _lit(im, t, w, h, ss, light, fn, shadow):
    layer = Image.new('RGBA', (w*ss, h*ss))
    fn(painter(layer, t), t)
    layer = _down(layer, ss); box = layer.getbbox()
    if not box:
        return
    z = camera(t)[0]; pad = round(w/540*20*z)
    bx = (max(0, box[0]-pad), max(0, box[1]-pad), min(w, box[2]+pad), min(h, box[3]+pad))
    cm = layer.getchannel('A').crop(bx)
    r, g = (4.5, .40) if shadow else (2.2, .30)
    im.paste((24, 24, 52), bx[:2], cm.filter(ImageFilter.GaussianBlur(w/540*r*z)).point(lambda v: round(v*g)))
    rgbm = np.asarray(layer.convert('RGB').crop(bx), np.float32)*light[bx[1]:bx[3], bx[0]:bx[2]]
    im.paste(Image.fromarray(np.clip(rgbm, 0, 255).astype('uint8')), bx[:2], cm)


def _over(im, t, w, h, ss, fn):
    fx = Image.new('RGBA', (w*ss, h*ss))
    fn(painter(fx, t), t)
    if fx.getbbox():
        fx = _down(fx, ss)
        im.paste(fx, (0, 0), fx)


# ------------------------------------------------------------------ captions
# each line: (y px in the 1080x1920 frame, size, spans, delay s)
def _two(a, b, l1, c1, l2, c2, d=.22, s1=58, s2=50):
    return dict(start=a, end=b, hit=a+d+.35, lines=[(332, s1, [(l1, c1)], 0.), (450, s2, [(l2, c2)], d)])


CAPTIONS = [
    dict(start=.10, end=1.50, hit=.45, lines=[(346, 56, [('Play with me?', GOLDC)], 0.)]),
    dict(start=1.66, end=3.70, hit=2.1, lines=[(346, 52, [('After this song.', WHITE)], 0.)]),
    _two(3.88, 5.32, 'Later.', WHITE, 'Year 2', GOLDC, .20, 60, 52),
    _two(5.48, 6.92, 'One more song.', WHITE, 'Year 5', GOLDC, .20, 52, 52),
    _two(7.08, 8.62, 'Not now.', WHITE, 'Year 9', GOLDC, .20, 60, 52),
    dict(start=8.78, end=10.60, hit=9.2, lines=[(350, 66, [('Year 12.', GOLDC)], 0.)]),
    dict(start=11.66, end=13.10, hit=12.0, lines=[(350, 58, [('Hey, buddy...', WHITE)], 0.)]),
    dict(start=17.00, end=20.3, hit=18.2, lines=[(346, 62, [("They won't", WHITE)], 0.), (460, 62, [('wait forever.', GOLDC)], .70)]),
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
