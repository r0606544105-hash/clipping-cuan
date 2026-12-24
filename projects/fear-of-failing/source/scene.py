"""Frame compositor for "Fail Loudly" (fear-of-failing): camera, theatre, light, actor, curtain, captions."""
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
HOOK = (1.98, 308, 598)
C1B = (2.0, 300, 598)
N2A, N2B = (1.98, 306, 588), (1.98, 298, 592)
N3A, N3B = (2.02, 300, 596), (2.0, 298, 597)
N4A, N4B = (2.0, 302, 599), (2.02, 302, 600)
DARK0 = (1.90, 309, 597)
DWALK = (1.92, 328, 600)
DMIC = (2.02, 336, 604)
DSING = (2.10, 338, 608)
DHIDE = (2.16, 352, 616)
DKID = (2.16, 360, 622)
DTOSS = (1.94, 330, 608)
DSONG = (1.70, 340, 589)
DEND = (1.74, 340, 590)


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
    nm, a = S.seg_name(t), S.seg_start(t); u = (t-a)/1.5
    if nm == 'n1':
        c = track(t, [(0., HOOK), (1.2, HOOK), (1.9, (2.05, 304, 598)), (2.3, (2.05, 304, 598)), (3.0, C1B), (3.7, C1B)])
    elif nm in S.MONTAGE:
        c = lc(*{'n2': (N2A, N2B), 'n3': (N3A, N3B), 'n4': (N4A, N4B)}[nm], smooth(u))
    else:
        c = track(t, [(a, DARK0), (9.6, DARK0), (11.1, DWALK), (12.0, DMIC), (12.5, DSING), (13.05, DSING), (13.7, DHIDE), (14.2, DKID), (14.85, DKID), (15.4, DTOSS), (S.SONG-.1, DTOSS), (S.SONG+.45, DSONG), (20., DEND)])
    dx = dy = 0.
    for te, amp in ((S.TOUCH, 3.2), (S.CLUNK, 1.4), (S.EXIT_DOOR[1], 1.6), (S.SONG, 2.2)):
        v = t-te
        if 0 <= v < .5 and te >= a:
            dy += amp*math.sin(v*55)*math.exp(-v*9)
    return c[0], c[1]+dx, c[2]+dy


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


def draw_fg(p, s, a, t):
    k = S.sheet(t); nm = S.seg_name(t)
    if not k['held'] and t < S.SHEET_DOWN:
        W.draw_sheet(p, t, k)
    grip_far = nm == 'last' and S.GRAB[0] < t < S.BREATH2[0]+.1 or nm == 'n2' and t < S.TOUCH+.1
    if not grip_far:
        draw_far(p, s)
    draw_actor(p, s)
    W.draw_mic(p, t, a)
    if grip_far:                                          # that hand closes round the pole / meets the mic
        limb(p, [s['farshoulder'], s['farelbow'], s['farhand']], [7.45, 8.2, 7.4], '#8d7f9a')
        draw_far(p, s)
        limb(p, [s['neck'], s['shoulder'], s['hip']], [9.2, 11.0, 11.34], CORE, rounding=.18)
        x, y = s['head']; p.ellipse((x-35.2, y-35.2, x+35.2, y+35.2), CORE); hair(p, s)
    if k['held']:
        W.draw_sheet(p, t, k)
    limb(p, [s['shoulder'], s['elbow'], s['hand']], [8.2, 7.9, 7.0], CORE)
    x, y = s['hand']; r = 7.
    p.ellipse((x-r-1, y-r-1, x+r+1, y+r+1), '#8d7f9a'); p.ellipse((x-r, y-r, x+r, y+r), CORE)
    limb(p, [S_mid(s['elbow'], s['hand']), s['hand']], [7.4, 7.0], CORE)


def S_mid(a, b):
    return (mix(a[0], b[0], .5), mix(a[1], b[1], .5))


# ------------------------------------------------------------------ light
AMB = {'n1': (.74, .70, .88), 'n2': (.70, .67, .88), 'n3': (.62, .61, .86), 'n4': (.52, .53, .80)}
DARKA, LOUDA = (.36, .38, .66), (.86, .78, .88)
LAMP = (505., 300.)


def ambient(t):
    nm = S.seg_name(t)
    if nm != 'last':
        return AMB[nm]
    a = lc(DARKA, (.44, .44, .70), smooth((t-S.RISE[1])/.8))
    return lc(a, LOUDA, smooth((t-S.SONG)/.5))


@lru_cache(maxsize=8)
def _world(z, cx, cy, lw=135, lh=240):
    xs = ((np.arange(lw)+.5)/lw*540-270)/z+cx; ys = ((np.arange(lh)+.5)/lh*960-480)/z+cy
    return np.meshgrid(xs, ys)


def light_maps(t, w, h):
    """(house and stage, actor, curtain, beam) at w x h"""
    xx, yy = _world(*camera(t)); xx = xx.astype(np.float32); yy = yy.astype(np.float32)
    A = np.array(ambient(t), np.float32); sx, I = S.spot(t)
    pool = 1/(1+np.exp((np.sqrt(((xx-sx)/68)**2+((yy-832)/17)**2)-1)*7))
    q = np.clip((yy-LAMP[1])/(832-LAMP[1]), 0, 1.03)
    c = LAMP[0]+(sx-LAMP[0])*q; hw = 7+61*q
    beam = 1/(1+np.exp((np.abs(xx-c)/hw-1)*9))*(yy < 838)*(1-.35*q)
    foot = np.exp(-((yy-S.LIP)/34)**2)*np.mean([S.footlight(t, i) for i in range(12)])
    warm = np.array([1.12, 1.02, .80], np.float32); white = np.array([1.08, 1.03, .92], np.float32)
    loud = smooth((t-S.SONG)/.4) if S.seg_name(t) == 'last' else 0.
    setl = A*(1-.18*np.clip((yy-800)/80, 0, 1))[..., None]+(pool*I*.85)[..., None]*white+(foot*(.30-.17*loud))[..., None]*warm
    if S.seg_name(t) == 'last':                           # the kid is easy to find once they are up
        k = smooth((t-S.RISE[0])/.2)
        g = np.exp(-((xx-S.KID_X)/34)**2-((yy-738)/50)**2)*k
        setl = setl+g[..., None]*np.array([.50, .46, .30], np.float32)*(1-.85*loud)
        d = W.exit_light(t); g = np.exp(-((xx-411)/46)**2-((yy-590)/60)**2)*d
        setl = setl+g[..., None]*np.array([.55, .46, .28], np.float32)*(1-.9*loud)
    # him: cool outside the light, warm white inside it
    ins = 1/(1+np.exp((np.abs(xx-(sx-4*loud))/(76+24*loud)-1)*7))*min(I, 1.)
    cool = .36*A+np.array([.52, .54, .60], np.float32)
    act = cool+(np.array([1.02, 1.0, .95], np.float32)-cool)*ins[..., None]
    cur = np.ones_like(xx)[..., None]*(A*.95+np.array([.10, .06, .02], np.float32)*I)

    def up(x):
        return np.stack([np.asarray(Image.fromarray(x[..., c].astype(np.float32)).resize((w, h), Image.Resampling.BILINEAR)) for c in range(x.shape[-1])], -1)
    return up(np.minimum(setl, 1.22-.16*loud)), up(np.minimum(act, 1.03)), up(cur), up((beam*I)[..., None])


def _down(layer, ss):
    return layer if ss == 1 else layer.convert('RGBa').reduce(ss).convert('RGBA')


def draw_scene(w, h, t, ss=1):
    im = Image.new('RGB', (w*ss, h*ss), '#08090d')
    p = painter(im, t)
    W.draw_house(p, t)
    W.draw_stage(p, t)
    s, a = S.him(t)
    for x, y in (s['foot'], s['farfoot']):                # contact shadows
        k = .34*clamp(1-(S.ANKLE-y)/40)
        p.ellipse((x+4-17, S.SOLE-1.5, x+4+17, S.SOLE+4), '#1c1a2a', a=k)
    W.draw_falling_notes(p, t)
    k = S.sheet(t)
    if not k['held'] and t >= S.SHEET_DOWN:
        W.draw_sheet(p, t, k)
    im = im.reduce(ss) if ss > 1 else im
    setl, act, cur, beam = light_maps(t, w, h)
    arr = np.asarray(im, np.float32)*setl+beam*np.array([62, 54, 34], np.float32)
    im = Image.fromarray(np.clip(arr, 0, 255).astype('uint8'))
    _over(im, t, w, h, ss, lambda p, t: W.draw_voice(p, t, s, True))
    _lit(im, t, w, h, ss, act, lambda p, t: draw_fg(p, s, a, t), True)
    _lit(im, t, w, h, ss, cur, lambda p, t: (W.draw_curtain(p, t), W.draw_valance(p, t)), False)
    _lit(im, t, w, h, ss, act, lambda p, t: W.draw_grip(p, t, s), False)
    _over(im, t, w, h, ss, lambda p, t: (W.draw_marks(p, t), W.draw_voice(p, t, s)))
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
    r, g = (4.5, .42) if shadow else (3.5, .5)
    im.paste((16, 14, 38), bx[:2], cm.filter(ImageFilter.GaussianBlur(w/540*r*z)).point(lambda v: round(v*g)))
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
    dict(start=.10, end=1.16, hit=.45, lines=[(340, 72, [('My turn!', GOLDC)], 0.)]),
    _two(1.52, 3.60, 'What if I fail?', ICE, 'Next time.', WHITE, 1.28, 58, 54),
    _two(3.78, 5.14, "They'll laugh.", PINK, 'Night 12', WHITE),
    _two(5.28, 6.64, "I'll forget.", LEAFC, 'Night 31', WHITE),
    _two(6.78, 8.14, 'Not ready yet.', BLUE, 'Night 58', WHITE),
    _two(8.42, 10.60, 'Night 100.', WHITE, 'Nobody left.', BLUE, .62, 60, 54),
    dict(start=16.60, end=20.3, hit=17.75, lines=[(394, 76, [('Fail loudly,', GOLDC)], 0.), (524, 60, [('not silently.', WHITE)], .70)]),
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
