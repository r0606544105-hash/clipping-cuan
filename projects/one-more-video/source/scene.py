"""Frame compositor for "One More Video": camera, sets, actor, phone, captions, finish."""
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
CYAN = '#63e6ff'
CORAL = '#ff9c8c'
GOLD = '#ffc24a'

# ------------------------------------------------------------------ camera
HOOK = (2.30, 200, 646)
BEDMED = (1.85, 286, 650)
OFFICE = (1.62, 392, 642)
CONS = (1.95, 270, 628)
TWIST = (1.55, 498, 600)
END = (1.90, 540, 545)
DRAWER = (1.95, 505, 640)
WINDOW = (1.70, 530, 570)


def lerp_cam(a, b, q):
    return tuple(mix(x, y, q) for x, y in zip(a, b))


def shake(t, at, amp=4., dur=.28):
    u = t - at
    if 0 <= u < dur:
        k = amp*math.exp(-u*14)
        return (k*math.sin(u*90), k*math.cos(u*77))
    return (0., 0.)


def camera(t):
    a, b, kind, k = S.segment(t)
    if t < 2.2:
        cam = lerp_cam(HOOK, (2.36, 204, 648), t/2.2)
    elif t < 4.0:
        q = ease((t-2.2)/.75)
        cam = lerp_cam((2.36, 204, 648), BEDMED, q)
        cam = lerp_cam(cam, (1.92, 284, 652), smooth((t-3.0)/1.0))
    elif t < 6.2:
        cam = lerp_cam(OFFICE, (1.74, 404, 646), smooth((t-4.0)/2.2))
    elif t < 7.0:
        cam = lerp_cam(BEDMED, (1.92, 282, 652), (t-6.2)/.8)
    elif t < 12.0:
        esc = S.escalation(t)
        u = (t-a)/(b-a)
        if kind == 'night':
            base = (1.85+.12*esc, 280-2*esc, 650)
        else:
            base = (1.62+.14*esc, 398+12*esc, 644)
        cam = (base[0]*(1+.03*u), base[1], base[2])
    elif t < 13.30:
        cam = lerp_cam((2.02, 268, 632), CONS, ease((t-12.0)/.5))
    elif t < 15.0:
        cam = lerp_cam(CONS, TWIST, ease((t-13.30)/.9))
    elif t < 16.30:
        cam = lerp_cam(TWIST, DRAWER, ease((t-15.0)/.5))
    elif t < 16.90:
        cam = lerp_cam(DRAWER, WINDOW, ease((t-16.30)/.6))
    else:
        cam = lerp_cam(WINDOW, END, ease((t-16.90)/2.6))
    sx, sy = 0., 0.
    for at, amp in ((S.BONK1, 3.), (S.DESK_THUD, 4.), (S.BONK2, 6.)):
        dx, dy = shake(t, at, amp)
        sx += dx; sy += dy
    return (cam[0], cam[1]+sx, cam[2]+sy)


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
    m = s['mess']
    r = 35.2
    c = '#2d3754'
    back = up - f*math.radians(84)
    front = up + f*math.radians(30)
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
    # messy tufts: more and longer night after night
    nt = 2 + round(6*m)
    for k in range(nt):
        q = (k+.5)/nt
        th = mix(back+.15, front-.1, q)
        ln = (4 + 9*m*(.6+.4*math.sin(k*2.3)))
        bend = (6*m)*math.sin(k*1.7+1)
        b0 = (hx+math.cos(th-.09)*(r-1), hy+math.sin(th-.09)*(r-1))
        b1 = (hx+math.cos(th+.09)*(r-1), hy+math.sin(th+.09)*(r-1))
        tip = (hx+math.cos(th)*(r+ln) + bend*math.cos(th+1.57), hy+math.sin(th)*(r+ln) + bend*math.sin(th+1.57))
        p.poly([b0, tip, b1], c)


def actor_layer(size, s, t, p0, skip_near_arm=False):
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
    if not skip_near_arm:
        limb(p, [s['shoulder'], s['elbow'], s['hand']], [8.2, 7.9, 7.0], CORE)
    x, y = s['head']
    p.ellipse((x-35.2, y-35.2, x+35.2, y+35.2), CORE)
    hair(p, s, t)
    return im


def composite_actor(im, s, t, p0, halo, strength, skip_near_arm=False):
    layer = actor_layer(im.size, s, t, p0, skip_near_arm)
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


def actor_light(t):
    """Halo colour and an overall shade multiplier for the white figure."""
    kind = S.segment(t)[2]
    if kind == 'day':
        return rgb('#e8eef5'), .55, 1.
    pl = W.phone_light(t)
    moon = W.moon(t); dn = W.dawn(t)
    c = color(W.screen_rgb(t), '#cfe0ff', moon)
    c = color(c, '#ffc88a', dn)
    base = 0. if S.CLOSE[1] <= t < S.BLINDS[0] + .1 else .25
    lit = max(pl, base + .2*W.morning(t), moon)
    shade = mix(.42, 1., lit)
    return c, .55 + .4*pl*(1-moon), shade


# ------------------------------------------------------------------ captions
CAPTIONS = [
    dict(start=.22, end=1.38, alpha=1.0, hit=.56,
         lines=[(160, 58, [('One more', WHITE)]), (228, 80, [('video.', CYAN)])]),
    dict(start=2.00, end=2.74, alpha=.9, lines=[(170, 56, [('One more…', CYAN)])]),
    dict(start=2.86, end=3.58, alpha=.8, lines=[(170, 52, [('…one more.', CYAN)])]),
    dict(start=17.92, end=20.30, alpha=1.0, hit=18.45,
         lines=[(158, 44, [('One more video,', WHITE)]), (214, 37, [('or one more ', WHITE), ('sunrise?', GOLD)])]),
]


def caption_transform(t, c, i):
    age = t-c['start']-i*.12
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


def caption_boxes(t, width=1080):
    """Actual pasted glyph boxes (px) for the safe-area check."""
    p = Painter(Image.new('RGB', (width, round(width*16/9))))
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
            w, h = round(src.width*z), round(src.height*z)
            x, yy = p.p((270, y+dy))
            out.append((round(x-w/2), round(yy-h/2), round(x+w/2), round(yy+h/2)))
    return out


# ------------------------------------------------------------------ finish
@lru_cache(maxsize=2)
def finish_maps(w, h):
    yy, xx = np.mgrid[:h, :w]
    shade = .04+.12*((xx/w-.5)/.5)**2+.08*np.maximum(0, (yy/h-.75)/.25)+.10*np.maximum(0, (.12-yy/h)/.12)
    grain = np.random.default_rng(731).normal(0, .9, (h, w, 1)).astype(np.float32)
    return shade.astype(np.float32)[:, :, None], grain


def finish(im, t):
    a = np.asarray(im).astype(np.float32)
    h, w = a.shape[:2]
    shade, grain = finish_maps(w, h)
    a = (a+grain)*(1-shade) + np.array([4, 6, 14], np.float32)*shade
    dn = W.dawn(t)
    if dn > 0:
        a = a*(1-.08*dn) + np.array([255, 190, 120], np.float32)*.08*dn
    # a white flash on the bonks
    for at, k in ((S.BONK1, .10), (S.BONK2, .16)):
        if at <= t < at+.1:
            f = k*(1-(t-at)/.1)
            a = a*(1-f) + 255*f
    return Image.fromarray(np.clip(a, 0, 255).astype('uint8'))


# ------------------------------------------------------------------ frame
def frame(t, width=1080):
    h = round(width*16/9)
    im = Image.new('RGB', (width, h), '#05070d')
    p = painter(im, t)
    s = S.state(t)
    kind = S.segment(t)[2]
    halo, strength, shade = actor_light(t)
    if kind == 'day':
        W.draw_office(p, t)
        W.draw_desk(p, t)
        composite_actor(im, s, t, p, halo, strength)
    else:
        ph = S.phone(t, s)
        W.draw_bedroom(p, t)
        W.room_glow(p, t, ph)
        W.moon_slit(p, t)
        W.draw_bed(p, t)
        if ph and ph[4] in ('dropping', 'drawer'):
            W.draw_phone(p, t, ph)
        W.draw_drawer(p, t)
        bed = S.in_bed(t)
        if not bed:
            W.draw_bed(p, t, front=True)
        composite_actor(im, s, t, p, halo, strength, skip_near_arm=False)
        if bed:
            W.blanket_cover(p, t, S.blanket_lift(t))
            near_arm(p, s)
        if ph and ph[4] not in ('dropping', 'drawer'):
            W.draw_phone(p, t, ph)
        if shade < .999:
            # the room is dark: the white figure is lit only by the screen / moon
            dim(im, s, p, 1-shade)
    im = finish(im, t)
    draw_captions(im, t)
    return im


def dim(im, s, p, amount):
    """Darken everything slightly (the figure included) when the only light is weak."""
    a = np.asarray(im).astype(np.float32)
    a *= (1-.7*amount)
    im.paste(Image.fromarray(np.clip(a, 0, 255).astype('uint8')))


def caption_ink(t, width=1080, thr=140):
    """Bounds (px) of the solid glyph ink (alpha >= thr) of every caption line on screen at t."""
    p = Painter(Image.new('RGB', (width, round(width*16/9))))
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
            bb = src.getchannel('A').point(lambda v: 255 if v >= thr else 0).getbbox()
            x, yy = p.p((270, y+dy))
            ox, oy = round(x-src.width/2), round(yy-src.height/2)
            if bb:
                out.append((ox+bb[0], oy+bb[1], ox+bb[2], oy+bb[3]))
    return out
