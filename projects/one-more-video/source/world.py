"""Sets for "One More Video": the dark bedroom (bed, nightstand clock, wall
calendar, dresser with a drawer, blinds over a window full of stars) and the
grey office (desk, monitor, mugs, a second calendar).

World units follow the B10 540-wide stage; floor contact line SOLE = 827.
Bedroom layout (x): nightstand 52-136, bed 140-432, calendar 238-330 on the
wall above the bed, dresser 540-650 (its front face is the left side, x=540)
under the window 548-660.
"""
import math
import random
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter

from drawing import clamp, mix, rgb, color, font
from rig import SOLE, smooth
import story as S

# ------------------------------------------------------------------ light
SCREEN = ['#5ad1ff', '#ff6fa8', '#ffd25a', '#7dffb0', '#b48cff', '#ff8a5a', '#63e6ff', '#ff5fd0']


def screen_rgb(t):
    c = S.screen_colour(t)
    if c == 'alarm':
        return '#ffb347'
    if c == 'autoplay':
        return '#5ad1ff'
    return SCREEN[c % len(SCREEN)]


def morning(t):
    """Blue morning light creeping in behind the closed blinds at the end of night 0."""
    if t >= 4.0:
        return 0.
    return smooth((t-3.35)/.6)


def moon(t):
    """Moonlight through the raised blinds."""
    return S.blinds_up(t)


def dawn(t):
    return smooth((t-S.DAWN[0])/(S.DAWN[1]-S.DAWN[0]))


def phone_light(t):
    """0..1: how much the phone lights the bedroom."""
    kind = S.segment(t)[2]
    if kind == 'day':
        return 0.
    h = S.holding(t)
    if h in ('drawer',):
        return .35*S.drawer_open(t)
    if h == 'dropping':
        return .7
    return 1.


# ------------------------------------------------------------------ bedroom palette
PAL = {
    # name: (dark night, moonlit, dawn-warm)
    'ceil':   ('#05070d', '#141c30', '#3a2a2e'),
    'wall':   ('#0a0f1c', '#1d2a46', '#5a4150'),
    'wall2':  ('#0c1222', '#213050', '#60465a'),
    'trim':   ('#121a2c', '#2a3a5c', '#76545a'),
    'floor':  ('#070a12', '#151e32', '#3a2a2c'),
    'plank':  ('#04060b', '#0f1626', '#2e2024'),
    'wood':   ('#151a28', '#2e3752', '#6a4a40'),
    'wood2':  ('#0f131e', '#232a42', '#553a34'),
    'blank':  ('#1c1838', '#2e2a5a', '#7a4a5a'),
    'blank2': ('#14112a', '#221f48', '#5e3646'),
    'pillow': ('#3a4458', '#7d8aa6', '#d8b8a8'),
    'paper':  ('#4a4e58', '#a8b4c8', '#f0d8c0'),
    'metal':  ('#4a5260', '#a6b2c6', '#f0d0b0'),
    'blind':  ('#1a2234', '#56658a', '#b08a80'),
}


def ambient(t):
    """(lit amount toward the 'moonlit' column, warm amount)."""
    return clamp(.12 + .55*morning(t) + .75*moon(t)), dawn(t)*.85


def C(name, t):
    n, m, w = PAL[name]
    lit, warm = ambient(t)
    return color(color(n, m, lit), w, warm)


def tint(c, t, strength=.35):
    """Light a bedroom surface with the phone's screen colour."""
    return color(c, screen_rgb(t), strength*phone_light(t))


# ------------------------------------------------------------------ text sprites (world space)
@lru_cache(maxsize=256)
def _text(text, px, col, glow=False):
    f = font(max(4, px))
    w = int(f.getlength(text)) + px
    asc, desc = f.getmetrics()
    im = Image.new('RGBA', (w + 2*px, asc+desc+2*px))
    d = ImageDraw.Draw(im)
    d.text((px, px), text, font=f, fill=(*col, 255))
    if glow:
        g = im.filter(ImageFilter.GaussianBlur(px*.15))
        im = Image.alpha_composite(g, im)
    box = im.getbbox()
    return im.crop(box) if box else im


def world_text(p, xy, text, size, col, a=1., ang=0., glow=False, anchor='c'):
    spr = _text(text, round(size*p.scale*p.zoom), rgb(col), glow)
    if ang:
        spr = spr.rotate(-ang, resample=Image.Resampling.BICUBIC, expand=True)
    if a < .999:
        spr = spr.copy(); spr.putalpha(spr.getchannel('A').point(lambda v: round(v*clamp(a))))
    x, y = p.p(xy)
    if anchor == 'c':
        p.im.paste(spr, (round(x-spr.width/2), round(y-spr.height/2)), spr)
    return spr


# ------------------------------------------------------------------ bedroom
WIN = (548, 280, 660, 590)


def draw_bedroom(p, t):
    p.rect((-300, -400, 900, 40), C('ceil', t))
    p.rect((-300, 40, 900, 812), C('wall', t))
    for x in range(-300, 900, 40):
        p.rect((x, 40, x+20, 812), C('wall2', t), a=.45)
    p.rect((-300, 34, 900, 46), C('trim', t))
    p.rect((-300, 812, 900, 1400), C('floor', t))
    for y in (832, 856, 886, 924, 972, 1040):
        p.line([(-300, y), (900, y)], C('plank', t), 1.4)
    p.rect((-300, 800, 900, 814), C('trim', t))
    # morning: pale stripes on the wall from the blinds (end of night 0)
    m = morning(t)
    if m > 0:
        for k in range(7):
            y = 300 + k*34
            p.poly([(80, y), (520, y-40), (520, y-28), (80, y+12)], '#9fc4ff', a=.10*m)
    draw_calendar(p, t, (322, 516, 404, 614))
    draw_window(p, t)
    draw_dresser(p, t)
    draw_nightstand(p, t)


def moon_slit(p, t):
    """The thin silver line of moonlight under the closed blinds, and its stripe on the floor."""
    if t < 12.0:
        return
    up = moon(t)
    a = (.55 + .45*smooth((t-S.NOTICE)/.3)) * (1-up)
    x0, y0, x1, y1 = WIN
    if a > 0:
        p.rect((x0, y1-7, x1, y1-1), '#dfe9ff', a=.85*a)
        p.glow((x0+x1)/2, y1-4, 40, '#cfe0ff', .35*a)
        # stripe falling across the floor toward the bed
        p.poly([(x0, y1), (x1, y1), (470, 830), (300, 830)], '#cfdcff', a=.05*a)
        p.poly([(300, 830), (470, 830), (480, 846), (286, 846)], '#cfdcff', a=.20*a)


def draw_window(p, t):
    x0, y0, x1, y1 = WIN
    up = moon(t)
    dn = dawn(t)
    # sky
    for i in range(20):
        q = i/19
        night = color('#050a1e', '#16264e', q)
        early = color(color('#203868', '#6a6aa0', q), '#ffb070', q**2.2)
        c = color(night, early, dn)
        p.rect((x0, mix(y0, y1, i/20), x1, mix(y0, y1, (i+1)/20)+1), c)
    rnd = random.Random(7)
    for k in range(40):
        sx, sy = rnd.uniform(x0+3, x1-3), rnd.uniform(y0+3, y1-80)
        r = rnd.choice((.8, 1.0, 1.4, 2.0))
        tw = .55 + .45*math.sin(t*(2+k % 5) + k)
        p.ellipse((sx-r, sy-r, sx+r, sy+r), '#f2f6ff', a=tw*(1-.8*dn))
    # moon
    p.glow(628, 330, 46, '#bcd4ff', .45*(1-.9*dn))
    p.ellipse((614, 316, 642, 344), '#eef4ff', a=1-.9*dn)
    p.ellipse((622, 311, 648, 337), color('#050a1e', '#203868', dn), a=(1-.9*dn)*.94)
    # shooting star
    u = (t - S.SHOOTING_STAR)/.55
    if 0 <= u < 1:
        hx, hy = mix(650, 566, u), mix(296, 372, u)
        p.line([(hx, hy), (hx+26*(1-u*.3), hy-24*(1-u*.3))], '#ffffff', 1.6, a=math.sin(math.pi*u))
        p.glow(hx, hy, 8, '#ffffff', .8*math.sin(math.pi*u))
    # sunrise at the horizon
    if dn > 0:
        sy = mix(560, 462, dn)
        p.glow(586, sy, 120, '#ffb45a', .65*dn)
        p.ellipse((570, sy-16, 602, sy+16), '#ffe2a0', a=dn)
    # city silhouette
    rnd = random.Random(19)
    x = x0
    city = color('#03060f', '#3a2a40', dn)
    while x < x1:
        bw = rnd.uniform(10, 22); bh = rnd.uniform(30, 90)
        p.rect((x, y1-bh, min(x1, x+bw), y1), city)
        for wy in range(int(y1-bh+6), int(y1-4), 9):
            for wx in range(int(x+3), int(min(x1, x+bw)-3), 6):
                if rnd.random() < .22:
                    p.rect((wx, wy, wx+2, wy+3), '#ffd98a', a=.6*(1-dn*.5))
        x += bw + rnd.uniform(1, 3)
    # blinds: closed slats; raised, they stack at the top
    bottom = mix(y1-6, y0+34, up)
    n = 16
    for k in range(n):
        yk = mix(y0, bottom, k/(n-1)) if up < 1 else y0 + k*2.1
        yk = min(yk, bottom)
        p.rect((x0-4, yk, x1+4, yk+ (17 if up < .02 else mix(17, 3, up))), C('blind', t))
        p.line([(x0-4, yk+1), (x1+4, yk+1)], color(C('blind', t), '#000000', .3), 1)
    p.rect((x0-8, bottom+10, x1+8, bottom+15), color(C('blind', t), '#000000', .2))
    # frame + sill
    fr = C('trim', t)
    p.rect((x0-10, y0-10, x1+10, y0), fr); p.rect((x0-10, y1, x1+10, y1+8), fr)
    p.rect((x0-10, y0, x0, y1), fr); p.rect((x1, y0, x1+10, y1), fr)
    # cord
    gx, gy = S.cord_grip(t)
    cord = color(C('metal', t), '#dfe9ff', .35)
    p.line([(gx, bottom+14), (gx, gy+6)], cord, 1.8)
    p.path([('M', gx-3, gy+4), ('L', gx+3, gy+4), ('L', gx+4.5, gy+16), ('L', gx-4.5, gy+16)], cord)
    # moonlight / dawn beam into the room
    if up > 0:
        c = color('#cfe0ff', '#ffc88a', dn)
        p.poly([(x0, y0+40), (x1, y0+40), (520, 846), (150, 846)], c, a=.10*up)
        p.poly([(x0+14, y0+60), (x1-20, y0+60), (470, 846), (230, 846)], c, a=.08*up)


def draw_dresser(p, t):
    w, w2 = C('wood', t), C('wood2', t)
    p.rect((536, 640, 658, 650), w, radius=2)
    p.rect((540, 650, 652, 812), w2)
    for y in (696, 744):
        p.line([(540, y), (652, y)], color(w2, '#000000', .35), 1.2)
    p.rect((540, 650, 546, 812), w)                 # front edge (its face looks left)
    for y in (720, 768):
        p.ellipse((534, y-3, 540, y+3), C('metal', t))
    p.rect((542, 812, 550, 827), w2); p.rect((642, 812, 650, 827), w2)
    # a small lamp and a book on top (unused, the phone took their place)
    p.rect((612, 612, 632, 640), w, radius=2)
    p.path([('M', 604, 612), ('L', 640, 612), ('L', 632, 590), ('L', 612, 590)], C('paper', t))


def draw_drawer(p, t):
    """The top drawer box, drawn after a phone that is falling into it."""
    o = S.drawer_open(t)
    x = 540 - S.PULL*o
    w, w2 = C('wood', t), C('wood2', t)
    if o > 0:
        p.rect((x, 656, 546, 694), tint(color(w, '#ffffff', .10), t, .35))   # side of the box outside the dresser
        p.line([(x, 656.5), (546, 656.5)], color(w, '#ffffff', .35), 1.6)
        p.line([(x+6, 690), (546, 690)], color(w2, '#000000', .3), 1)
        if S.holding(t) in ('drawer', 'dropping'):
            # light spilling out of the open drawer
            p.glow(x+18, 654, 34, screen_rgb(t), .55*o*(.4+.6*(S.holding(t) == 'drawer')))
    p.rect((x, 654, x+6, 696), color(w, '#ffffff', .15))       # drawer front
    p.ellipse((x-7, 671, x+1, 681), C('metal', t))


def draw_nightstand(p, t):
    w, w2 = tint(C('wood', t), t, .25), C('wood2', t)
    p.rect((52, 742, 136, 752), w, radius=3)
    p.rect((58, 752, 130, 812), w2)
    p.rect((64, 762, 124, 784), w, radius=2)
    p.ellipse((90, 770, 98, 777), C('metal', t))
    p.rect((60, 812, 66, 827), w2); p.rect((122, 812, 128, 827), w2)
    # digital clock
    p.rect((84, 714, 134, 742), '#0b0e16', radius=4)
    p.rect((87, 717, 131, 739), '#05070b', radius=3)
    txt = S.bed_clock(t)
    col = '#ff5a4a'
    p.glow(109, 728, 26, col, .3)
    world_text(p, (109, 728), txt, 14, col, glow=True)


def draw_bed(p, t, front=False):
    wood = tint(C('wood', t), t, .3)
    wood2 = C('wood2', t)
    pillow = tint(C('pillow', t), t, .5)
    if not front:
        p.rect((140, 690, 152, 827), wood, radius=4)
        p.rect((137, 684, 155, 694), wood2, radius=3)
        p.rect((146, 726, 432, 770), wood)
        p.rect((146, 766, 432, 772), wood2)
        p.rect((154, 770, 166, 827), wood2); p.rect((418, 770, 430, 827), wood2)
        p.rect((150, 704, 430, 730), pillow, radius=8)
        p.path([('M', 156, 704), ('Q', 152, 678, 182, 676), ('Q', 224, 678, 226, 704), ('L', 226, 712), ('L', 156, 712)],
               pillow)
    else:
        b = tint(C('blank', t), t, .18)
        p.path([('M', 236, 722), ('Q', 262, 690, 300, 700), ('Q', 330, 690, 372, 714), ('L', 378, 762), ('Q', 300, 772, 232, 764)], b)
        p.line([(240, 742), (300, 732), (374, 738)], C('blank2', t), 1.5)


def blanket_cover(p, t, lift=0.):
    if lift >= 1:
        draw_bed(p, t, front=True)
        return
    b = tint(C('blank', t), t, .18)
    x0 = mix(218, 236, lift)
    x1 = mix(468, 378, lift)
    p.path([('M', x0, 700), ('Q', 270, 686, 330, 690), ('Q', 380, mix(672, 690, lift), x1, 706), ('L', x1+2, 764),
            ('Q', 300, 774, x0-4, 766), ('Q', x0-16, 732, x0, 700)], b)
    p.line([(x0+2, 738), (300, 730), (x1-2, 738)], C('blank2', t), 1.5)
    p.path([('M', x0+2, 702), ('Q', x0+16, 697, x0+28, 708)], None, C('blank2', t), 1.2)


# ------------------------------------------------------------------ calendar
def draw_calendar(p, t, box, office=False):
    x0, y0, x1, y1 = box
    paper = '#d9dde4' if office else tint(C('paper', t), t, .45)
    red = '#c8483e' if office else color(tint('#5a2228', t, .3), '#d0564a', ambient(t)[0])
    p.rect((x0+3, y0+4, x1+3, y1+4), '#000000', a=.25)
    for k in range(3):                     # thickness of the remaining pad
        p.rect((x0+k, y0+k, x1+k, y1+k), color(paper, '#000000', .25+.1*k))
    p.rect((x0, y0, x1, y1), paper)
    hh = (y1-y0)*.28
    p.rect((x0, y0, x1, y0+hh), red)
    mon, day, year = S.calendar_page(t)
    ink = '#1a1d24'
    world_text(p, ((x0+x1)/2, y0+hh*.52), mon, hh*.62, '#ffffff' if office else color('#9a9aa8', '#ffffff', .6))
    world_text(p, ((x0+x1)/2, y0+hh+(y1-y0-hh)*.46), str(day), (y1-y0)*.42, ink)
    world_text(p, ((x0+x1)/2, y1-(y1-y0)*.09), str(year), (y1-y0)*.09, color(ink, paper, .3))
    for k in range(5):
        rx = mix(x0+10, x1-10, k/4)
        p.ellipse((rx-2.5, y0-5, rx+2.5, y0+3), '#8a909c' if office else C('metal', t))
    # pages flying off
    for age, j in S.tears(t):
        rnd = random.Random(j*7919)
        q = age/.45
        if q >= 1:
            continue
        side = -1 if office else 1
        dx = side*(50 + rnd.uniform(0, 50))*q
        dy = -40*math.sin(math.pi*min(1, q*1.3)) + 120*q*q
        ang = side*(rnd.uniform(.4, 1)*160*q + 20*q)
        cx, cy = (x0+x1)/2 + dx, (y0+y1)/2 + dy
        w, h = (x1-x0)*mix(1, .55, q), (y1-y0)*mix(1, .55, q)
        a = 1 - smooth((q-.6)/.4)
        rad = math.radians(ang)
        pts = []
        for ux, uy in ((-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2)):
            pts.append((cx + ux*math.cos(rad) - uy*math.sin(rad), cy + ux*math.sin(rad) + uy*math.cos(rad)))
        p.poly(pts, paper, a=a)
        p.poly([pts[0], pts[1], point_on(pts[1], pts[2], .28), point_on(pts[0], pts[3], .28)], red, a=a)


def point_on(a, b, q):
    return (mix(a[0], b[0], q), mix(a[1], b[1], q))


# ------------------------------------------------------------------ the phone
def draw_phone(p, t, ph, front=True):
    """Phone in side view: a thin slab; the screen side glows and throws a cone of light."""
    if ph is None:
        return
    x, y, ang, on, mode = ph
    col = screen_rgb(t)
    if mode == 'drawer' and S.drawer_open(t) < .02:
        return
    rad = math.radians(ang)
    L, T = 16, 3.0
    def tr(u, v):
        return (x + u*math.cos(rad) - v*math.sin(rad), y + u*math.sin(rad) + v*math.cos(rad))
    body = [tr(-L, -T), tr(L, -T), tr(L, T), tr(-L, T)]
    p.poly(body, '#20242e')
    scr = [tr(-L+1.5, T-1), tr(L-1.5, T-1), tr(L-1.5, T+.6), tr(-L+1.5, T+.6)]
    blink = 1.
    if S.screen_colour(t) == 'alarm':
        blink = .45 + .55*(math.sin((t-S.PHONE_ALARM)*30) > 0)
    p.poly(scr, col, a=on*blink)
    if on > 0 and mode not in ('drawer',):
        # light cone from the screen side
        nx, ny = -math.sin(rad), math.cos(rad)
        far = 70
        cone = [tr(-L, T), tr(L, T), (x+nx*far + math.cos(rad)*(L+22), y+ny*far + math.sin(rad)*(L+22)),
                (x+nx*far - math.cos(rad)*(L+22), y+ny*far - math.sin(rad)*(L+22))]
        p.poly(cone, col, a=.13*on*blink)
        p.glow(x+nx*10, y+ny*10, 34, col, .55*on*blink)


def room_glow(p, t, ph):
    """The phone lights the room around it (drawn before the actor)."""
    if ph is None:
        return
    x, y, ang, on, mode = ph
    if mode == 'drawer':
        return
    col = screen_rgb(t)
    blink = 1.
    if S.screen_colour(t) == 'alarm':
        blink = .5 + .5*(math.sin((t-S.PHONE_ALARM)*30) > 0)
    p.glow(x, y+30, 170, col, .30*on*blink)
    p.glow(x, y, 70, col, .25*on*blink)


# ------------------------------------------------------------------ office
OPAL = {
    'wall': '#55667e', 'wall2': '#5b6d86', 'floor': '#323d4e', 'trim': '#46566c',
    'desk': '#7d8698', 'desk2': '#5e6779', 'chair': '#2a3140', 'mon': '#1e232d',
}


def office_dim(t):
    """The office gets greyer as the year wears on."""
    return .25*S.escalation(t)


def O(name, t):
    return color(OPAL[name], '#3a4150', office_dim(t))


def draw_office(p, t):
    p.rect((-300, -400, 900, 40), color('#6d7c92', '#3a4150', office_dim(t)))
    p.rect((-300, 40, 900, 812), O('wall', t))
    for x in range(-300, 900, 60):
        p.rect((x, 40, x+2, 812), O('wall2', t))
    p.rect((-300, 812, 900, 1400), O('floor', t))
    p.rect((-300, 800, 900, 814), O('trim', t))
    for y in (850, 900, 970):
        p.line([(-300, y), (900, y)], color(O('floor', t), '#000000', .2), 1.2)
    # ceiling light strip
    p.rect((180, 40, 520, 50), '#e8f0ff', a=.8)
    p.glow(350, 60, 160, '#dfe9ff', .25)
    # window with half-open blinds, bright day
    x0, y0, x1, y1 = 120, 300, 290, 600
    p.rect((x0, y0, x1, y1), '#cfe2f2')
    rnd = random.Random(5)
    x = x0
    while x < x1:
        bw = rnd.uniform(14, 28); bh = rnd.uniform(60, 200)
        p.rect((x, y1-bh, min(x1, x+bw), y1), '#9fb4c8')
        x += bw + 3
    for k in range(9):
        yk = y0 + k*18
        p.rect((x0-4, yk, x1+4, yk+12), '#b8c4d2')
    p.rect((x0-8, y0-8, x1+8, y0), O('trim', t)); p.rect((x0-8, y1, x1+8, y1+8), O('trim', t))
    p.rect((x0-8, y0, x0, y1), O('trim', t)); p.rect((x1, y0, x1+8, y1), O('trim', t))
    p.poly([(x0, y0), (x1, y0), (420, 812), (150, 812)], '#ffffff', a=.06)
    # wall clock: the hands race during the montage
    cx, cy = 450, 440
    p.ellipse((cx-26, cy-26, cx+26, cy+26), '#3a4252')
    p.ellipse((cx-23, cy-23, cx+23, cy+23), '#e9edf2')
    hrs = 10.2 + (t-4.0)*.6 + 40*S.escalation(t)
    for ang, ln, wd in ((hrs/12*360, 12, 2.6), (hrs*360, 19, 1.6)):
        a = math.radians(ang-90)
        p.line([(cx, cy), (cx+ln*math.cos(a), cy+ln*math.sin(a))], '#20242e', wd)
    draw_calendar(p, t, (318, 420, 390, 506), office=True)
    # chair (behind him)
    ch = O('chair', t)
    p.rect((262, 642, 272, 760), ch, radius=3)
    p.rect((258, 640, 278, 700), ch, radius=6)
    p.rect((262, 752, 338, 762), ch, radius=3)
    p.rect((296, 762, 302, 808), ch)
    p.rect((270, 806, 330, 812), ch, radius=2)
    for wx in (272, 328):
        p.ellipse((wx-6, 812, wx+6, 824), '#14181f')


def draw_desk(p, t):
    d, d2 = O('desk', t), O('desk2', t)
    p.rect((384, 722, 392, 827), d2)                      # far leg (behind his shins)
    p.rect((600, 722, 616, 827), d2)
    p.rect((366, 712, 622, 722), d, radius=2)
    # monitor
    p.rect((532, 690, 544, 712), O('mon', t))
    p.rect((514, 708, 562, 713), O('mon', t), radius=2)
    p.rect((496, 596, 600, 694), O('mon', t), radius=4)
    p.rect((500, 600, 596, 690), '#8fb8e8', radius=2)
    for k in range(5):
        p.rect((508, 610+k*14, 508+40+((k*37) % 40), 616+k*14), '#d8e8ff', a=.7)
    p.glow(548, 645, 60, '#bcd8ff', .25)
    # keyboard + mouse
    p.rect((396, 706, 452, 712), '#2a303c', radius=2)
    p.ellipse((458, 706, 470, 712), '#2a303c')
    # mugs: one per day, a tower by the end of the year
    n = S.mug_count(t)
    for k in range(n):
        col = ['#e8e2d6', '#c95b4a', '#4a7ac9', '#e8c24a', '#6ab07a', '#9a6ac9'][k % 6]
        row = k // 2
        mx = 470 + (k % 2)*21 + (row % 2)*8
        my = 712 - row*23
        p.rect((mx, my-22, mx+18, my), col, radius=3)
        p.path([('M', mx+18, my-17), ('Q', mx+26, my-11, mx+18, my-5)], None, col, 2.4)
        p.rect((mx+1.5, my-21, mx+16.5, my-18), '#3a2418', a=.6)

