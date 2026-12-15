"""Frame compositor for "Budi, Pengusaha Kopi": camera, set, actors, props, captions."""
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
from rig import smooth, SOLE

CORE = '#f7f7f4'
CYAN = '#8ff0ff'
CORAL = '#ff9c8c'
GOLD = '#ffc24a'


# ------------------------------------------------------------------ camera
WIDE = (.98, 335, 515)
SHOTS = [
    # (start, from, to, ease_dur)   a shot starts with a cut to `from` and eases to `to`
    (0.00, (1.9, 500, 600), (1.9, 500, 600), 1),
    (0.90, (1.9, 500, 600), (1.25, 455, 580), .6),
    (3.55, (1.25, 455, 580), (2.1, 482, 640), .55),
    (5.70, (1.3, 470, 565), (1.34, 470, 562), 2.0),
    (7.86, (1.25, 470, 570), (1.30, 476, 570), 1.9),
    (9.86, WIDE, WIDE, 1),
    (11.70, (2.0, 440, 640), (2.06, 440, 642), 1.6),
    (13.30, (1.1, 330, 560), (1.1, 330, 560), 1),
    (17.80, (1.1, 330, 560), (1.9, 380, 612), .35),
    (18.34, (1.9, 380, 612), (1.1, 330, 560), .5),
    (19.00, WIDE, (1.05, 392, 522), 2.9),
    (22.16, (1.5, 500, 548), (1.55, 500, 546), 1.6),
    (23.91, (1.25, 520, 560), (1.25, 520, 560), 1),
    (25.30, WIDE, WIDE, 1),
    (28.90, WIDE, (1.06, 350, 532), 2.1),
]


def camera(t):
    cur = SHOTS[0]
    for s in SHOTS:
        if t >= s[0]:
            cur = s
    t0, a, b, d = cur
    q = ease((t-t0)/d)
    return tuple(mix(x, y, q) for x, y in zip(a, b))


def painter(im, t):
    z, cx, cy = camera(t)
    return Painter(im, z, (270-cx*z, 480-cy*z))


# ------------------------------------------------------------------ actors
def head_frame(s):
    hx, hy = s['head']; sx, sy = s['shoulder']
    up = math.atan2(hy-sy, hx-sx)
    return hx, hy, up, s['facing']


def arc_shape(p, s, back_deg, front_deg, r_out, inner, c, a=1.):
    hx, hy, up, f = head_frame(s)
    back = up - f*math.radians(back_deg)
    front = up + f*math.radians(front_deg)
    pts = []
    n = 18
    for k in range(n+1):
        th = mix(back, front, k/n)
        pts.append((hx+math.cos(th)*r_out, hy+math.sin(th)*r_out))
    for k in range(n, -1, -1):
        th = mix(back, front, k/n)
        q = math.sin(math.pi*k/n)
        rr = 35.2 - inner*q - .5
        pts.append((hx+math.cos(th)*rr, hy+math.sin(th)*rr))
    p.poly(pts, c, a=a)


def local(s, dx, dy):
    """Point on the head: dx forward (facing), dy along the head axis (negative = toward the top)."""
    hx, hy, up, f = head_frame(s)
    ux, uy = math.cos(up), math.sin(up)
    fx, fy = -uy*f, ux*f
    return (hx + fx*dx - ux*dy, hy + fy*dx - uy*dy)


def draw_body(p, s, c=CORE):
    limb(p, [s['farshoulder'], s['farelbow'], s['farhand']], [7.45, 7.45, 6.6], c)
    limb(p, [s['hip'], s['farknee'], s['farfoot']], [10.6, 8.9, 7.98], c)
    limb(p, [s['hip'], s['knee'], s['foot']], [11.34, 9.55, 8.4], c)
    sign = s.get('facing', 1)
    for (x, y), pitch in ((s['farfoot'], s.get('farfoot_pitch', 0)), (s['foot'], s.get('foot_pitch', 0))):
        a = math.radians(pitch)
        def tr(dx, dy):
            return x+dx*sign*math.cos(a)-dy*math.sin(a), y+dx*sign*math.sin(a)+dy*math.cos(a)
        p.path([('M', *tr(-7, -3)), ('Q', *tr(3, -3), *tr(7, 0)), ('Q', *tr(17, 1), *tr(18, 7)),
                ('Q', *tr(18, 9), *tr(14, 9)), ('L', *tr(-7, 9)), ('Q', *tr(-11, 5), *tr(-7, -3))], c)
    limb(p, [s['neck'], s['shoulder'], s['hip']], [9.2, 11.0, 11.34], c, rounding=.18)
    limb(p, [s['shoulder'], s['elbow'], s['hand']], [8.2, 7.9, 7.0], c)
    x, y = s['head']
    p.ellipse((x-35.2, y-35.2, x+35.2, y+35.2), c)


def torso_pt(s, q, side=0.):
    """Point q of the way from shoulder to hip, pushed `side` toward the front."""
    sx, sy = s['shoulder']; hx, hy = s['hip']
    x, y = mix(sx, hx, q), mix(sy, hy, q)
    dx, dy = hx-sx, hy-sy
    d = math.hypot(dx, dy) or 1
    f = s['facing']
    nx, ny = (-dy/d, dx/d) if f < 0 else (dy/d, -dx/d)
    return (x - nx*side, y - ny*side)


def draw_tie(p, s, t):
    if not S.has_tie(t):
        return
    pop = smooth((t-.94)/.18)
    a = torso_pt(s, .05, 6); b = torso_pt(s, .42, 7); c = torso_pt(s, .50, 7)
    l = torso_pt(s, .08, 1); r = torso_pt(s, .08, 11)
    p.poly([l, r, torso_pt(s, .16, 10), b, c, torso_pt(s, .42, 3.5), torso_pt(s, .16, 3)], '#d23a3a', a=pop)
    p.poly([l, r, torso_pt(s, .12, 7)], '#a82a2a', a=pop)


def draw_apron(p, s, t):
    if not S.has_apron(t):
        return
    q = smooth((t-S.APRON_ON)/.16)
    pts = [torso_pt(s, .14, 3), torso_pt(s, .14, 12), torso_pt(s, .45, 13), torso_pt(s, 1.08, 15), torso_pt(s, 1.08, -6), torso_pt(s, .45, 0)]
    p.poly(pts, '#8a5530', a=q)
    p.line([torso_pt(s, .14, 7), torso_pt(s, -.08, 2)], '#8a5530', 2.4, a=q)
    p.line([torso_pt(s, .45, 0), torso_pt(s, .45, -10)], '#6a3e22', 2.2, a=q)
    # little cup emblem
    cx, cy = torso_pt(s, .30, 8)
    p.ellipse((cx-4, cy-4, cx+4, cy+4), '#f4bd35', a=q)


def draw_hair_young(p, s):
    arc_shape(p, s, 80, 34, 36.4, 9, '#2d3754')


def draw_hijab(p, s, t, c='#d0587e'):
    hx, hy, up, f = head_frame(s)
    # drape from the back of the head down to the shoulder
    b0 = local(s, -30, 4); b1 = local(s, -26, 38); sh = s['shoulder']
    p.poly([b0, local(s, -38, 20), b1, (sh[0]-8*f, sh[1]+14), (sh[0]+10*f, sh[1]+10), local(s, 10, 30)], c)
    arc_shape(p, s, 120, 50, 38.6, 5, c)
    arc_shape(p, s, 118, 46, 38.6, 1.5, color(c, '#ffffff', .18), a=.35)


def draw_disguise(p, s, t):
    # hat
    top = local(s, -2, -40)
    hb0, hb1 = local(s, -40, -30), local(s, 36, -30)
    p.poly([local(s, -26, -30), local(s, -22, -58), local(s, 20, -58), local(s, 24, -30)], '#5a3b28')
    p.line([hb0, hb1], '#3e281b', 6, caps=True)
    p.line([local(s, -24, -36), local(s, 22, -36)], '#2a1a12', 4)
    # sunglasses on the front of the head
    g0, g1 = local(s, 10, -6), local(s, 36, -6)
    p.line([local(s, -10, -8), g0], '#0c0c0c', 2.4)
    for gx in (local(s, 18, -4), local(s, 32, -4)):
        p.ellipse((gx[0]-6.5, gx[1]-5, gx[0]+6.5, gx[1]+5), '#0c0c0c')
    # moustache (until it falls)
    if t < S.MUSTACHE_DROP:
        m = local(s, 32, 12)
        moustache(p, m[0], m[1], s['facing'], 0)


def moustache(p, x, y, f, rot):
    a = math.radians(rot)
    def tr(dx, dy):
        dx *= f
        return (x+dx*math.cos(a)-dy*math.sin(a), y+dx*math.sin(a)+dy*math.cos(a))
    p.path([('M', *tr(-12, 0)), ('Q', *tr(-6, -6, ), *tr(0, -2)), ('Q', *tr(6, -6), *tr(12, 0)),
            ('Q', *tr(6, 4), *tr(0, 1)), ('Q', *tr(-6, 4), *tr(-12, 0))], '#141414')


def draw_customer_look(p, s, look):
    if look == 'cap':
        arc_shape(p, s, 70, 40, 37.6, 12, '#2f6fd0')
        a, b = local(s, 18, -24), local(s, 50, -20)
        p.line([a, b], '#2f6fd0', 6, caps=True)
    elif look == 'curly':
        hx, hy, up, f = head_frame(s)
        for k in range(9):
            th = up - f*math.radians(95) + f*math.radians(k*17)
            x, y = hx+math.cos(th)*33, hy+math.sin(th)*33
            p.ellipse((x-9, y-9, x+9, y+9), '#3a2418')
    elif look == 'ponytail':
        arc_shape(p, s, 85, 30, 36.6, 8, '#6a3a1e')
        b = local(s, -34, -10)
        p.path([('M', *b), ('Q', *local(s, -60, 0), *local(s, -52, 30)), ('Q', *local(s, -44, 10), *local(s, -32, 2))], '#6a3a1e')


def actor(im, p0, s, t, extras, halo=(175, 236, 255), strength=.7):
    layer = Image.new('RGBA', im.size)
    p = p0.clone(layer)
    draw_body(p, s)
    extras(p)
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


def hand_dot(p, xy):
    x, y = xy
    p.ellipse((x-7, y-7, x+7, y+7), CORE)


# ------------------------------------------------------------------ fx
RNG = np.random.default_rng(11)
CONFETTI = [(RNG.uniform(-90, 90), RNG.uniform(-220, -80), RNG.uniform(-60, 60), RNG.uniform(0, 6.28),
             ['#ffc24a', '#ff6f8a', '#8ff0ff', '#9cf08a', '#ffffff'][k % 5]) for k in range(70)]
CARDS = [(float(x), RNG.uniform(-330, -170), RNG.uniform(-4, 4), RNG.uniform(0, 6.28), RNG.uniform(.85, 1.15))
         for x in list(RNG.uniform(-200, -100, 12)) + list(RNG.uniform(20, 110, 6))]


def confetti(p, t):
    age = t-S.CONFETTI
    if not 0 <= age < 2.0:
        return
    for vx, vy, sp, ph, c in CONFETTI:
        x = 521 + vx*age*1.6 + 6*math.sin(age*5+ph)
        y = 400 + vy*age + 260*age*age
        if y > 700:
            continue
        a = clamp(1-(age-1.4)/.6)
        rot = ph + age*sp*.2
        w, h = 4*abs(math.cos(rot))+1, 6
        p.rect((x-w, y-h/2, x+w, y+h/2), c, a=a)


def card_rect(p, x, y, rot, s, c='#f4f1ea', a=1.):
    w, h = 13*s, 8*s
    ca, sa = math.cos(rot), math.sin(rot)
    pts = [(x+dx*ca-dy*sa, y+dx*sa+dy*ca) for dx, dy in ((-w, -h), (w, -h), (w, h), (-w, h))]
    p.poly(pts, c, a=a)
    p.line([point(pts[0], pts[1], .2), point(pts[0], pts[1], .6)], '#d4513f', 1.2, a=a)


def cards(p, t, b):
    if S.card_stack(t):
        x, y = b['hand']
        for k in range(4):
            card_rect(p, x+2-k*.5, y-6-k*2, -.15, .9)
        return
    age = t-S.CARD_FLICK
    fade = 1-smooth((t-22.25)/.35)
    if age < 0 or fade <= 0:
        return
    for i, (vx, vy, spin, ph, s) in enumerate(CARDS):
        x = 492 + vx*(1-math.exp(-age*2.2)) + 8*math.sin(min(age, 2)*4+ph)*(age < 2)
        y = 520 + vy*(1-math.exp(-age*3))/3*3*.4 + 300*age*age
        rot = ph + spin*min(age, 3)
        floor = W.COUNTER[1]-2 if 395 < x < 625 else SOLE-3
        if y >= floor:
            y = floor; rot = ph*.15
        card_rect(p, x, y, rot, s, a=fade)


def big_card(im, t):
    age = t-6.95
    if not 0 <= age < .78:
        return
    p = Painter(im)
    q = ease(age/.2)
    out = 1-ease((age-.62)/.16)
    cx, cy = 270, 600
    rot = math.radians(mix(-28, -6, q))
    s = mix(.3, 1, q)
    w, h = 150*s, 86*s
    ca, sa = math.cos(rot), math.sin(rot)
    def tr(dx, dy):
        return (cx+dx*ca-dy*sa, cy+dx*sa+dy*ca)
    p.poly([tr(-w+6, -h+8), tr(w+6, -h+8), tr(w+6, h+8), tr(-w+6, h+8)], '#000000', a=.35*out)
    p.poly([tr(-w, -h), tr(w, -h), tr(w, h), tr(-w, h)], '#f4f1ea', a=out)
    p.poly([tr(-w, -h), tr(-w+18*s, -h), tr(-w+18*s, h), tr(-w, h)], '#d4513f', a=out)
    if s > .7:
        from world import _label
        for txt, dy, size, col in (('BUDI', -20, 40, (28, 37, 48)), ('CEO & Founder', 26, 22, (212, 81, 63))):
            spr = _label(txt, round(size*p.scale*s), col)
            spr = spr.rotate(-math.degrees(rot), expand=True, resample=Image.Resampling.BICUBIC)
            if out < 1:
                spr = spr.copy(); spr.putalpha(spr.getchannel('A').point(lambda v: round(v*out)))
            px, py = p.p(tr(14*s, dy*s))
            im.paste(spr, (round(px-spr.width/2), round(py-spr.height/2)), spr)


def big_logo(im, t):
    age = t-S.LOGO_DONE
    if not 0 <= age < .7:
        return
    p = Painter(im)
    q = ease(age/.18)
    out = 1-ease((age-.55)/.15)
    r = mix(20, 92, q)
    x, y = 270, 560 - 30*q
    p.glow(x, y, r*2, '#ffd98a', .45*out)
    p.ellipse((x-r-8, y-r-8, x+r+8, y+r+8), '#f4f1ea', a=out)
    W.draw_logo(p, x, y, r, 1, t, a=out)
    for k in range(10):
        ang = k/10*math.tau + age*2
        r0, r1 = r+18+40*age, r+30+60*age
        p.line([(x+math.cos(ang)*r0, y+math.sin(ang)*r0), (x+math.cos(ang)*r1, y+math.sin(ang)*r1)], GOLD, 2.4, a=out)


def flash(im, t):
    for ft in S.FLASHES:
        age = t-ft
        if 0 <= age < .2:
            a = .38*(1-age/.2)
            white = Image.new('RGB', im.size, (255, 255, 255))
            im.paste(white, (0, 0), Image.new('L', im.size, round(255*a)))


def bang(p, t):
    """'!' over Budi's head at the realisation."""
    age = t-S.REALISE
    if not 0 <= age < 1.0:
        return
    b = S.budi(t)
    x, y = b['head'][0], b['head'][1]-80
    s = 1.7*(1+.35*math.sin(math.pi*clamp(age/.2)))
    a = 1-ease((age-.8)/.2)
    p.rect((x-4*s, y-26*s, x+4*s, y+2*s), GOLD, radius=3, a=a)
    p.ellipse((x-4.5*s, y+7*s, x+4.5*s, y+16*s), GOLD, a=a)
    for k in range(3):
        ang = math.radians(-150+k*60)
        r0, r1 = 30, 42+6*s
        p.line([(x+math.cos(ang)*r0, y-6+math.sin(ang)*r0), (x+math.cos(ang)*r1, y-6+math.sin(ang)*r1)], GOLD, 2.4, a=a)


def highlights(p, t):
    for t0, x, y, r in ((19.75, 330, 330, 60), (20.15, 475, 660, 50), (20.55, 600, 520, 70), (20.95, 217, 350, 60)):
        age = t-t0
        if 0 <= age < .7:
            p.glow(x, y, r, '#ffe7a0', .55*math.sin(math.pi*age/.7))


def flying_tie(p, t, b):
    age = t-S.TIE_YANK
    if not 0 <= age < .8:
        return
    x0, y0 = b['hand']
    x = x0 - 220*age
    y = y0 - 260*age + 300*age*age
    rot = age*14
    pts = [(0, -4), (4, 0), (3, 28), (0, 34), (-3, 28), (-4, 0)]
    ca, sa = math.cos(rot), math.sin(rot)
    p.poly([(x+dx*ca-dy*sa, y+dx*sa+dy*ca) for dx, dy in pts], '#d23a3a')


def apron_pop(p, t, b):
    age = t-S.APRON_ON
    if not 0 <= age < .45:
        return
    x, y = torso_pt(b, .6, 6)
    for k in range(8):
        ang = k/8*math.tau
        r0, r1 = 20+60*age, 30+80*age
        p.line([(x+math.cos(ang)*r0, y+math.sin(ang)*r0), (x+math.cos(ang)*r1, y+math.sin(ang)*r1)], GOLD, 2, a=1-age/.45)


def crash(p, t):
    age = t-S.RING_CRASH
    if not 0 <= age < .5:
        return
    x, y = 632, 690
    a = 1-age/.5
    pts = []
    for k in range(16):
        r = (34 if k % 2 else 14)*(1+age*1.5)
        ang = k/16*math.tau
        pts.append((x+math.cos(ang)*r, y+math.sin(ang)*r))
    p.poly(pts, '#ffe08a', a=.85*a)
    for k in range(6):
        ang = -math.pi/2 + (k-2.5)*.5
        p.line([(x, y), (x+math.cos(ang)*70*(age+.2), y+math.sin(ang)*70*(age+.2))], '#ffffff', 2, a=a)


def fallen_moustache(p, t):
    age = t-S.MUSTACHE_DROP
    if age < 0 or t > 25.2:
        return
    m = S.mom(min(t, S.MUSTACHE_DROP))
    x0, y0 = local(m, 32, 12)
    u = min(age, .32)
    y = min(SOLE-3, y0 + 900*u*u)
    x = x0 + 30*u
    rot = min(age, .32)*300
    moustache(p, x, y, 1, rot if y < SOLE-3 else 180)


def coins(p, t):
    age = t-S.HANDOVER
    if not 0 <= age < .7:
        return
    for k in range(5):
        x = 400 + (k-2)*14 + 30*age*(k-2)
        y = 640 - 160*age + 300*age*age - k*4
        p.ellipse((x-5, y-5, x+5, y+5), GOLD, a=1-age/.7)


# ------------------------------------------------------------------ captions
CAPTIONS = [
    dict(start=0.00, end=0.92, lines=[(156, 62, [('Ini ', WHITE), ('Budi.', GOLD)], 0)]),
    dict(start=0.94, end=3.28, lines=[(140, 42, [('Budi resmi jadi', WHITE)], 0), (204, 56, [('pengusaha kopi.', GOLD)], 1.55)]),
    dict(start=3.47, end=5.72, lines=[(140, 42, [('Hari pertama:', WHITE)], 0), (204, 58, [('bikin logo.', CYAN)], 4.32)]),
    dict(start=5.92, end=7.76, lines=[(140, 42, [('Hari kedua:', WHITE)], 0), (204, 58, [('kartu nama.', CYAN)], 6.62)]),
    dict(start=7.87, end=9.86, lines=[(140, 42, [('Hari ketiga:', WHITE)], 0), (204, 58, [('foto branding.', CYAN)], 8.58)]),
    dict(start=10.27, end=11.66, lines=[(170, 50, [('Hari ketiga puluh…', WHITE)], 0)]),
    dict(start=11.71, end=13.98, lines=[(140, 42, [('kopinya terjual', WHITE)], 0), (206, 66, [('tiga gelas.', CORAL)], 12.83)], hit=13.2),
    dict(start=14.06, end=15.58, lines=[(140, 42, [('Dua dibeli', WHITE)], 0), (204, 60, [('ibunya.', CORAL)], 14.66)]),
    dict(start=15.64, end=17.74, lines=[(140, 42, [('Satu lagi…', WHITE)], 0), (204, 58, [('ibunya juga,', CORAL)], 16.61)]),
    dict(start=17.81, end=18.98, lines=[(170, 64, [('tapi ', WHITE), ('nyamar.', CORAL)], 0)], hit=17.98),
    dict(start=19.00, end=22.06, lines=[(140, 40, [('Budi sadar, dia sibuk', WHITE)], 0), (204, 58, [('jadi CEO…', GOLD)], 20.56)]),
    dict(start=22.16, end=23.86, lines=[(140, 42, [('lupa jadi', WHITE)], 0), (204, 58, [('tukang jualan.', GOLD)], 22.86)]),
    dict(start=23.91, end=26.14, lines=[(140, 40, [('Sekarang Budi nggak', WHITE)], 0), (204, 54, [('punya ring light.', CORAL)], 24.92)]),
    dict(start=26.29, end=27.78, lines=[(140, 42, [('Tapi punya', WHITE)], 0), (204, 66, [('pembeli.', GOLD)], 26.86)], hit=27.12),
    dict(start=27.83, end=31.20, lines=[(140, 60, [('Jualan dulu.', GOLD)], 0), (210, 48, [('Gaya belakangan.', WHITE)], 29.07)]),
]
MAX_W = 860      # px at 1080 wide: keeps 110 px clear of both edges


def caption_transform(t, c, line_start, last):
    age = t-line_start
    if age < 0 or t >= c['end']:
        return None
    enter = clamp(age/.22)
    if age < .11:
        z = mix(.86, 1.06, 1-(1-clamp(age/.11))**3)
    else:
        z = mix(1.06, 1, ease((age-.11)/.16))
    alpha = ease(age/.08)
    if c['end'] < 31:
        alpha *= 1-ease((t-(c['end']-.12))/.12)
    pulse = clamp((t-c.get('hit', 99))/.34)
    if last and 0 < pulse < 1:
        z *= 1+.07*math.sin(math.pi*pulse)**2
    return z, 14*(1-enter)**3, alpha


def draw_captions(im, t):
    p = Painter(im)
    for c in CAPTIONS:
        if not c['start'] <= t < c['end']:
            continue
        n = len(c['lines'])
        for i, (y, size, spans, ls) in enumerate(c['lines']):
            start = max(c['start'] + i*.07, ls)
            tr = caption_transform(t, c, start, i == n-1)
            if tr is None:
                continue
            z, dy, alpha = tr
            src = text_sprite(tuple(spans), round(size*p.scale), True)
            fit = min(1, MAX_W/src.width)
            z *= fit
            src = src.resize((max(1, round(src.width*z)), max(1, round(src.height*z))), Image.Resampling.LANCZOS)
            if alpha < .999:
                src = src.copy(); src.putalpha(src.getchannel('A').point(lambda v: round(v*alpha)))
            x, yy = p.p((270, y+dy))
            im.paste(src, (round(x-src.width/2), round(yy-src.height/2)), src)


# ------------------------------------------------------------------ finish
@lru_cache(maxsize=2)
def finish_maps(w, h):
    yy, xx = np.mgrid[:h, :w]
    shade = .03+.10*((xx/w-.5)/.5)**2+.08*np.maximum(0, (yy/h-.74)/.26)+.34*np.maximum(0, (.25-yy/h)/.25)**1.3
    grain = np.random.default_rng(731).normal(0, .9, (h, w, 1)).astype(np.float32)
    return shade.astype(np.float32)[:, :, None], grain


def finish(im, t):
    a = np.asarray(im).astype(np.float32)
    h, w = a.shape[:2]
    shade, grain = finish_maps(w, h)
    a = (a+grain)*(1-shade) + np.array([8, 12, 16], np.float32)*shade
    warm = W.warmth(t)
    if warm > 0:
        a = a*(1-.08*warm) + np.array([255, 200, 130], np.float32)*.08*warm
    return Image.fromarray(np.clip(a, 0, 255).astype('uint8'))


# ------------------------------------------------------------------ frame
def frame(t, width=1080):
    h = round(width*16/9)
    im = Image.new('RGB', (width, h), '#0d1418')
    p = painter(im, t)
    b = S.budi(t)
    m = S.mom(t) if S.mom_visible(t) else None
    cs = [S.cust(i, t) if S.customer_visible(i, t) else None for i in range(3)]

    W.draw_room(p, t)
    W.draw_door(p, t)
    W.draw_calendar(p, t)
    W.draw_posters(p, t)
    W.draw_shelf(p, t)
    W.draw_lamps(p, t)
    W.draw_sign(p, t)
    W.draw_ring_light(p, t)
    W.draw_counter(p, t, front=False)

    def budi_extras(q):
        draw_hair_young(q, b)
        draw_apron(q, b, t)
        draw_tie(q, b, t)
    actor(im, p, b, t, budi_extras, halo=color((175, 236, 255), (255, 226, 170), W.warmth(t)))

    W.draw_laptop(p, t, S.logo_progress(t), glow=1-.5*W.gloom(t))
    # near arm over the laptop / counter
    limb(p, [b['shoulder'], b['elbow'], b['hand']], [8.2, 7.9, 7.0], CORE)
    if S.hand_cup_photo(t):
        x, y = b['hand']
        W.cup(p, x+2, y+10, W.C('cup', t), 1.2)
        hand_dot(p, b['hand'])
    # cups on the counter
    for order in (1, 2, 3):
        st = S.cup_state(order, t, b, m, cs[0])
        if st and st[0] == 'counter':
            x, y = st[1]
            pop = W.cup_pop_time(order)
            k = 1+.35*math.sin(math.pi*clamp((t-pop)/.22)) if t-pop < .22 else 1
            W.cup(p, x, y, W.C('cup', t), k)
    sale = S.sale_cups(t, b, cs[0])
    if 26.70 <= t < S.HANDOVER or 27.70 <= t < 28.25:
        W.cup(p, b['hand'][0]+1, b['hand'][1]+10, W.C('cup', t), 1.05)
        hand_dot(p, b['hand'])
    W.draw_counter(p, t, front=True)
    W.draw_espresso(p, t)
    W.draw_tripod_flash(p, t)
    cards(p, t, b)
    fallen_moustache(p, t)

    # customers (back of the queue first)
    for i in (2, 1, 0):
        s = cs[i]
        if s is None:
            continue
        look = S.CUSTOMERS[i][2]
        actor(im, p, s, t, lambda q, s=s, look=look: draw_customer_look(q, s, look),
              halo=color((175, 236, 255), (255, 226, 170), W.warmth(t)))
    if cs[0] is not None:
        c1 = cs[0]
        if t >= S.HANDOVER:
            W.cup(p, c1['hand'][0]+1, c1['hand'][1]+10, W.C('cup', t), 1.05)
            hand_dot(p, c1['hand'])
        if t >= 28.25:
            W.cup(p, c1['farhand'][0]+1, c1['farhand'][1]+10, W.C('cup', t), 1.05)
    # mom
    if m is not None:
        def mom_extras(q):
            draw_hijab(q, m, t)
            if S.disguised(t):
                draw_disguise(q, m, t)
        actor(im, p, m, t, mom_extras)
        for order in (1, 2, 3):
            st = S.cup_state(order, t, b, m, cs[0])
            if st and st[0] == 'hand':
                x, y = st[1]
                W.cup(p, x+1, y+10, W.C('cup', t), 1.0)
                hand_dot(p, st[1])

    confetti(p, t)
    flying_tie(p, t, b)
    apron_pop(p, t, b)
    highlights(p, t)
    bang(p, t)
    crash(p, t)
    coins(p, t)
    im = finish(im, t)
    flash(im, t)
    big_card(im, t)
    big_logo(im, t)
    draw_captions(im, t)
    return im
