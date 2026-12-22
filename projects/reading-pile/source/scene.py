"""Frame compositor for "One Page" (reading-pile): camera, set, light, actor, held book, captions, counter."""
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'common'))

from drawing import Painter, text_sprite, clamp, ease, mix, rgb, WHITE, font
from poses import limb
import world as W
import story as S
from rig import smooth

CORE = '#f7f7f4'
GOLDC = '#ffc94a'
REDC = '#ff8a6a'
HAIR = '#2d3754'

# ------------------------------------------------------------------ cameras (zoom, centre x, centre y)
HOOK = (2.62, 268, 578)
C1A = (2.12, 262, 590)
C1B = (1.98, 256, 616)
MCAM = {'m0': ((1.98, 262, 614), (2.06, 264, 612)), 'm1': ((1.88, 262, 619), (1.95, 264, 616)),
        'm2': ((1.72, 262, 594), (1.75, 264, 592)), 'm3': ((1.56, 262, 562), (1.60, 264, 560))}
D0 = (1.72, 252, 628)
D1 = (2.10, 236, 628)
DPULL = (2.24, 242, 636)
DREAD = (2.04, 228, 640)
DEND = (2.22, 230, 640)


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
        c = track(t, [(0., HOOK), (1.2, lc(HOOK, C1A, .08)), (2.05, C1A), (3.12, C1A), (3.6, C1B), (4.4, lc(C1B, C1A, .15))])
    elif nm == 'dark':
        c = track(t, [(10.2, D0), (10.75, lc(D0, D1, .15)), (11.4, D1), (12.6, lc(D1, DPULL, .2)), (13.2, DPULL), (13.5, DPULL), (14.05, DREAD),
                      (15.9, lc(DREAD, DEND, .2)), (20., DEND)])
    else:
        b = S.segment(t)[1]
        c = lc(*MCAM[nm], (t-a)/(b-a))
    # a small finite jolt on the heaviest contacts
    dy = 0.
    for te, amp in ((S.THUD, 2.2), (S.SHOVES[1], 2.6), (S.SIT[1], 2.4)):
        u = t-te
        if 0 <= u < .4 and te >= a:
            dy += amp*math.sin(u*50)*math.exp(-u*11)
    return c[0], c[1], c[2]+dy


def painter(im, t):
    z, cx, cy = camera(t)
    sc = im.width/540
    return Painter(im, z, (270-cx*z, im.height/sc/2-cy*z))


# ------------------------------------------------------------------ actor
def draw_actor(p, s):
    limb(p, [s['farshoulder'], s['farelbow'], s['farhand']], [7.45, 7.45, 6.6], CORE)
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
    limb(p, [s['shoulder'], s['elbow'], s['hand']], [8.2, 7.9, 7.0], CORE)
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


def draw_fg(p, s, t):
    draw_actor(p, s)
    b = S.book(t)
    if b:
        W.draw_book(p, b, t)
        turning = b['open'] >= .999 and any(a-.26 <= t < c+.24 for a, c in (S.TURN1, S.TURN2))
        if turning:                                          # the arm that turns the page passes over the book
            limb(p, [s['elbow'], s['hand']], [7.9, 7.0], CORE)
        for (x, y), r in ((s['farhand'], 6.6), (s['hand'], 7.0)):
            p.ellipse((x-r-.9, y-r-.9, x+r+.9, y+r+.9), '#a79fa4')
            p.ellipse((x-r, y-r, x+r, y+r), CORE)
    if S.seg_name(t) == 'dark':
        W.draw_chair_front(p, t)


# ------------------------------------------------------------------ light
def light_maps(t, w, h):
    """(set light, actor light, additive glow) as float arrays at w x h."""
    lw, lh = 270, 480
    m = Image.new('RGB', (lw, lh), '#000000')
    W.light_mask(painter(m, t), t)
    z = camera(t)[0]
    sharp = m.getchannel('R')
    soft = sharp.filter(ImageFilter.GaussianBlur(16*z))
    near = sharp.filter(ImageFilter.GaussianBlur(3.2*z))
    amb = np.array(W.ambient(t), np.float32)
    a = np.asarray(sharp, np.float32)/255; s = np.asarray(soft, np.float32)/255; n = np.asarray(near, np.float32)/255
    beam = np.zeros((lh, lw), np.float32); tight = beam
    k = S.beam(t)
    if k > 0:
        bm = Image.new('RGB', (lw, lh), '#000000')
        painter(bm, t).poly(W.beam_poly(t), '#ffffff')
        beam = np.asarray(bm.getchannel('R').filter(ImageFilter.GaussianBlur(4*z)), np.float32)/255*k
        fy = painter(m, t).p((0, 770))[1]; gy = painter(m, t).p((0, 850))[1]
        beam = beam*np.clip(1-.8*(np.arange(lh)[:, None]-fy)/(gy-fy), .2, 1)
        # the book on his lap throws the light back up on his face
        yy, xx = np.mgrid[:lh, :lw]
        px = painter(m, t).p((226, 655))
        rad = 74*z/2
        beam = np.maximum(beam, .72*k*np.exp(-((xx-px[0])**2+(yy-px[1])**2)/(2*(rad*.62)**2)))
    warm = np.array([1.12, .98, .74], np.float32)
    sun = np.clip(.75*s+.35*n, 0, 1)[..., None]
    setl = amb+(1.08-amb)*np.maximum(a[..., None], sun*(1-.35*a[..., None]))
    setl = setl+(warm-setl)*np.clip(beam*.95, 0, 1)[..., None]
    act = mix(amb, np.array([1, 1, 1], np.float32), .36)
    if S.seg_name(t) == 'dark' or S.light_out(t) > 0:
        act = act+np.array([-.02, .0, .05], np.float32)
    act = act+(1.0-act)*sun*.6
    act = act+(np.array([1.02, .97, .84], np.float32)-act)*np.clip(beam*1.1, 0, 1)[..., None]
    add = beam[..., None]*np.array([64, 46, 14], np.float32)

    def up(x):
        chans = [np.asarray(Image.fromarray(x[..., c].astype(np.float32)).resize((w, h), Image.Resampling.BILINEAR)) for c in range(3)]
        return np.stack(chans, -1)
    return up(setl.astype(np.float32)), up(act.astype(np.float32)), up(add) if k > 0 else None


def _down(layer, ss):
    return layer if ss == 1 else layer.convert('RGBa').reduce(ss).convert('RGBA')


def draw_scene(w, h, t, ss=1):
    """Shapes are drawn at ss x and reduced; light is applied at the output size."""
    nm = S.seg_name(t)
    im = Image.new('RGB', (w*ss, h*ss), '#08090d')
    p = painter(im, t)
    W.draw_room(p, t)
    W.draw_outside(p, t)
    W.draw_window_frame(p)
    W.draw_bench(p)
    W.draw_wall(p, t)
    W.draw_left_stack(p, t)
    W.draw_chair_back(p, t)
    if nm != 'dark':
        W.draw_chair_front(p, t)
    if nm == 'm3':
        W.draw_stool(p)
    s = S.him_state(t)
    # soft contact shadows
    fy = S.STOOL[2] if nm == 'm3' else S.SOLE
    for k in ('foot', 'farfoot'):
        x = s[k][0]+4
        p.ellipse((x-17, fy-1.5, x+17, fy+4), '#2a1a1a', a=.28)
    im = im.reduce(ss) if ss > 1 else im
    setl, act, add = light_maps(t, w, h)
    bg = np.asarray(im, np.float32)*setl
    im = Image.fromarray(np.clip(bg, 0, 255).astype('uint8'))
    W.draw_leak(painter(im, t), t)
    layer = Image.new('RGBA', (w*ss, h*ss))
    draw_fg(painter(layer, t), s, t)
    layer = _down(layer, ss)
    box = layer.getbbox()
    mask = layer.getchannel('A')
    pad = round(w/540*20*p.zoom)
    bx = (max(0, box[0]-pad), max(0, box[1]-pad), min(w, box[2]+pad), min(h, box[3]+pad))
    cm = mask.crop(bx)
    sh = cm.filter(ImageFilter.GaussianBlur(w/540*5*p.zoom)).point(lambda v: round(v*.34))
    im.paste((22, 20, 38), bx[:2], sh)                    # separates the white figure from bright books and window
    rgbm = np.asarray(layer.convert('RGB').crop(bx), np.float32)*act[bx[1]:bx[3], bx[0]:bx[2]]
    im.paste(Image.fromarray(np.clip(rgbm, 0, 255).astype('uint8')), bx[:2], cm)
    if add is not None:
        im = Image.fromarray(np.clip(np.asarray(im, np.float32)+add, 0, 255).astype('uint8'))
    fx = Image.new('RGBA', (w*ss, h*ss))
    p = painter(fx, t)
    W.draw_motes(p, t); W.draw_blow(p, t); W.draw_puffs(p, t)
    if fx.getbbox():
        fx = _down(fx, ss)
        im.paste(fx, (0, 0), fx)
    return im


# ------------------------------------------------------------------ captions
# each line: (y px in the 1080x1920 frame, size, spans, delay s)
CAPTIONS = [
    dict(start=.42, end=3.22, hit=S.THUD+.12, lines=[(322, 54, [("I'll read it", WHITE)], 0.), (430, 56, [('this weekend.', GOLDC)], S.THUD-.42)]),
    dict(start=10.95, end=12.80, hit=12.0, lines=[(322, 50, [('So many books.', WHITE)], 0.), (430, 56, [('Zero stories.', REDC)], .62)]),
    dict(start=17.10, end=20.30, hit=17.75, lines=[(330, 62, [('One page', GOLDC)], 0.), (436, 54, [('is a start.', WHITE)], .38)]),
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


# ------------------------------------------------------------------ counter card (BOOKS / PAGES READ)
CARD_BOX = (104, 264, 976, 424)            # px in the 1080 frame


def last_change(t):
    """(book count change time, pages change time)"""
    cand = [S.CARD1[0]+.22]+list(S.PLACE.values())
    return max([c for c in cand if c <= t], default=-9), S.TURN1[1]


def draw_card(im, t):
    for a, b in (S.CARD1, S.CARD2):
        if a <= t < b:
            break
    else:
        return
    q = ease((t-a)/.16)*(1-ease((t-(b-.14))/.14))
    z = mix(.9, 1, 1-(1-clamp((t-a)/.18))**3)
    k = im.width/1080
    x0, y0, x1, y1 = CARD_BOX
    ov = Image.new('RGBA', (round((x1-x0)*k), round((y1-y0)*k)))
    p = Painter(ov); p.scale = k                          # px of the 1080 frame
    w, h = x1-x0, y1-y0
    m = 400
    p.rect((0, 0, m-10, h-1), '#181a2c', radius=30, a=.90); p.rect((m+10, 0, w-1, h-1), '#181a2c', radius=30, a=.90)
    n, pg = str(S.book_count(t)), str(S.pages_read(t))
    c0, c1 = last_change(t)

    def pop(c):
        u = (t-c)/.30
        return 1+.26*math.sin(math.pi*clamp(u))**2 if 0 <= u < 1 else 1.

    def txt(x, y, s, size, col, zz=1.):
        f = W._text(s, round(size*k*zz), rgb(col))
        ov.alpha_composite(f, (round(x*k-f.width/2), round(y*k-f.height/2)))
    for j, (c, dw) in enumerate((('#4b5fa8', 0), ('#d98a35', 10), ('#2f7f86', -6))):       # book icon
        p.rect((34+dw/2, 104-j*30, 118-dw/2, 130-j*30), c, radius=6); p.rect((44+dw/2, 113-j*30, 108-dw/2, 118-j*30), '#fff4d8')
    txt(262, 38, 'BOOKS', 38, '#c9cfe6'); txt(262, 103, n, 92, '#ffffff', pop(c0))
    txt(m+168, 58, 'PAGES', 42, '#c9cfe6'); txt(m+168, 108, 'READ', 42, '#c9cfe6')
    txt(m+372, 82, pg, 124, GOLDC if pg != '0' else REDC, pop(c1))
    if z < .999:
        nw, nh = round(ov.width*z), round(ov.height*z)
        ov = ov.resize((nw, nh), Image.Resampling.LANCZOS)
    if q < .999:
        ov.putalpha(ov.getchannel('A').point(lambda v: round(v*q)))
    im.paste(ov, (round((x0+x1)/2*k-ov.width/2), round((y0+y1)/2*k-ov.height/2)), ov)


# ------------------------------------------------------------------ finish
@lru_cache(maxsize=2)
def finish_maps(w, h):
    yy, xx = np.mgrid[:h, :w]
    shade = .02+.09*((xx/w-.5)/.5)**2+.05*np.maximum(0, (yy/h-.8)/.2)+.10*np.maximum(0, (.24-yy/h)/.24)
    grain = np.random.default_rng(731).normal(0, .9, (h, w, 1)).astype(np.float32)
    return shade.astype(np.float32)[:, :, None], grain


def finish(im):
    a = np.asarray(im).astype(np.float32)
    h, w = a.shape[:2]
    shade, grain = finish_maps(w, h)
    a = (a+grain)*(1-shade)+np.array([10, 8, 8], np.float32)*shade
    return Image.fromarray(np.clip(a, 0, 255).astype('uint8'))


def frame(t, width=1080):
    im = finish(draw_scene(width, round(width*16/9), t))
    draw_card(im, t)
    draw_captions(im, t)
    return im


def frame_ss(t, width=1080, ss=2):
    """Set and actor drawn at ss x, downsampled; captions and card drawn crisp at the output size."""
    im = draw_scene(width, round(width*16/9), t, ss)
    im = finish(im)
    draw_card(im, t)
    draw_captions(im, t)
    return im
