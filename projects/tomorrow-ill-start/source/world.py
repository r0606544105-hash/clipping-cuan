"""Bedroom set, props and environment for "Tomorrow I'll Start".

World units: the native B10 540-wide stage, extended to a 760-wide room so
close-ups never leave the set.  The wide shot shows x 10..630.
"""
import math
import random
from functools import lru_cache

from drawing import Painter, clamp, ease, mix, rgb, color
from rig import SOLE, smooth

# ------------------------------------------------------------------ timing
def window_states():
    # (start, state).  Each change cross-fades over FADE seconds.
    return [(-9, 'night'), (8.30, 'day'), (8.95, 'night'), (9.45, 'rain'),
            (10.35, 'snow'), (11.25, 'sun'), (12.15, 'night'), (17.20, 'dawn')]

FADE = .30
SKY = {
    'night': ('#0a1330', '#1a2a52', 0.0),
    'day':   ('#5f93c4', '#b9d6ea', 0.80),
    'rain':  ('#323e54', '#56657d', 0.38),
    'snow':  ('#7c8ea6', '#c3cfdc', 0.62),
    'sun':   ('#4f8fcf', '#cfe4f0', 0.95),
    'dawn':  ('#6f8fc2', '#ffc46a', 0.70),
}


def sky_mix(t):
    """Weights for the current window state(s)."""
    st = window_states()
    w = {}
    cur = st[0][1]
    for i, (start, name) in enumerate(st):
        if t < start:
            break
        fade = 1.0 if name == 'dawn' else FADE
        q = smooth((t-start)/fade)
        prev = cur
        cur = name
        w = {prev: 1-q, name: q} if prev != name else {name: 1}
    if not w:
        w = {cur: 1}
    return w


def daylight(t):
    return sum(SKY[k][2]*v for k, v in sky_mix(t).items() if k != 'dawn')


def warmth(t):
    return smooth((t-17.25)/1.15)


# ------------------------------------------------------------------ palette
PAL = {
    # name: (night, day-lit, warm sunrise)
    'ceil':   ('#0d1424', '#26344c', '#3a2a22'),
    'wall':   ('#17233b', '#3b5274', '#6a4a36'),
    'wall2':  ('#1a2742', '#40587a', '#71503a'),
    'trim':   ('#22304c', '#4c6386', '#83603f'),
    'floor':  ('#121a28', '#2c3a52', '#4b3324'),
    'plank':  ('#0d1420', '#223047', '#3e2a1d'),
    'rug':    ('#1c2c45', '#3a5274', '#7a4d38'),
    'wood':   ('#2b3046', '#55607c', '#8a5a36'),
    'wood2':  ('#222638', '#454f69', '#6f4529'),
    'blank':  ('#22406a', '#3d6898', '#a0603e'),
    'blank2': ('#1b3456', '#325a86', '#874c30'),
    'pillow': ('#93a3bd', '#c6d2e3', '#f3d6b0'),
    'frame':  ('#2a3856', '#5a7092', '#8c6440'),
    'side':   ('#101a2e', '#2e4262', '#553a2a'),
    'guitar': ('#8a6a52', '#b08462', '#e0974a'),
    'guitar2':('#5c4434', '#7c5a40', '#a9612b'),
    'paper':  ('#c8d2df', '#e8eef5', '#fff0d6'),
    'ink':    ('#18233a', '#18233a', '#4a2a18'),
    'tv':     ('#0b0f18', '#151c28', '#22170f'),
    'pot':    ('#6c4c44', '#9a6a55', '#c9713f'),
}


def C(name, t):
    n, d, w = PAL[name]
    return color(color(n, d, daylight(t)*.75), w, warmth(t))


# ------------------------------------------------------------------ calendar
def calendar_flips():
    flips = [(0.0, 'DAY 1'), (3.00, 'DAY 2'), (5.05, 'DAY 3'), (5.11, 'DAY 4'), (5.17, 'DAY 5')]
    for k in range(12):
        flips.append((6.60+k*.045, f'DAY {6+k}'))
    # Time passes: pages flutter; the large readable unit becomes the year.
    t = 8.05; k = 0
    while t < 12.9:
        year = 2026 if t < 9.65 else (2035 if t < 11.30 else 2050)
        flips.append((t, str(year)))
        t += .085 if t < 11.3 else .11
    return flips

FLIPS = calendar_flips()


def calendar_state(t):
    cur = FLIPS[0]; prev = None
    for f in FLIPS:
        if t >= f[0]:
            prev, cur = cur, f
    nxt = [f for f in FLIPS if f[0] > cur[0]]
    gap = (nxt[0][0]-cur[0]) if nxt else 1
    dur = min(.14, gap*.85)
    q = clamp((t-cur[0])/dur) if prev and t-cur[0] < dur else 1
    return cur[1], (prev[1] if prev else cur[1]), q


def year_label(t):
    return '2026' if t < 9.65 else ('2035' if t < 11.30 else '2050')


# ------------------------------------------------------------------ guitar
def guitar_points(origin, angle):
    a = math.radians(angle)
    ca, sa = math.cos(a), math.sin(a)

    def tr(x, y):
        return (origin[0] + x*ca - y*sa, origin[1] + x*sa + y*ca)
    return tr


def draw_guitar(p, t, origin, angle, dust=0., pluck=None):
    """Local frame: lower bout centre at (0,0); neck runs along -y."""
    tr = guitar_points(origin, angle)
    body = C('guitar', t); edge = C('guitar2', t)
    s = 1.0
    # body outline via sampled ellipses
    def blob(cx, cy, rx, ry, fill):
        pts = [tr(cx+rx*math.cos(k/24*math.tau), cy+ry*math.sin(k/24*math.tau)) for k in range(24)]
        p.poly(pts, fill)
    blob(0, 0, 37, 36, edge)
    blob(0, -46, 29, 28, edge)
    blob(0, 0, 34, 33, body)
    blob(0, -46, 26, 25, body)
    p.poly([tr(-24, -20), tr(24, -20), tr(20, -30), tr(-20, -30)], body)
    blob(0, -30, 10, 10, '#1a1210')
    # bridge and neck
    p.poly([tr(-11, 12), tr(11, 12), tr(11, 17), tr(-11, 17)], '#2a1a12')
    p.poly([tr(-6, -66), tr(6, -66), tr(5.4, -158), tr(-5.4, -158)], '#3b2a20')
    p.poly([tr(-8, -158), tr(8, -158), tr(9, -184), tr(-9, -184)], '#2c1f17')
    for k in range(6):
        y = -78 - k*14
        p.line([tr(-5, y), tr(5, y)], '#a8a090', .6, a=.5)
    for k in range(6):
        x0 = -3.75 + k*1.5
        wob = 0
        if pluck is not None and k == 0:
            age = t - pluck
            if 0 <= age < 1.1:
                wob = 2.2*math.exp(-age*3.2)*math.sin(age*90)
        pts = []
        for j in range(9):
            q = j/8
            y = mix(14, -158, q)
            pts.append(tr(x0 + wob*math.sin(math.pi*q), y))
        p.line(pts, '#e8e2d2', .55 if k else .8, a=.85 if k == 0 else .55)
    for k in range(3):
        for sx in (-10, 10):
            cx, cy = tr(sx, -162-k*7)
            p.ellipse((cx-2, cy-2, cx+2, cy+2), '#c8c0a8', a=.7)
    if dust > 0:
        rnd = random.Random(7)
        for k in range(150):
            if k/150 > dust:
                break
            q = rnd.random()
            if q < .65:
                ang = rnd.random()*math.tau; r = rnd.random()**.5
                cx, cy, rx, ry = (0, 0, 32, 31) if rnd.random() < .6 else (0, -46, 24, 23)
                x, y = cx + rx*r*math.cos(ang), cy + ry*r*math.sin(ang)
            else:
                x, y = rnd.uniform(-5, 5), rnd.uniform(-180, -66)
            px, py = tr(x, y)
            r0 = rnd.uniform(.7, 1.8)
            p.ellipse((px-r0, py-r0, px+r0, py+r0), '#b8bcc0', a=.55*min(1, dust*1.5))
        # dull grey film
        p.poly([tr(37*math.cos(k/20*math.tau), 36*math.sin(k/20*math.tau)) for k in range(20)], '#8a9098', a=.33*dust)
        p.poly([tr(29*math.cos(k/20*math.tau), -46+28*math.sin(k/20*math.tau)) for k in range(20)], '#8a9098', a=.33*dust)
    return tr


# ------------------------------------------------------------------ backdrop
def draw_room(p, t, lamp=1.):
    # ceiling / walls
    p.rect((-200, -400, 900, 40), C('ceil', t))
    p.rect((-200, 40, 900, 812), C('wall', t))
    for x in range(-200, 900, 38):
        p.rect((x, 40, x+19, 812), C('wall2', t), a=.55)
    p.rect((-200, 34, 900, 46), C('trim', t))
    # corner and side wall at right
    p.poly([(648, 40), (760, -20), (760, 900), (648, 812)], C('side', t))
    p.line([(648, 40), (648, 812)], C('trim', t), 2)
    # floor
    p.rect((-200, 812, 900, 1300), C('floor', t))
    for k, y in enumerate((830, 852, 880, 914, 956, 1010)):
        p.line([(-200, y), (900, y)], C('plank', t), 1.4)
    for k in range(-6, 22):
        y0 = 812 + (k % 3)*30
        p.line([(k*55, y0), (k*55-4, y0+30)], C('plank', t), 1.1, a=.6)
    p.rect((-200, 800, 900, 814), C('trim', t))
    # rug
    p.path([('M', 300, 846), ('L', 560, 846), ('Q', 590, 862, 560, 878), ('L', 300, 878), ('Q', 270, 862, 300, 846)], C('rug', t), a=.9)
    p.line([(310, 852), (550, 852)], C('wall2', t), 1, a=.6)


def draw_window(p, t):
    x0, y0, x1, y1 = 92, 200, 282, 560
    w = sky_mix(t)
    # sky gradient (blend of state gradients)
    for i in range(14):
        q = i/13
        cs = [color(SKY[k][0], SKY[k][1], q) for k in w]
        c = tuple(round(sum(cc[j]*v for cc, v in zip(cs, w.values()))) for j in range(3))
        ya = mix(y0, y1, i/14); yb = mix(y0, y1, (i+1)/14)
        p.rect((x0, ya, x1, yb+1), c)
    night = w.get('night', 0)
    dawn = w.get('dawn', 0)
    # stars + moon
    if night > 0:
        rnd = random.Random(3)
        for k in range(16):
            sx, sy = rnd.uniform(x0+6, x1-6), rnd.uniform(y0+6, y0+120)
            tw = .55+.45*math.sin(t*3+k)
            p.ellipse((sx-1, sy-1, sx+1, sy+1), '#e6f2ff', a=night*tw*.8)
        p.glow(232, 352, 46, '#9fe8ff', .35*night)
        p.ellipse((219, 339, 245, 365), '#e8f6ff', a=night)
        p.ellipse((227, 335, 251, 361), color(SKY['night'][0], SKY['night'][1], .15), a=night*.92)
    sun = w.get('day', 0) + w.get('sun', 0)
    if sun > 0:
        p.glow(150, 350, 52, '#fff6d8', .45*sun)
        p.ellipse((138, 338, 162, 362), '#fffbe8', a=sun)
    if dawn > 0:
        sy = mix(560, 430, smooth((t-17.2)/2.4))
        p.glow(200, sy, 120, '#ffcf70', .75*dawn)
        p.ellipse((178, sy-22, 222, sy+22), '#fff1c2', a=dawn)
    # city silhouette
    rnd = random.Random(11)
    x = x0
    city = color(color('#0e1730', '#5d7896', daylight(t)), '#6a4a5a', dawn)
    while x < x1:
        bw = rnd.uniform(16, 30); bh = rnd.uniform(40, 120)
        p.rect((x, y1-bh, min(x1, x+bw), y1), city)
        if night > .1 or dawn > 0:
            for wy in range(int(y1-bh+8), int(y1-6), 12):
                for wx in range(int(x+4), int(min(x1, x+bw)-4), 8):
                    if rnd.random() < .35:
                        p.rect((wx, wy, wx+3, wy+4), '#ffd98a', a=.55*max(night, dawn*.4))
        x += bw + rnd.uniform(1, 4)
    # weather
    rain = w.get('rain', 0)
    if rain > 0:
        for k in range(60):
            rx = x0 + (k*37.3 + t*90) % (x1-x0)
            ry = y0 + ((k*53.1 + t*900) % (y1-y0+30)) - 30
            p.line([(rx, ry), (rx-3, ry+16)], '#b7c8dc', 1.0, a=.55*rain)
        for k in range(12):
            dx = x0 + (k*29.7) % (x1-x0); dy = y0 + ((k*41 + t*40) % (y1-y0))
            p.ellipse((dx-2, dy-2.6, dx+2, dy+2.6), '#c9d7e6', a=.45*rain)
    snow = w.get('snow', 0)
    if snow > 0:
        for k in range(46):
            sx = x0 + (k*31.7 + 10*math.sin(t*2+k)) % (x1-x0)
            sy = y0 + ((k*47.3 + t*70) % (y1-y0))
            r = 1.4 + (k % 3)*.7
            p.ellipse((sx-r, sy-r, sx+r, sy+r), '#ffffff', a=.85*snow)
    # frame and mullions
    fr = C('frame', t)
    p.rect((x0-10, y0-10, x1+10, y0), fr); p.rect((x0-10, y1, x1+10, y1+8), fr)
    p.rect((x0-10, y0, x0, y1), fr); p.rect((x1, y0, x1+10, y1), fr)
    p.rect(((x0+x1)/2-3, y0, (x0+x1)/2+3, y1), fr)
    p.rect((x0, (y0+y1)/2-3, x1, (y0+y1)/2+3), fr)
    # sill
    p.rect((x0-22, y1+6, x1+22, y1+16), C('trim', t))
    p.rect((x0-16, y1+16, x1+16, y1+22), C('wood2', t))
    if snow > .2 or (10.5 < t < 12.2):
        # snow left on the outside ledge
        amt = clamp((t-10.5)/.6)*(1-clamp((t-11.6)/.6))
        p.rect((x0, y1-4*amt, x1, y1), '#eef4fa', a=.9*amt)


def light_beam(p, t):
    """Moon/sun shaft through the window; warm at the end."""
    w = sky_mix(t)
    night = w.get('night', 0)
    dawn = warmth(t)
    day = daylight(t)
    c = color(color('#7fe4ff', '#e8f4ff', day), '#ffc15a', dawn)
    a = .085*night + .06*day + .22*dawn
    p.poly([(92, 200), (282, 200), (540, 840), (230, 900)], c, a=a*.55)
    p.poly([(120, 240), (250, 240), (480, 840), (270, 880)], c, a=a*.45)


def draw_calendar(p, t):
    x0, y0, x1, y1 = 330, 250, 446, 380
    label, prev, q = calendar_state(t)
    p.rect((x0+4, y0+6, x1+4, y1+6), '#000000', a=.25)
    p.rect((x0, y0, x1, y1), C('paper', t), radius=4)
    p.rect((x0, y0, x1, y0+28), '#b8473e' if warmth(t) < .5 else '#c9563c', radius=4)
    p.rect((x0, y0+18, x1, y0+28), '#b8473e')
    for k in range(5):
        p.ellipse((x0+14+k*22, y0-5, x0+20+k*22, y0+3), '#4a5468')
    small = label.startswith('DAY')
    draw_label(p, (x0+x1)/2, y0+78, label, small, t)
    # turning page: the previous page lifts up and away from the bottom edge.
    if q < 1:
        h = (y1-(y0+28))*(1-q)
        lift = math.sin(math.pi*q)*14
        p.poly([(x0, y0+28), (x1, y0+28), (x1+lift*.3, y0+28+h), (x0-lift*.3, y0+28+h)], C('paper', t))
        p.line([(x0-lift*.3, y0+28+h), (x1+lift*.3, y0+28+h)], '#7c8698', 1.2)
        if h > 40:
            draw_label(p, (x0+x1)/2, y0+28+h*.55, prev, prev.startswith('DAY'), t, squash=h/(y1-y0-28))
    # grid of tiny days under the label (texture)
    for r in range(2):
        for c in range(7):
            p.rect((x0+12+c*14, y1-28+r*11, x0+20+c*14, y1-22+r*11), '#8a94a6', a=.45)


def draw_label(p, x, y, text, small, t, squash=1.):
    from drawing import font
    from PIL import Image, ImageDraw
    size = 30 if small else 34
    s = round(size*p.scale*p.zoom)
    key = (text, s, C('ink', t))
    spr = _label(*key)
    if squash < 1:
        spr = spr.resize((spr.width, max(1, round(spr.height*squash))))
    px, py = p.p((x, y))
    p.im.paste(spr, (round(px-spr.width/2), round(py-spr.height/2)), spr)


@lru_cache(maxsize=256)
def _label(text, s, ink):
    from drawing import font
    from PIL import Image, ImageDraw
    f = font(s)
    w = int(f.getlength(text))+8; asc, desc = f.getmetrics()
    im = Image.new('RGBA', (w, asc+desc+4))
    ImageDraw.Draw(im).text((4, 2), text, font=f, fill=(*ink, 255))
    return im.crop(im.getbbox())


def clock_angles(t):
    """Minute/hour hand angles (deg).  Normal crawl; spins during time jumps."""
    def minutes(t):
        m = 23*60 + 10 + t*2            # a real night: barely moving
        # scene 2 jumps: each new day advances a day, flips blur the hands
        for start, n in ((3.0, 1), (5.05, 3), (6.6, 12)):
            m += 1440*n*smooth((t-start)/(.35 if n == 1 else .5))
        # scene 3: accelerating spin, then it settles at night
        if t > 8.0:
            u = clamp((t-8.0)/5.0)
            m += 60*5.0*(2*u + 8*u**3/3)   # 2 -> 10 revolutions per second
        return m
    m = minutes(t)
    return (m % 60)*6 - 90, (m/60 % 12)*30 - 90


def draw_clock(p, t):
    cx, cy, r = 552, 262, 34
    p.ellipse((cx-r-4, cy-r-4, cx+r+4, cy+r+4), C('frame', t))
    p.ellipse((cx-r, cy-r, cx+r, cy+r), C('paper', t))
    for k in range(12):
        a = math.radians(k*30)
        p.line([(cx+math.cos(a)*(r-6), cy+math.sin(a)*(r-6)), (cx+math.cos(a)*(r-2), cy+math.sin(a)*(r-2))], '#3a4458', 1.4)
    mn, hr = clock_angles(t)
    mn2, _ = clock_angles(t-1/60)
    spin = abs(((mn-mn2)+180) % 360 - 180)
    if spin > 25:
        # motion-blurred minute sweep
        for k in range(8):
            a = math.radians(mn - k*min(spin, 300)/8)
            p.line([(cx, cy), (cx+math.cos(a)*(r-8), cy+math.sin(a)*(r-8))], '#3a4458', 1.6, a=.35*(1-k/8))
    a = math.radians(mn)
    p.line([(cx, cy), (cx+math.cos(a)*(r-8), cy+math.sin(a)*(r-8))], '#1c2333', 2.2)
    a = math.radians(hr)
    p.line([(cx, cy), (cx+math.cos(a)*(r-17), cy+math.sin(a)*(r-17))], '#1c2333', 3.2)
    p.ellipse((cx-3, cy-3, cx+3, cy+3), '#b8473e')


def plant_state(t):
    grow = .18 + .82*smooth((t-8.25)/2.4)
    bloom = smooth((t-10.35)/.8)
    wilt = smooth((t-11.45)/1.5)
    sprout = smooth((t-19.0)/.8)
    return grow, bloom, wilt, sprout


def draw_plant(p, t):
    x, y = 232, 566
    grow, bloom, wilt, sprout = plant_state(t)
    green = color('#3f8a5a', '#7a6a3a', wilt)
    sway = 2*math.sin(t*1.7)*(1-wilt) + (3 if 9.45 < t < 11.25 else 0)*math.sin(t*6)
    h = 70*grow*(1-.35*wilt)
    top = (x + sway + 22*wilt, y-10-h + 18*wilt*grow)
    p.line([(x, y-10), ((x+top[0])/2+6*wilt, (y-10+top[1])/2), top], green, 2.6)
    for k in range(int(2+4*grow)):
        q = (k+1)/(2+4*grow+1)
        lx = mix(x, top[0], q); ly = mix(y-10, top[1], q)
        side = 1 if k % 2 else -1
        droop = 14*wilt
        p.path([('M', lx, ly), ('Q', lx+side*10, ly-8+droop*.4, lx+side*20, ly-2+droop), ('Q', lx+side*10, ly+4+droop*.3, lx, ly)], green)
    if bloom > 0:
        bc = color(color('#ff8fa8', '#f0b8c4', 0), '#8a6a5a', wilt)
        rr = 9*bloom*(1-.4*wilt)
        for k in range(5):
            a = k/5*math.tau + .4
            fx, fy = top[0]+math.cos(a)*rr*.8, top[1]+math.sin(a)*rr*.8 + 6*wilt
            p.ellipse((fx-rr*.55, fy-rr*.55, fx+rr*.55, fy+rr*.55), bc)
        p.ellipse((top[0]-3, top[1]-3+6*wilt, top[0]+3, top[1]+3+6*wilt), '#ffd36a')
        # fallen petals on the sill
        if wilt > .3:
            for k in range(3):
                px = x + 14 + k*9; pa = clamp((wilt-.3-k*.15)/.3)
                p.ellipse((px-3, y-2, px+3, y+1), bc, a=pa)
    if sprout > 0:
        sx = x - 8
        p.line([(sx, y-10), (sx, y-10-12*sprout)], '#6fd08a', 2)
        tx, ty = sx, y-10-12*sprout
        for side in (-1, 1):
            p.path([('M', tx, ty), ('Q', tx+side*5*sprout, ty-7*sprout, tx+side*10*sprout, ty-3*sprout),
                    ('Q', tx+side*5*sprout, ty+2*sprout, tx, ty)], '#7ee39a')
    # pot
    p.poly([(x-17, y-12), (x+17, y-12), (x+13, y+6), (x-13, y+6)], C('pot', t))
    p.rect((x-19, y-15, x+19, y-9), C('pot', t))
    p.ellipse((x-15, y-15, x+15, y-10), '#2a1d18')


def draw_tv(p, t, on, flicker):
    x0, y0, x1, y1 = 462, 452, 562, 514
    p.rect(((x0+x1)/2-6, y1, (x0+x1)/2+6, y1+14), C('trim', t))
    p.rect((x0-4, y0-4, x1+4, y1+4), '#05070c', radius=3)
    p.rect((x0, y0, x1, y1), C('tv', t))
    if on > 0:
        rnd = random.Random(int(t*12))
        cols = ['#5fd4ff', '#ff7aa8', '#ffd86a', '#8affc1', '#b48cff']
        for k in range(6):
            bx = x0 + rnd.uniform(0, 70); by = y0 + rnd.uniform(0, 40)
            p.rect((bx, by, min(x1, bx+rnd.uniform(15, 40)), min(y1, by+rnd.uniform(10, 25))), rnd.choice(cols), a=.75*on)
        p.rect((x0, y0, x1, y1), '#c8f4ff', a=.25*on*flicker)
        p.glow((x0+x1)/2, y1+50, 170, '#7fdcff', .20*on*(.7+.3*flicker))


def draw_bed(p, t, front=False):
    if not front:
        # headboard, frame, pillows, mattress
        p.rect((50, 600, 68, 826), C('wood', t), radius=4)
        p.rect((46, 594, 72, 606), C('wood2', t), radius=3)
        p.rect((60, 726, 306, 770), C('wood', t))
        p.rect((60, 766, 306, 772), C('wood2', t))
        p.rect((70, 770, 82, 826), C('wood2', t)); p.rect((286, 770, 298, 826), C('wood2', t))
        p.rect((66, 704, 304, 730), C('pillow', t), radius=8)
        p.path([('M', 70, 690), ('Q', 66, 640, 104, 640), ('Q', 150, 642, 150, 690), ('L', 150, 706), ('L', 70, 706)], C('pillow', t))
        p.path([('M', 76, 706), ('Q', 76, 668, 120, 664), ('Q', 160, 666, 160, 706)], color(C('pillow', t), '#ffffff', .15))
    else:
        # blanket draped over the near side (in front of the sitter's legs when lying)
        p.path([('M', 150, 714), ('Q', 230, 704, 306, 712), ('L', 312, 760), ('Q', 230, 770, 150, 764)], C('blank', t))
        p.path([('M', 150, 740), ('Q', 230, 732, 309, 738)], C('blank2', t), None)
        p.line([(150, 740), (230, 734), (309, 738)], C('blank2', t), 1.5)


def draw_stool(p, t):
    p.rect((428, 744, 486, 754), C('wood', t), radius=3)
    p.line([(436, 754), (430, 826)], C('wood2', t), 5)
    p.line([(478, 754), (484, 826)], C('wood2', t), 5)
    p.line([(433, 796), (481, 796)], C('wood2', t), 3)


def cobweb(p, t, amount, tr):
    if amount <= 0:
        return
    hx, hy = tr(0, -180)
    corner = (648, 520)
    c = '#c9d2dc'
    p.line([(hx, hy), corner], c, .7, a=.55*amount)
    p.line([(hx, hy), (648, 610)], c, .7, a=.5*amount)
    p.line([(hx+2, hy+30), (648, 660)], c, .6, a=.45*amount)
    for k in range(1, 4):
        q = k/4
        a = point2((hx, hy), corner, q); b = point2((hx, hy), (648, 610), q); d = point2((hx+2, hy+30), (648, 660), q)
        p.line([a, ((a[0]+b[0])/2-2, (a[1]+b[1])/2+2), b, d], c, .5, a=.4*amount)


def point2(a, b, q):
    return (mix(a[0], b[0], q), mix(a[1], b[1], q))
