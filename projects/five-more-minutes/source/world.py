"""Bedroom set, alarm clock, window and the elevated train line for "Five More Minutes".

World units follow the B10 540-wide stage.  The wide shot shows roughly x 34..602.
Layout: nightstand + alarm clock (left), bed, big window over the foot of the bed
that looks onto an elevated station platform where the morning train stops.
"""
import math
import random
from functools import lru_cache

from drawing import clamp, mix, rgb, color
from rig import SOLE, smooth

# ------------------------------------------------------------------ geometry
WIN = (400, 196, 580, 540)            # glass area x0, y0, x1, y1
CLOCK = (96, 721)                     # centre of the alarm clock body
SNOOZE = (96, 694)                    # snooze bar on top of the clock
TRACK_Y = 470                         # rail level seen through the window
CAR_LEN, CAR_GAP, CARS = 118, 6, 3
TRAIN_LEN = CARS*CAR_LEN + (CARS-1)*CAR_GAP

# ------------------------------------------------------------------ sky / time of day
# (start, state, fade seconds).  A fade of 0 is a hard cut.
STATES = [(-9, 'dawn', 0), (3.50, 'day', .35), (6.00, 'dawn', 0), (7.10, 'day', .35),
          (8.00, 'night', .25)]
MONTAGE_SKY = ['dawn', 'day', 'rain', 'night', 'snow', 'day', 'dusk', 'night', 'day', 'rain',
               'night', 'snow', 'dusk', 'night', 'day', 'night', 'dusk', 'night']


def slap_times():
    """Montage snoozes: each slap is a jump in time.  They come faster and faster."""
    out = []
    t = 8.22
    gap = .62
    while t < 12.35:
        out.append(round(t, 3))
        t += gap
        gap = max(.17, gap*.82)
    return out


MONTAGE_SLAPS = slap_times()
for _i, _t in enumerate(MONTAGE_SLAPS):
    STATES.append((_t + .03, MONTAGE_SKY[_i % len(MONTAGE_SKY)], .12))
STATES += [(12.70, 'dusk', .4), (14.20, 'night', 1.2), (17.05, 'dawn', 0), (17.55, 'sunrise', 1.3)]
STATES.sort(key=lambda s: s[0])

SKY = {
    # top, horizon, daylight
    'night':   ('#081129', '#1a2a52', 0.0),
    'dawn':    ('#16264a', '#5a6f9c', 0.30),
    'day':     ('#5f93c4', '#c3dcee', 0.85),
    'rain':    ('#323e54', '#56657d', 0.40),
    'snow':    ('#7c8ea6', '#c9d4e0', 0.62),
    'dusk':    ('#2b2a55', '#d98a6a', 0.35),
    'sunrise': ('#7d9fd0', '#ffc46a', 0.75),
}


def sky_mix(t):
    cur = {STATES[0][1]: 1.0}
    for start, name, fade in STATES:
        if t < start:
            break
        q = 1.0 if fade == 0 else smooth((t-start)/fade)
        if q >= 1:
            cur = {name: 1.0}
        else:
            nxt = {k: v*(1-q) for k, v in cur.items()}
            nxt[name] = nxt.get(name, 0) + q
            cur = nxt
    return cur


def daylight(t):
    return sum(SKY[k][2]*v for k, v in sky_mix(t).items())


def warmth(t):
    return smooth((t-17.6)/1.3)


# ------------------------------------------------------------------ palette
PAL = {
    # name: (night, day-lit, warm sunrise)
    'ceil':   ('#0d1424', '#26344c', '#3a2a22'),
    'wall':   ('#17233b', '#3b5274', '#6a4a36'),
    'wall2':  ('#1a2742', '#40587a', '#71503a'),
    'trim':   ('#22304c', '#4c6386', '#83603f'),
    'floor':  ('#121a28', '#2c3a52', '#4b3324'),
    'plank':  ('#0d1420', '#223047', '#3e2a1d'),
    'rug':    ('#2a2440', '#4a4470', '#8a4d3a'),
    'wood':   ('#2b3046', '#55607c', '#8a5a36'),
    'wood2':  ('#222638', '#454f69', '#6f4529'),
    'blank':  ('#3a2f5c', '#5d5294', '#b0604a'),
    'blank2': ('#2c2448', '#463d72', '#8a4632'),
    'pillow': ('#93a3bd', '#c6d2e3', '#f3d6b0'),
    'frame':  ('#2a3856', '#5a7092', '#8c6440'),
    'curtain':('#24365a', '#4a6a9a', '#b8784a'),
    'curt2':  ('#1c2b49', '#3c5a86', '#9a5e38'),
    'clock':  ('#b8473e', '#d0584c', '#e0664a'),
    'clock2': ('#7a2a26', '#9a3a32', '#a8442e'),
    'metal':  ('#9aa4b4', '#c8d0dc', '#ffe0b0'),
    'poster': ('#2e4a62', '#4e7290', '#c0864a'),
}


def C(name, t):
    n, d, w = PAL[name]
    return color(color(n, d, daylight(t)*.75), w, warmth(t))


# ------------------------------------------------------------------ the room
def draw_room(p, t):
    p.rect((-200, -400, 900, 40), C('ceil', t))
    p.rect((-200, 40, 900, 812), C('wall', t))
    fade = .55 - .25*room_age(t)
    for x in range(-200, 900, 38):
        p.rect((x, 40, x+19, 812), C('wall2', t), a=fade)
    p.rect((-200, 34, 900, 46), C('trim', t))
    p.poly([(648, 40), (760, -20), (760, 900), (648, 812)], color(C('wall', t), '#000000', .35))
    p.line([(648, 40), (648, 812)], C('trim', t), 2)
    p.rect((-200, 812, 900, 1300), C('floor', t))
    for y in (830, 852, 880, 914, 956, 1010):
        p.line([(-200, y), (900, y)], C('plank', t), 1.4)
    for k in range(-6, 22):
        y0 = 812 + (k % 3)*30
        p.line([(k*55, y0), (k*55-4, y0+30)], C('plank', t), 1.1, a=.6)
    p.rect((-200, 800, 900, 814), C('trim', t))
    # rug beside the bed, where he will stand
    p.path([('M', 400, 846), ('L', 590, 846), ('Q', 616, 862, 590, 878), ('L', 400, 878), ('Q', 374, 862, 400, 846)],
           C('rug', t), a=.95)
    p.line([(410, 852), (580, 852)], C('wall2', t), 1, a=.6)
    draw_poster(p, t)


def room_age(t):
    """The room ages with him during the years; it is new again after the twist."""
    if t >= 17.05:
        return 0.
    return smooth((t-8.3)/4.0)


def draw_poster(p, t):
    """Framed train poster above the bed.  Over the years it fades and slips crooked."""
    ag = room_age(t)
    ang = math.radians(-7*ag)
    cx, cy = 261, 437          # hangs from a nail

    def tr(x, y):
        dx, dy = x-cx, y-cy
        return (cx + dx*math.cos(ang) - dy*math.sin(ang), cy + dx*math.sin(ang) + dy*math.cos(ang))

    def box(x0, y0, x1, y1, c, a=1):
        p.poly([tr(x0, y0), tr(x1, y0), tr(x1, y1), tr(x0, y1)], c, a=a)
    base = color(C('poster', t), C('wall', t), .45*ag)
    p.line([(cx, cy-4), tr(219, 440)], C('metal', t), 1, a=.7)
    p.line([(cx, cy-4), tr(303, 440)], C('metal', t), 1, a=.7)
    p.ellipse((cx-2, cy-6, cx+2, cy-2), C('metal', t))
    box(209, 435, 313, 515, C('frame', t))
    box(214, 440, 308, 510, base)
    sx, sy = tr(287, 459)
    p.ellipse((sx-9, sy-9, sx+9, sy+9), color(base, '#ffd98a', .55-.25*ag))
    box(222, 482, 300, 496, color(base, '#e8eef5', .5-.2*ag))
    for k in range(4):
        box(228+k*17, 485, 238+k*17, 491, color(base, '#ffd98a', .6-.3*ag))
    box(218, 499, 304, 501, color(base, '#000000', .4))
    if ag > 0:
        # a yellowed water stain creeping over the paper
        x, y = tr(232, 456)
        p.ellipse((x-12*ag, y-9*ag, x+12*ag, y+9*ag), '#8a7a50', a=.25*ag)


# ------------------------------------------------------------------ outside: skyline, viaduct, trains
def skyline_growth(t):
    """New towers rise while the years go by."""
    return smooth((t-8.3)/4.2)


def train_positions(t):
    """List of (front_x, speed_px_per_s, kind).  kind: 'train' or 'blur'."""
    out = []
    stop = 640.0           # front stops just past the window's right edge

    def arrive(t0, t1, dist=520):
        if t0 <= t < t1:
            u = (t-t0)/(t1-t0)
            out.append((stop - dist*(1-u)**2, 2*dist*(1-u)/(t1-t0), 'train'))

    def dwell(t0, t1):
        if t0 <= t < t1:
            out.append((stop, 0., 'train'))

    def depart(t0, t1, dist=560):
        if t0 <= t < t1:
            u = (t-t0)/(t1-t0)
            out.append((stop + dist*u*u, 2*dist*u/(t1-t0), 'train'))

    # Day 1: the 7:05 arrives while he snoozes and leaves without him.
    arrive(0.70, 1.55); dwell(1.55, 2.45); depart(2.45, 3.40)
    # Day 1, 8:52: the next one is already pulling out as he runs to the window.
    arrive(3.62, 4.30); dwell(4.30, 4.55); depart(4.55, 5.60, 470)
    # Day 2: it leaves while he is still in bed.
    dwell(6.00, 6.75); depart(6.75, 7.60, 520)
    # Montage: one blurred train streaks past with every jump in time.
    for s in MONTAGE_SLAPS:
        a = s + .02
        if a <= t < a + .22:
            u = (t-a)/.22
            out.append((200 + 900*u, 4000, 'blur'))
    # Old age: the last train pulls away while he shuffles to the window.
    dwell(14.0, 15.1); depart(15.1, 16.95, 560)
    # Twist: the 7:05 rolls in on time; he is already up.
    arrive(18.55, 19.70, 560); dwell(19.70, 20.5)
    return out


def _clip_rect(p, box, fill, a=1., radius=0):
    x0, y0, x1, y1 = box
    X0, Y0, X1, Y1 = WIN
    x0, x1 = max(x0, X0), min(x1, X1)
    y0, y1 = max(y0, Y0), min(y1, Y1)
    if x1 - x0 < .5 or y1 - y0 < .5:
        return
    p.rect((x0, y0, x1, y1), fill, a=a, radius=radius if (x1-x0) > 2*radius else 0)


def draw_train(p, t, front, speed, kind, lit):
    body = color(color('#5a6f86', '#d8e2ea', daylight(t)), '#ffd6a0', warmth(t)*.6)
    stripe = color('#1f6f7a', '#2aa4b2', daylight(t))
    winc = color('#ffe7a8', '#1d2a3a', daylight(t)*.8)
    top, bot = TRACK_Y-50, TRACK_Y-4
    if kind == 'blur':
        # a fast streak: smeared body and window light
        tail = front - TRAIN_LEN
        _clip_rect(p, (tail, top+4, front, bot), body, a=.55)
        _clip_rect(p, (tail-120, top+16, front, top+26), winc, a=.6)
        _clip_rect(p, (tail-60, bot-10, front, bot-6), stripe, a=.7)
        return
    x = front
    for k in range(CARS):
        x1 = x; x0 = x - CAR_LEN
        _clip_rect(p, (x0, top, x1, bot), body, radius=6)
        _clip_rect(p, (x0, bot-12, x1, bot-6), stripe)
        for w in range(4):
            wx = x0 + 12 + w*26
            _clip_rect(p, (wx, top+9, wx+16, top+24), winc, a=.95)
        # doors (open while dwelling)
        for dx in (CAR_LEN*.30, CAR_LEN*.72):
            _clip_rect(p, (x0+dx-6, top+6, x0+dx+6, bot-2), color(body, '#000000', .25))
        if k == 0:
            # nose + headlight
            _clip_rect(p, (x1-8, top+4, x1, bot), color(body, '#000000', .15))
        x = x0 - CAR_GAP
    # tail light
    tail = front - TRAIN_LEN
    if WIN[0] < tail < WIN[2]:
        p.ellipse((tail-2, bot-20, tail+4, bot-14), '#ff5a4a', a=.9)
        p.glow(tail, bot-17, 14, '#ff5a4a', .4*(1-daylight(t)*.6))
    # wheels / bogie shadow
    _clip_rect(p, (front - TRAIN_LEN, bot, front, bot+3), '#0a0d14', a=.6)


def draw_window(p, t):
    x0, y0, x1, y1 = WIN
    w = sky_mix(t)
    for i in range(16):
        q = i/15
        cs = [color(SKY[k][0], SKY[k][1], q) for k in w]
        c = tuple(round(sum(cc[j]*v for cc, v in zip(cs, w.values()))) for j in range(3))
        ya = mix(y0, y1, i/16); yb = mix(y0, y1, (i+1)/16)
        p.rect((x0, ya, x1, yb+1), c)
    night = w.get('night', 0) + .6*w.get('dusk', 0)
    if night > 0:
        rnd = random.Random(3)
        for k in range(18):
            sx, sy = rnd.uniform(x0+6, x1-6), rnd.uniform(y0+6, y0+110)
            tw = .55+.45*math.sin(t*3+k)
            p.ellipse((sx-1, sy-1, sx+1, sy+1), '#e6f2ff', a=night*tw*.8)
        mo = w.get('night', 0)
        p.glow(534, 250, 40, '#9fe8ff', .35*mo)
        p.ellipse((522, 238, 546, 262), '#e8f6ff', a=mo)
        p.ellipse((529, 234, 551, 256), color(SKY['night'][0], SKY['night'][1], .1), a=mo*.92)
    sun = w.get('day', 0)
    if sun > 0:
        p.glow(442, 260, 70, '#ffe9a8', .6*sun)
        p.ellipse((428, 246, 456, 274), '#fff2b8', a=sun)
    rise = w.get('sunrise', 0)
    if rise > 0:
        sy = mix(430, 300, smooth((t-17.5)/2.5))
        p.glow(454, sy, 120, '#ffcf70', .75*rise)
        p.ellipse((432, sy-22, 476, sy+22), '#fff1c2', a=rise)
    dawn = w.get('dawn', 0)
    if dawn > 0:
        p.glow(482, 420, 110, '#8fb0e8', .25*dawn)
    # far skyline: grows taller over the years
    g = skyline_growth(t)
    rnd = random.Random(11)
    x = x0
    dl = daylight(t)
    city = color(color('#0e1730', '#6a84a2', dl), '#6a4a5a', rise)
    lights = max(night, dawn*.6, .3*w.get('rain', 0))
    while x < x1:
        bw = rnd.uniform(16, 30); bh = rnd.uniform(40, 110)*(1 + g*rnd.uniform(.3, 1.3))
        bh = min(bh, 300)
        top = TRACK_Y + 30 - bh
        p.rect((x, max(y0, top), min(x1, x+bw), y1), city)
        if lights > .05:
            for wy in range(int(top+8), int(TRACK_Y+20), 12):
                if wy < y0:
                    continue
                for wx in range(int(x+4), int(min(x1, x+bw)-4), 8):
                    if rnd.random() < .35:
                        p.rect((wx, wy, wx+3, wy+4), '#ffd98a', a=.55*lights)
        x += bw + rnd.uniform(1, 4)
    # station canopy behind the track
    canopy = color(color('#1b2640', '#7d8ea4', dl), '#7a5a4a', rise)
    _clip_rect(p, (x0, TRACK_Y-78, x1, TRACK_Y-71), canopy)
    for px in (420, 486, 552):
        _clip_rect(p, (px-2, TRACK_Y-71, px+2, TRACK_Y-6), canopy)
    lamp = max(night, dawn*.8)
    for px in (453, 519):
        p.ellipse((px-3, TRACK_Y-70, px+3, TRACK_Y-64), '#ffe2a0', a=.4+.6*lamp)
        if lamp > 0:
            p.glow(px, TRACK_Y-60, 22, '#ffd98a', .35*lamp)
    # trains
    for front, speed, kind in train_positions(t):
        draw_train(p, t, front, speed, kind, night)
    # viaduct deck and pillars
    deck = color(color('#202a40', '#8a98aa', dl), '#8a6a5a', rise)
    _clip_rect(p, (x0, TRACK_Y-4, x1, TRACK_Y+10), deck)
    _clip_rect(p, (x0, TRACK_Y-1, x1, TRACK_Y+1), color(deck, '#000000', .35))
    for px in (442, 534):
        _clip_rect(p, (px-7, TRACK_Y+10, px+7, y1), color(deck, '#000000', .2))
    # weather
    rain = w.get('rain', 0)
    if rain > 0:
        for k in range(50):
            rx = x0 + (k*37.3 + t*90) % (x1-x0)
            ry = y0 + ((k*53.1 + t*900) % (y1-y0+30)) - 30
            if ry > y0 and ry+16 < y1:
                p.line([(rx, ry), (rx-3, ry+16)], '#b7c8dc', 1.0, a=.55*rain)
    snow = w.get('snow', 0)
    if snow > 0:
        for k in range(40):
            sx = x0 + 3 + (k*31.7 + 10*math.sin(t*2+k)) % (x1-x0-6)
            sy = y0 + 3 + ((k*47.3 + t*70) % (y1-y0-6))
            r = 1.4 + (k % 3)*.7
            p.ellipse((sx-r, sy-r, sx+r, sy+r), '#ffffff', a=.85*snow)
    # frame, mullions, sill
    fr = C('frame', t)
    p.rect((x0-10, y0-10, x1+10, y0), fr); p.rect((x0-10, y1, x1+10, y1+8), fr)
    p.rect((x0-10, y0, x0, y1), fr); p.rect((x1, y0, x1+10, y1), fr)
    p.rect(((x0+x1)/2-3, y0, (x0+x1)/2+3, y1), fr)
    p.rect((x0, 330, x1, 336), fr)
    p.rect((x0-22, y1+6, x1+22, y1+16), C('trim', t))
    # glass sheen
    p.poly([(x0+8, y0+10), (x0+30, y0+10), (x0+12, y0+70), (x0+8, y0+70)], '#ffffff', a=.05)


def draw_curtains(p, t):
    x0, y0, x1, y1 = WIN
    sway = 1.5*math.sin(t*1.3)
    p.rect((x0-34, y0-26, x1+34, y0-20), C('metal', t), radius=3)
    for side, xa in ((-1, x0-30), (1, x1+4)):
        xb = xa + 26
        p.path([('M', xa, y0-20), ('L', xb, y0-20), ('Q', xb+sway*side, (y0+y1)/2, xb+2*side+sway, y1+40),
                ('L', xa+sway, y1+40), ('Q', xa, (y0+y1)/2, xa, y0-20)], C('curtain', t))
        for k in (8, 17):
            p.line([(xa+k, y0-18), (xa+k+sway*.6, y1+38)], C('curt2', t), 1.4, a=.8)


def light_beam(p, t):
    w = sky_mix(t)
    night = w.get('night', 0)
    day = daylight(t)
    warm = warmth(t)
    c = color(color('#7fe4ff', '#e8f4ff', day), '#ffc15a', warm)
    a = .07*night + .07*day + .20*warm
    p.poly([(400, 196), (580, 196), (470, 846), (180, 846)], c, a=a*.5)
    p.poly([(422, 230), (552, 230), (440, 846), (230, 846)], c, a=a*.4)


# ------------------------------------------------------------------ furniture
def draw_nightstand(p, t):
    p.rect((52, 742, 136, 752), C('wood', t), radius=3)
    p.rect((58, 752, 130, 812), C('wood2', t))
    p.rect((64, 762, 124, 784), C('wood', t), radius=2)
    p.ellipse((90, 770, 98, 777), C('metal', t))
    p.rect((60, 812, 66, 827), C('wood2', t)); p.rect((122, 812, 128, 827), C('wood2', t))


def draw_bed(p, t, front=False):
    if not front:
        # low bed-end post at the head (the clock sits just beyond it)
        p.rect((140, 690, 152, 827), C('wood', t), radius=4)
        p.rect((137, 684, 155, 694), C('wood2', t), radius=3)
        p.rect((146, 726, 432, 770), C('wood', t))
        p.rect((146, 766, 432, 772), C('wood2', t))
        p.rect((154, 770, 166, 827), C('wood2', t)); p.rect((418, 770, 430, 827), C('wood2', t))
        p.rect((150, 704, 430, 730), C('pillow', t), radius=8)
        p.path([('M', 156, 704), ('Q', 152, 678, 182, 676), ('Q', 224, 678, 226, 704), ('L', 226, 712), ('L', 156, 712)],
               C('pillow', t))
    else:
        # thrown back: a rumpled heap toward the middle of the bed
        p.path([('M', 236, 722), ('Q', 262, 690, 300, 700), ('Q', 330, 690, 372, 714), ('L', 378, 762), ('Q', 300, 772, 232, 764)], C('blank', t))
        p.line([(240, 742), (300, 732), (374, 738)], C('blank2', t), 1.5)
        p.path([('M', 262, 704), ('Q', 280, 712, 300, 700)], None, C('blank2', t), 1.2)


def blanket_cover(p, t, lift=0.):
    """The blanket over a lying sleeper.  lift>0 throws it back toward the foot."""
    if lift >= 1:
        draw_bed(p, t, front=True)
        return
    x0 = mix(210, 236, lift)
    x1 = mix(440, 378, lift)
    p.path([('M', x0, 700), ('Q', 270, 686, 330, 690), ('Q', 380, mix(672, 690, lift), x1, 706), ('L', x1+2, 764),
            ('Q', 300, 774, x0-4, 766), ('Q', x0-16, 732, x0, 700)], C('blank', t))
    p.line([(x0+2, 738), (300, 730), (x1-2, 738)], C('blank2', t), 1.5)
    p.path([('M', x0+2, 702), ('Q', x0+16, 697, x0+28, 708)], None, C('blank2', t), 1.2)


# ------------------------------------------------------------------ alarm clock
def draw_clock(p, t, display, disp_color, ring, lit, shake_phase=0., dead=0.):
    """Twin-bell alarm clock with a big digital face.

    ring: 0..1 ringing amplitude (shakes, hammer, sound marks)
    lit:  0..1 display brightness
    """
    cx, cy = CLOCK
    ang = math.radians(4.5*ring*math.sin(shake_phase*95))
    hop = 1.6*ring*abs(math.sin(shake_phase*95))
    bx, by = cx, 742.0

    def tr(x, y):
        dx, dy = x-bx, y-by
        return (bx + dx*math.cos(ang) - dy*math.sin(ang), by - hop + dx*math.sin(ang) + dy*math.cos(ang))
    body = C('clock', t); dark = C('clock2', t); metal = C('metal', t)
    # feet
    for fx in (-22, 22):
        p.poly([tr(cx+fx-4, 736), tr(cx+fx+4, 736), tr(cx+fx+3, 742), tr(cx+fx-3, 742)], dark)
    # bells
    for sx in (-19, 19):
        pts = [tr(cx+sx+11*math.cos(k/16*math.pi+math.pi), 700+11*math.sin(k/16*math.pi+math.pi)) for k in range(17)]
        p.poly(pts + [tr(cx+sx+11, 702), tr(cx+sx-11, 702)], metal)
        p.line([tr(cx+sx, 702), tr(cx+sx*.6, 708)], metal, 2.2)
    # hammer between the bells
    hx = 7*ring*math.sin(shake_phase*190)
    p.line([tr(cx, 704), tr(cx+hx, 690)], metal, 1.8)
    p.ellipse((*tr(cx+hx-2.5, 687.5), *tr(cx+hx+2.5, 692.5)), metal)
    # snooze bar on top
    p.poly([tr(cx-12, 701), tr(cx+12, 701), tr(cx+12, 696), tr(cx-12, 696)], dark)
    # body
    pts = []
    for k in range(24):
        a = k/24*math.tau
        pts.append(tr(cx + 34*math.copysign(abs(math.cos(a))**.35, math.cos(a)),
                      cy + 4 + 21*math.copysign(abs(math.sin(a))**.35, math.sin(a))))
    p.poly(pts, body)
    pts2 = []
    for k in range(24):
        a = k/24*math.tau
        pts2.append(tr(cx + 28*math.copysign(abs(math.cos(a))**.3, math.cos(a)),
                       cy + 4 + 15*math.copysign(abs(math.sin(a))**.3, math.sin(a))))
    p.poly(pts2, '#06080d')
    if lit > 0:
        p.poly(pts2, disp_color, a=.10*lit)
        draw_digits(p, tr(cx, cy+4), display, disp_color, lit, ang)
        p.glow(*tr(cx, cy+4), 40, disp_color, .25*lit)
    if dead > 0:
        p.poly(pts2, '#06080d', a=dead)


def draw_digits(p, xy, text, col, lit, ang):
    spr = _digits(text, round(21*p.scale*p.zoom), rgb(col))
    if abs(ang) > .001:
        spr = spr.rotate(-math.degrees(ang), resample=3, expand=True)
    if lit < .999:
        spr = spr.copy(); spr.putalpha(spr.getchannel('A').point(lambda v: round(v*lit)))
    px, py = p.p(xy)
    p.im.paste(spr, (round(px-spr.width/2), round(py-spr.height/2)), spr)


@lru_cache(maxsize=64)
def _digits(text, s, col):
    from drawing import font
    from PIL import Image, ImageDraw, ImageFilter
    f = font(s)
    w = int(f.getlength(text)) + 2*s
    asc, desc = f.getmetrics()
    im = Image.new('RGBA', (w, asc+desc+s))
    d = ImageDraw.Draw(im)
    d.text((s, s//2), text, font=f, fill=(*col, 255))
    glow = im.filter(ImageFilter.GaussianBlur(s*.12))
    out = Image.alpha_composite(glow, im)
    return out.crop(out.getbbox())


def ring_marks(p, t, ring, phase):
    """Little vibration arcs around the bells while ringing."""
    if ring <= 0:
        return
    cx, cy = SNOOZE
    for k, side in enumerate((-1, 1)):
        for j in (1, 2):
            r = 16 + j*9 + 3*math.sin(phase*30 + j)
            a = ring*(.9 if j == 1 else .55)
            x = cx + side*(22 + j*5)
            y = 700
            p.line([(x, y-r*.55), (x+side*r*.35, y), (x, y+r*.25)], '#ffe28a', 2.0, a=a)
