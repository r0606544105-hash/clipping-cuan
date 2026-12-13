"""Frame compositor: camera, set, actor, props, captions and finish."""
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'common'))

from drawing import Painter, text_sprite, clamp, ease, mix, color, rgb, WHITE
from poses import limb, point
import world as W
import story as S
from rig import smooth

CORE = '#f7f7f4'
CYAN = '#8ff0ff'
CORAL = '#ff9c8c'
GOLD = '#ffc24a'


# ------------------------------------------------------------------ camera
WIDE = (.95, 325, 492)


def lerp_cam(a, b, q):
    return tuple(mix(x, y, q) for x, y in zip(a, b))


def camera(t):
    if t < 1.15:
        return lerp_cam((2.35, 584, 708), WIDE, ease((t-.12)/1.0))
    if t < 8.0:
        return WIDE
    if t < 13.6:
        return lerp_cam(WIDE, (1.02, 336, 530), smooth((t-8.0)/5.0))
    if t < 15.85:
        return lerp_cam((1.02, 336, 530), WIDE, ease((t-13.6)/.8))
    if t < 17.0:
        return lerp_cam((2.2, 585, 640), (2.3, 588, 646), ease((t-15.85)/1.15))
    if t < 18.28:
        return lerp_cam((2.3, 588, 646), (1.55, 505, 664), ease((t-17.76)/.5))
    if t < 18.85:
        return lerp_cam((3.0, 492, 704), (3.15, 494, 704), ease((t-18.28)/.57))
    return lerp_cam(WIDE, (.97, 330, 500), ease((t-18.85)/1.15))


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
    young = '#2d3754'
    old = '#d9dde4'
    c = color(young, old, smooth((a-.15)/.7))
    back = up - f*math.radians(80)
    front = up + f*math.radians(32*(1-.45*a))      # hairline recedes with age
    pts = []
    n = 18
    for k in range(n+1):
        th = mix(back, front, k/n)
        pts.append((hx+math.cos(th)*(r+1.2), hy+math.sin(th)*(r+1.2)))
    # inner hairline back to start, slightly inside the skull outline
    for k in range(n, -1, -1):
        th = mix(back, front, k/n)
        q = math.sin(math.pi*k/n)
        rr = r - mix(9, 6, a)*q - .5
        pts.append((hx+math.cos(th)*rr, hy+math.sin(th)*rr))
    p.poly(pts, c)
    if a > .3:
        # thin, wispy strands read as white hair against the white head
        edge = color('#8b95a6', '#7b8596', 0)
        for k in range(3):
            th = mix(back, front, .25+.25*k)
            x0, y0 = hx+math.cos(th)*(r-2), hy+math.sin(th)*(r-2)
            x1, y1 = hx+math.cos(th)*(r+6), hy+math.sin(th)*(r+6)
            p.line([(x0, y0), (x1+2*f, y1-1)], old, 1.6, a=clamp((a-.3)/.4))
        p.line(pts[:n+1], edge, 1.1, a=.8*clamp((a-.25)/.4))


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


# ------------------------------------------------------------------ props
def draw_phone(p, t, mode, xy, ang, screen, s=None):
    if mode in ('pocket', 'none') or xy is None:
        return
    x, y = xy
    if mode == 'hand':
        f = s['facing']
        x, y = x + 4*f, y - 9
    a = math.radians(ang)
    def tr(dx, dy):
        return x+dx*math.cos(a)-dy*math.sin(a), y+dx*math.sin(a)+dy*math.cos(a)
    w, h = (7, 12)
    p.poly([tr(-w, -h), tr(w, -h), tr(w, h), tr(-w, h)], '#0a0d14')
    if screen > 0:
        p.poly([tr(-w+1.5, -h+1.5), tr(w-1.5, -h+1.5), tr(w-1.5, h-1.5), tr(-w+1.5, h-1.5)], '#9ff3ff', a=.95*screen)
        # scrolling feed: bars move up
        for k in range(4):
            yy = -h+3 + ((k*6 - t*30) % 20)
            p.poly([tr(-w+3, yy), tr(w-3, yy), tr(w-3, yy+2), tr(-w+3, yy+2)], '#3aa7c4', a=.8*screen)
        p.glow(x, y, 46, '#7fe8ff', .55*screen)
    else:
        p.poly([tr(-w+1.5, -h+1.5), tr(w-1.5, -h+1.5), tr(w-1.5, h-1.5), tr(-w+1.5, h-1.5)], '#141a26')


def buzz_marks(p, t, s):
    for start in S.PHONE_BUZZ:
        age = t-start
        if 0 <= age < .26:
            hx, hy = s['hip']; f = s['facing']
            x, y = hx+14*f, hy+8
            j = 1.6*math.sin(age*120)
            a = 1-age/.26
            for k in (1, 2):
                r = 9+k*6
                p.line([(x+j+r*.5*f, y-r*.6), (x+j+r*.75*f, y), (x+j+r*.5*f, y+r*.6)], CYAN, 1.8, a=a)
                p.line([(x+j-r*.5*f, y-r*.6), (x+j-r*.75*f, y), (x+j-r*.5*f, y+r*.6)], CYAN, 1.8, a=a*.7)
            p.glow(x, y, 26, '#7fe8ff', .5*a)


def draw_cane(p, t, s):
    seg, a = S.cane(t, s)
    if not seg or a <= 0:
        return
    tip, top = seg
    c = '#6a5242' if W.warmth(t) < .5 else '#8a5a36'
    c = color(color('#4c4458', '#6a5242', W.daylight(t)), '#9a6238', W.warmth(t))
    p.line([tip, top], c, 4.2, a=a, caps=True)
    # crook handle
    dx, dy = top[0]-tip[0], top[1]-tip[1]
    d = math.hypot(dx, dy) or 1
    ux, uy = dx/d, dy/d
    f = s['facing'] if t < 17.58 else -1
    hx, hy = top[0]+ux*4, top[1]+uy*4
    pts = [(hx, hy), (hx+5*f, hy-6), (hx+12*f, hy-5), (hx+14*f, hy+2)]
    p.line(pts, c, 4.2, a=a, caps=True)


DUST_RNG = np.random.default_rng(4)
DUST = [(DUST_RNG.uniform(-36, 36), DUST_RNG.uniform(-180, 30), DUST_RNG.uniform(.6, 1.6),
         DUST_RNG.uniform(-.6, .9), DUST_RNG.uniform(1, 2.6), DUST_RNG.uniform(0, .25)) for _ in range(140)]


def dust_level(t):
    return smooth((t-8.7)/4.0)*(1-.86*smooth((t-S.BLOW-.02)/.32))


def cobweb_level(t):
    return smooth((t-10.2)/1.8)*(1-smooth((t-S.BLOW)/.28))


def dust_burst(p, t):
    age = t-S.BLOW
    if not 0 <= age < 1.6:
        return
    o, ang = S.G_REST
    tr = W.guitar_points(o, ang)
    warm = W.warmth(t)
    for lx, ly, spd, vy, r, delay in DUST:
        u = age-delay
        if u <= 0:
            continue
        x0, y0 = tr(lx*.9, ly)
        k = 1-math.exp(-u*2.4)
        x = x0 + spd*70*k + 8*math.sin(u*3+lx)
        y = y0 + vy*-46*k - 20*k + 14*u*u
        a = clamp(1-u/1.35)*.8
        c = color('#c9d2dc', '#ffe3a8', warm)
        p.ellipse((x-r, y-r, x+r, y+r), c, a=a)
    # the breath itself: a soft puff from his head toward the guitar
    if age < .5:
        p.glow(tr(0, -60)[0]-20, tr(0, -60)[1], 50, '#dfe8f0', .35*(1-age/.5))


def motes(p, t):
    c = color('#9fe8ff', '#ffd98a', W.warmth(t))
    for k in range(26):
        x = 120 + (k*37.7 + 6*math.sin(t*.7+k)) % 360
        y = 360 + (k*53.3 - t*9*(1+k % 3)) % 470
        # only inside the beam band
        a = .22 + .2*W.warmth(t)
        p.ellipse((x-1.1, y-1.1, x+1.1, y+1.1), c, a=a*(.5+.5*math.sin(t*2+k)))


# ------------------------------------------------------------------ captions
CAPTIONS = [
    dict(start=2.40, end=3.00, alpha=1.0, lines=[(150, 74, [('Tomorrow.', CYAN)])]),
    dict(start=3.95, end=5.02, alpha=.92, lines=[(150, 62, [('Tomorrow.', CYAN)])]),
    dict(start=5.88, end=6.58, alpha=.76, lines=[(150, 52, [('Tomorrow…', CYAN)])]),
    dict(start=7.05, end=7.97, alpha=.56, lines=[(150, 42, [('Tomorrow……', CYAN)])]),
    dict(start=15.95, end=17.06, alpha=1.0, hit=16.25,
         lines=[(124, 50, [('Tomorrow', WHITE)]), (188, 66, [('never came.', CORAL)])]),
    dict(start=18.88, end=20.20, alpha=1.0, hit=19.08,
         lines=[(122, 54, [('Start', WHITE)]), (192, 82, [('today.', GOLD)])]),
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


YEARS = [(8.05, '2026'), (9.65, '2035'), (11.30, '2050')]


def draw_year_card(im, t):
    if not 8.05 <= t < 13.05:
        return
    p = Painter(im)
    vis = ease((t-8.05)/.25)*(1-ease((t-12.85)/.2))
    box = (160, 58, 380, 176)
    p.rect(box, '#0b1222', radius=18, a=.62*vis)
    prog = clamp((t-8.05)/4.8)
    p.line([(182, 164), (358, 164)], CYAN, 2, a=.30*vis)
    p.line([(182, 164), (182+176*prog, 164)], CYAN, 3, a=.9*vis)
    cur = [y for y in YEARS if t >= y[0]][-1]
    idx = YEARS.index(cur)
    age = t-cur[0]
    layer = Image.new('RGBA', im.size)
    shown = []
    if idx and age < .13:
        q = clamp(age/.13)
        shown.append((YEARS[idx-1][1], idx-1, -30*ease(q), 1-ease(q), 1))
    if not idx or age >= .10:
        q = clamp((age-.10)/.22) if idx else 1
        z = 1+.10*math.sin(math.pi*clamp((age-.10)/.30)) if idx else 1
        shown.append((cur[1], idx, 30*(1-ease(q)), ease(q), z))
    for label, k, dy, a, z in shown:
        col = WHITE if k == 0 else (CYAN if k == 1 else '#ffd2c8')
        src = text_sprite(((label, col),), round(84*p.scale*z), True)
        a *= vis
        if a < .999:
            src = src.copy(); src.putalpha(src.getchannel('A').point(lambda v: round(v*a)))
        x, y = p.p((270, 112+dy))
        layer.paste(src, (round(x-src.width/2), round(y-src.height/2)), src)
    x0, y0 = p.p(box[:2]); x1, y1 = p.p(box[2:])
    clip = Image.new('L', im.size, 0)
    from PIL import ImageDraw
    ImageDraw.Draw(clip).rectangle((x0, y0+4, x1, y1-4), fill=255)
    from PIL import ImageChops
    layer.putalpha(ImageChops.multiply(layer.getchannel('A'), clip))
    im.paste(layer, (0, 0), layer)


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
    dim = .22*smooth((t-7.35)/.4)*(1-smooth((t-8.0)/.35)) + .10*smooth((t-13.0)/.15)*(1-smooth((t-14.2)/.6))
    a = (a+grain)*(1-shade)*(1-dim) + np.array([10, 16, 28], np.float32)*shade
    warm = W.warmth(t)
    if warm > 0:
        a = a*(1-.10*warm) + np.array([255, 196, 120], np.float32)*.10*warm
    return Image.fromarray(np.clip(a, 0, 255).astype('uint8'))


# ------------------------------------------------------------------ frame
def lying(t):
    return 4.70 < t < 5.05 or 6.60 <= t < 13.80


def frame(t, width=1080):
    h = round(width*16/9)
    im = Image.new('RGB', (width, h), '#0d1424')
    p = painter(im, t)
    s = S.state(t)
    W.draw_room(p, t)
    W.draw_window(p, t)
    W.draw_plant(p, t)
    W.draw_calendar(p, t)
    W.draw_clock(p, t)
    tv_on = 1 if S.TV_ON <= t < 6.60 else 0
    flick = .5+.5*math.sin(t*37)*math.sin(t*13)
    W.draw_tv(p, t, tv_on, flick)
    W.light_beam(p, t)
    motes(p, t)
    W.draw_bed(p, t)
    if not lying(t):
        W.draw_bed(p, t, front=True)
    W.draw_stool(p, t)
    g_o, g_a = S.guitar_transform(t)
    held = t >= 17.78
    dust = dust_level(t)
    if not held:
        tr = W.draw_guitar(p, t, g_o, g_a, dust)
        W.cobweb(p, t, cobweb_level(t), tr)
    mode, pxy, pang, scr = S.phone(t, s)
    if mode == 'bed':
        draw_phone(p, t, mode, pxy, pang, scr)
    if t < 14.30 or t >= 17.58:
        draw_cane(p, t, s)
    # actor with a cool rim halo, warming at sunrise
    halo = color((175, 236, 255), (255, 226, 170), W.warmth(t))
    composite_actor(im, s, t, p, halo, .75)
    if lying(t):
        W.draw_bed(p, t, front=True)
        near_arm(p, s)
    if held:
        W.draw_guitar(p, t, g_o, g_a, dust, pluck=S.PLUCK)
        x, y = s['farhand']; p.ellipse((x-6.6, y-6.6, x+6.6, y+6.6), CORE)
        near_arm(p, s)
    if mode == 'hand':
        draw_phone(p, t, mode, pxy, pang, scr, s)
        if scr:
            hx, hy = s['head']
            p.glow(hx, hy, 60, '#7fe8ff', .22)
    if 14.30 <= t < 17.58:
        draw_cane(p, t, s)
        if True:
            x, y = s['hand']; p.ellipse((x-7, y-7, x+7, y+7), CORE)
    buzz_marks(p, t, s)
    dust_burst(p, t)
    if tv_on:
        p.glow(512, 560, 200, '#7fdcff', .16*(.7+.3*flick))
    # pluck: a small warm ring from the string, close-up only
    age = t-S.PLUCK
    if 0 <= age < .7:
        o, a = S.guitar_transform(t)
        x, y = W.guitar_points(o, a)(-2, -40)
        p.glow(x, y, 30+60*age, '#ffd98a', .6*(1-age/.7))
    im = finish(im, t)
    draw_year_card(im, t)
    draw_captions(im, t)
    return im
