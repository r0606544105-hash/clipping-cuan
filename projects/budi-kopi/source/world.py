"""Coffee-shop set and props for "Budi, Pengusaha Kopi" (B10, 9:16, with voice-over).

World units follow the B10 540-wide stage.  The wide shot shows x ~40..610.
Budi works behind the counter (x 395..625); customers walk in from the left
past the open street door.
"""
import math
import random
from functools import lru_cache

from drawing import clamp, ease, mix, rgb, color
from rig import SOLE, smooth

COUNTER = (395, 690, 625, 827)      # x0, top, x1, floor
CUPS = [(400, 1), (411, 2), (424, 3)]  # x on the counter, order of appearance


# ------------------------------------------------------------------ mood
def gloom(t):
    """Day 30 and the realisation are dimmer; the ending is not."""
    a = smooth((t-9.9)/.5)*(1-smooth((t-14.0)/.8))
    b = .7*smooth((t-18.9)/.35)*(1-smooth((t-22.2)/.6))
    return max(a, b)


def warmth(t):
    return smooth((t-25.3)/1.6)


PAL = {
    # name: (normal, gloomy, warm ending)
    'ceil':   ('#14212a', '#0d151c', '#2a1c16'),
    'wall':   ('#1d3a40', '#14282d', '#4a3426'),
    'wall2':  ('#21434a', '#172e33', '#523a2a'),
    'wains':  ('#162c31', '#0f2024', '#3b281d'),
    'trim':   ('#2b5058', '#1d363c', '#6a4a32'),
    'floor':  ('#20262b', '#171b1f', '#3a2a20'),
    'plank':  ('#171c20', '#101316', '#2c2018'),
    'wood':   ('#7a4f34', '#5a3a27', '#a8683c'),
    'wood2':  ('#5c3a25', '#43291a', '#83502b'),
    'wood3':  ('#93613f', '#6d482f', '#c27f48'),
    'paper':  ('#e9e2d2', '#b9b2a4', '#fff1d8'),
    'ink':    ('#1c2530', '#1c2530', '#3a2416'),
    'red':    ('#d4513f', '#a03c2f', '#e8643f'),
    'metal':  ('#9aa7b0', '#6f7a82', '#d2b48a'),
    'dark':   ('#0f1418', '#0a0d10', '#1e140e'),
    'street': ('#7fb6d8', '#4a6f86', '#ffc983'),
    'cup':    ('#f2efe6', '#c4c0b6', '#fff4e0'),
    'chalk':  ('#1e2a26', '#161f1c', '#2a2a20'),
}


def C(name, t):
    n, g, w = PAL[name]
    return color(color(n, g, gloom(t)), w, warmth(t))


# ------------------------------------------------------------------ calendar
def day_flips():
    flips = [(0.0, 'HARI 1'), (5.70, 'HARI 2'), (7.72, 'HARI 3')]
    t = 9.92
    for d in range(4, 31):
        flips.append((t, f'HARI {d}'))
        t += .026
    return flips


FLIPS = day_flips()


def calendar_state(t):
    cur = FLIPS[0]; prev = None
    for f in FLIPS:
        if t >= f[0]:
            prev, cur = cur, f
    nxt = [f for f in FLIPS if f[0] > cur[0]]
    gap = (nxt[0][0]-cur[0]) if nxt else 1
    dur = min(.16, gap*.9)
    q = clamp((t-cur[0])/dur) if prev and t-cur[0] < dur else 1
    return cur[1], (prev[1] if prev else cur[1]), q


def sold_count(t):
    """Chalk tally on the counter front."""
    n = 0
    for k, (x, order) in enumerate(CUPS):
        if t >= cup_pop_time(order):
            n = order
    if t >= 27.12:
        n = 4 + round(83*ease((t-27.25)/2.0)) if t >= 27.25 else 4
    return n


def cup_pop_time(order):
    return 12.86 + (order-1)*.16


# ------------------------------------------------------------------ backdrop
def draw_room(p, t):
    p.rect((-300, -400, 960, 40), C('ceil', t))
    p.rect((-300, 40, 960, 812), C('wall', t))
    for x in range(-300, 960, 44):
        p.rect((x, 40, x+22, 600), C('wall2', t), a=.5)
    p.rect((-300, 600, 960, 812), C('wains', t))
    p.rect((-300, 596, 960, 604), C('trim', t))
    for x in range(-300, 960, 30):
        p.line([(x, 606), (x, 806)], C('wall', t), 1.2, a=.35)
    p.rect((-300, 34, 960, 46), C('trim', t))
    # right side wall (perspective)
    p.poly([(648, 40), (760, -20), (760, 900), (648, 812)], C('dark', t), a=.6)
    p.line([(648, 40), (648, 812)], C('trim', t), 2)
    # floor
    p.rect((-300, 812, 960, 1400), C('floor', t))
    for y in (832, 856, 886, 922, 966, 1020):
        p.line([(-300, y), (960, y)], C('plank', t), 1.4)
    for k in range(-8, 24):
        y0 = 812 + (k % 3)*30
        p.line([(k*52, y0), (k*52-5, y0+30)], C('plank', t), 1.1, a=.6)
    p.rect((-300, 800, 960, 814), C('trim', t))


def draw_door(p, t):
    """Open street door on the back wall, left.  Bright outside."""
    x0, y0, x1, y1 = 52, 452, 150, 812
    st = C('street', t)
    p.rect((x0, y0, x1, y1), st)
    # street: far buildings and a sidewalk
    rnd = random.Random(5)
    x = x0
    while x < x1:
        w = rnd.uniform(14, 26); h = rnd.uniform(60, 150)
        p.rect((x, y1-120-h, min(x1, x+w), y1-120), color(st, '#2a3a48', .35))
        x += w + 2
    p.rect((x0, y1-120, x1, y1), color(st, '#c8c0b0', .45))
    p.rect((x0, y1-60, x1, y1), color(st, '#8a8478', .5))
    p.glow((x0+x1)/2, y1-120, 90, '#fff4d8', .25*(1-.6*gloom(t)))
    # frame + an opened door leaf against the wall
    fr = C('trim', t)
    p.rect((x0-8, y0-10, x1+8, y0), fr)
    p.rect((x0-8, y0, x0, y1), fr); p.rect((x1, y0, x1+8, y1), fr)
    p.poly([(x1+8, y0+4), (x1+40, y0+18), (x1+40, y1-6), (x1+8, y1)], C('wood2', t))
    p.ellipse((x1+30, 640, x1+36, 646), C('metal', t))
    # little "BUKA" sign
    p.rect((x0+22, y0+18, x1-22, y0+42), C('paper', t), radius=3)
    label(p, (x0+x1)/2, y0+30, 'BUKA', 13, C('red', t))


def draw_lamps(p, t):
    on = 1-.55*gloom(t)
    for x, L in ((470, 250), (585, 230)):
        p.line([(x, 40), (x, L)], C('dark', t), 1.6)
        p.path([('M', x-22, L+22), ('Q', x-20, L, x, L), ('Q', x+20, L, x+22, L+22)], C('dark', t))
        p.ellipse((x-9, L+16, x+9, L+30), '#ffe2a0', a=on)
        p.glow(x, L+28, 120, '#ffcf7a', .30*on + .15*warmth(t))


def draw_calendar(p, t):
    x0, y0, x1, y1 = 172, 300, 262, 402
    lab, prev, q = calendar_state(t)
    p.rect((x0+4, y0+6, x1+4, y1+6), '#000000', a=.25)
    p.rect((x0, y0, x1, y1), C('paper', t), radius=4)
    p.rect((x0, y0, x1, y0+24), C('red', t), radius=4)
    p.rect((x0, y0+14, x1, y0+24), C('red', t))
    for k in range(4):
        p.ellipse((x0+12+k*22, y0-5, x0+18+k*22, y0+3), '#4a5468')
    label(p, (x0+x1)/2, y0+62, lab, 22, C('ink', t))
    if q < 1:
        h = (y1-(y0+24))*(1-q)
        lift = math.sin(math.pi*q)*12
        p.poly([(x0, y0+24), (x1, y0+24), (x1+lift*.3, y0+24+h), (x0-lift*.3, y0+24+h)], C('paper', t))
        p.line([(x0-lift*.3, y0+24+h), (x1+lift*.3, y0+24+h)], '#7c8698', 1.2)
    for r in range(2):
        for c in range(6):
            p.rect((x0+10+c*12.5, y1-24+r*10, x0+17+c*12.5, y1-19+r*10), '#8a94a6', a=.45)


def draw_shelf(p, t):
    """Back shelf behind the counter: jars, bean bags, cups."""
    p.rect((420, 520, 640, 530), C('wood2', t))
    p.rect((420, 590, 640, 600), C('wood2', t))
    for k, x in enumerate((432, 462, 492)):
        p.rect((x, 478, x+22, 520), color(C('paper', t), '#88a0a8', .5), radius=4, a=.85)
        p.rect((x+2, 496, x+20, 518), C('wood', t), radius=3)
    for k, x in enumerate((530, 566, 602)):
        p.path([('M', x, 590), ('L', x+4, 548), ('Q', x+14, 540, x+24, 548), ('L', x+28, 590)], C('wood3', t))
        p.rect((x+7, 560, x+21, 572), C('paper', t), a=.8)
    for x in (440, 458, 476, 494):
        cup(p, x, 520, C('cup', t), .8)


def draw_sign(p, t):
    """KOPI BUDI banner: drops on its strings at 1.30, swings, settles."""
    drop = smooth((t-1.30)/.24)
    if drop <= 0:
        return
    sw = math.exp(-max(0, t-1.54)*3.2)*math.sin(max(0, t-1.54)*11)*5*(t > 1.54)
    y = mix(240, 392, drop)
    x0, x1 = 430, 612
    cx = (x0+x1)/2
    for sx in (x0+16, x1-16):
        p.line([(sx, 40), (sx+sw*.4, y)], C('dark', t), 1.4)
    a = math.radians(sw)
    def tr(dx, dy):
        return (cx+dx*math.cos(a)-dy*math.sin(a), y+28+dx*math.sin(a)+dy*math.cos(a))
    p.poly([tr(-92, -28), tr(92, -28), tr(92, 28), tr(-92, 28)], C('wood', t))
    p.poly([tr(-86, -22), tr(86, -22), tr(86, 22), tr(-86, 22)], C('wood3', t))
    px, py = tr(0, 1)
    label(p, px, py, 'KOPI BUDI', 26, '#fff4df')


def draw_logo(p, cx, cy, r, prog, t, a=1.):
    """Budi's logo: ring, cup, steam, a 'B'.  prog 0..1 builds it."""
    if prog <= 0:
        return
    ring = clamp(prog/.35)
    n = max(2, int(36*ring))
    pts = [(cx+r*math.cos(-math.pi/2+k/35*math.tau), cy+r*math.sin(-math.pi/2+k/35*math.tau)) for k in range(n)]
    p.ellipse((cx-r, cy-r, cx+r, cy+r), '#2a1a12', a=a*ring)
    p.line(pts, '#f4bd35', max(1.2, r*.12), a=a)
    c = clamp((prog-.35)/.35)
    if c > 0:
        s = r*.5
        p.path([('M', cx-s, cy-s*.2), ('L', cx+s*.8, cy-s*.2), ('Q', cx+s*.7, cy+s*1.1, cx-s*.1, cy+s*1.1),
                ('Q', cx-s*.9, cy+s*1.1, cx-s, cy-s*.2)], '#f2efe6', a=a*c)
        p.line([(cx+s*.75, cy), (cx+s*1.15, cy+s*.15), (cx+s*.7, cy+s*.55)], '#f2efe6', max(1, r*.07), a=a*c)
    st = clamp((prog-.7)/.3)
    if st > 0:
        for k in (-1, 0, 1):
            x = cx + k*r*.22
            p.line([(x, cy-r*.22), (x+r*.08, cy-r*.38), (x, cy-r*.55)], '#f4bd35', max(1, r*.06), a=a*st)


def draw_posters(p, t):
    """Logo prints pinned up over the days."""
    items = [(5.05, 330, 330, 30, -4), (9.95, 356, 450, 24, 6), (10.0, 292, 470, 20, -8), (10.05, 620, 300, 18, 5)]
    for t0, x, y, r, rot in items:
        q = smooth((t-t0)/.22)
        if q <= 0:
            continue
        s = mix(1.3, 1, q)
        w = (r+10)*s
        p.rect((x-w+3, y-w+5, x+w+3, y+w+5), '#000000', a=.22*q)
        p.rect((x-w, y-w, x+w, y+w), C('paper', t), a=q)
        draw_logo(p, x, y, r*s*.85, 1, t, a=q)
        p.ellipse((x-2.5, y-w-1, x+2.5, y-w+4), C('red', t), a=q)


def draw_counter(p, t, front=True):
    x0, top, x1, floor = COUNTER
    if not front:
        # back edge of the top only (drawn behind Budi)
        p.rect((x0, top-2, x1, top+4), C('wood2', t))
        return
    p.rect((x0-6, top, x1+6, top+12), C('wood3', t), radius=3)
    p.rect((x0, top+12, x1, floor), C('wood', t))
    for x in range(int(x0)+14, int(x1), 26):
        p.line([(x, top+18), (x, floor-6)], C('wood2', t), 1.4, a=.55)
    p.rect((x0, floor-8, x1, floor), C('wood2', t))
    # chalk tally board hanging on the counter front
    bx0, by0, bx1, by1 = 470, 728, 590, 792
    p.rect((bx0, by0, bx1, by1), C('wood2', t), radius=4)
    p.rect((bx0+5, by0+5, bx1-5, by1-5), C('chalk', t), radius=3)
    label(p, (bx0+bx1)/2, by0+20, 'TERJUAL', 12, '#cfd8d0')
    n = sold_count(t)
    pop = 0
    for k in range(1, 4):
        if 0 <= t-cup_pop_time(k) < .25:
            pop = math.sin(math.pi*(t-cup_pop_time(k))/.25)
    if 0 <= t-27.12 < .3:
        pop = math.sin(math.pi*(t-27.12)/.3)
    big = 26*(1+.25*pop)
    col = '#ffffff' if n <= 3 else color('#ffffff', '#ffd35a', clamp((n-4)/20))
    label(p, (bx0+bx1)/2, by0+44, str(n), round(big), col)


def draw_espresso(p, t):
    x0, y0, x1, y1 = 562, 624, 610, 690
    p.rect((x0, y0, x1, y1), C('metal', t), radius=5)
    p.rect((x0+4, y0+6, x1-4, y0+20), C('dark', t), radius=3)
    p.rect((x0+16, y0+30, x1-16, y0+38), C('dark', t))
    p.ellipse((x0+8, y0+9, x0+14, y0+15), '#ff6a4a')
    p.rect((x0+6, y1-8, x1-6, y1), C('dark', t))


def cup(p, x, y, c, s=1., a=1.):
    """Takeaway cup standing with its base at (x, y)."""
    w0, w1, h = 6*s, 7.6*s, 16*s
    p.poly([(x-w0, y), (x+w0, y), (x+w1, y-h), (x-w1, y-h)], c, a=a)
    p.rect((x-w1-1, y-h-3*s, x+w1+1, y-h), '#3b2a20', radius=1, a=a)
    p.rect((x-w0-.2, y-h*.62, x+w0+.2, y-h*.32), '#8a5a36', a=a)


def draw_laptop(p, t, logo_prog, glow=1.):
    """Laptop on the counter, screen turned 3/4 toward the viewer."""
    bx, by = 452, 690
    p.poly([(bx, by), (bx+46, by), (bx+42, by-4), (bx+4, by-4)], C('metal', t))
    # screen
    sx0, sy0, sx1, sy1 = bx+2, by-44, bx+42, by-5
    p.poly([(sx0, sy1), (sx1, sy1), (sx1+3, sy0), (sx0-3, sy0)], C('dark', t))
    p.poly([(sx0+3, sy1-3), (sx1-3, sy1-3), (sx1, sy0+3), (sx0, sy0+3)], '#dfe9ee')
    if glow > 0:
        p.glow((sx0+sx1)/2, (sy0+sy1)/2, 40, '#bfe8ff', .25*glow)
    draw_logo(p, (sx0+sx1)/2, (sy0+sy1)/2+1, 13, logo_prog, t)


def ring_light(t):
    """(base_x, angle_deg, alpha, on) — stands behind the counter, falls at 24.32."""
    if t < 7.86:
        return None
    a = smooth((t-7.86)/.3)
    if t < 24.32:
        return 612, 0., a, 1.
    q = clamp((t-24.32)/.55)
    ang = 95*q*q
    on = 1-clamp((t-24.32)/.12)
    return 612, ang, 1-clamp((t-24.95)/.08), on


def draw_ring_light(p, t):
    r = ring_light(t)
    if not r:
        return
    x, ang, a, on = r
    base = (x, SOLE-110)          # stands on the floor behind the counter (hidden part)
    rad = math.radians(ang)
    def tr(dx, dy):
        return (base[0]+dx*math.cos(rad)-dy*math.sin(rad), base[1]+dx*math.sin(rad)+dy*math.cos(rad))
    rise = mix(40, 0, smooth((t-7.86)/.3))
    top = tr(0, -150+rise)
    p.line([tr(0, 0), top], C('dark', t), 3, a=a)
    cx, cy = top[0], top[1]-26
    if on > 0:
        p.glow(cx, cy, 70, '#f2f8ff', .35*on*a)
    pts = [(cx+26*math.cos(k/30*math.tau), cy+26*math.sin(k/30*math.tau)) for k in range(31)]
    p.line(pts, C('dark', t), 7, a=a)
    p.line(pts, color('#5a6670', '#fbfdff', on), 4, a=a)
    # phone on the ring
    p.rect((cx-5, cy-9, cx+5, cy+9), '#0a0d12', radius=2, a=a)


def draw_tripod_flash(p, t):
    """Small phone-on-tripod at the left of the counter during the photo shoot."""
    q = smooth((t-7.86)/.25)*(1-smooth((t-9.75)/.25))
    if q <= 0:
        return
    x = 368
    p.line([(x, 700), (x-14, 826)], C('dark', t), 2, a=q)
    p.line([(x, 700), (x+14, 826)], C('dark', t), 2, a=q)
    p.line([(x, 700), (x, 826)], C('dark', t), 2, a=q)
    p.rect((x-7, 682, x+7, 702), '#0a0d12', radius=2, a=q)
    for ft in (8.60, 9.24):
        age = t-ft
        if 0 <= age < .25:
            p.glow(x, 690, 120, '#ffffff', .9*(1-age/.25)*q)


def label(p, x, y, text, size, fill):
    s = round(size*p.scale*p.zoom)
    spr = _label(text, s, rgb(fill))
    px, py = p.p((x, y))
    p.im.paste(spr, (round(px-spr.width/2), round(py-spr.height/2)), spr)


@lru_cache(maxsize=512)
def _label(text, s, ink):
    from drawing import font
    from PIL import Image, ImageDraw
    f = font(max(1, s))
    w = int(f.getlength(text))+8; asc, desc = f.getmetrics()
    im = Image.new('RGBA', (w, asc+desc+4))
    ImageDraw.Draw(im).text((4, 2), text, font=f, fill=(*ink, 255))
    return im.crop(im.getbbox()) if im.getbbox() else im
