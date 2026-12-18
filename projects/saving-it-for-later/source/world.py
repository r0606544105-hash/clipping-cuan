"""Set and props for "Saving It for Someday": one bedroom, side view.

He stands at x~300 facing right.  The dresser (x 352-462, top y 700) carries the
SOMEDAY box (x 366-430, rim y 650, lid hinged at x 430).  The window above the
dresser shows the season (and the sun in the last act); a year card hangs on
the wall behind him.  World units follow the B10 540-wide stage; SOLE = 827.
"""
import math
import random
from functools import lru_cache

from PIL import Image, ImageDraw

from drawing import clamp, mix, rgb, color, font
from rig import SOLE, ANKLE, smooth
import story as S


# ------------------------------------------------------------------ text sprites (world space)
@lru_cache(maxsize=512)
def _text(text, px, col):
    f = font(max(4, px))
    w = int(f.getlength(text)) + px
    asc, desc = f.getmetrics()
    im = Image.new('RGBA', (w + 2*px, asc+desc+2*px))
    ImageDraw.Draw(im).text((px, px), text, font=f, fill=(*col, 255))
    box = im.getbbox()
    return im.crop(box) if box else im


def world_text(p, xy, text, size, col, a=1., ang=0.):
    spr = _text(text, round(size*p.scale*p.zoom), rgb(col))
    if ang:
        spr = spr.rotate(-ang, resample=Image.Resampling.BICUBIC, expand=True)
    if a < .999:
        spr = spr.copy(); spr.putalpha(spr.getchannel('A').point(lambda v: round(v*clamp(a))))
    x, y = p.p(xy)
    p.im.paste(spr, (round(x-spr.width/2), round(y-spr.height/2)), spr)


def rot(cx, cy, ang, u, v):
    a = math.radians(ang)
    return (cx + u*math.cos(a) - v*math.sin(a), cy + u*math.sin(a) + v*math.cos(a))


# ------------------------------------------------------------------ light
#          warm (young)   grey (old, overcast)
PAL = {
    'ceil':  ('#3a2a22', '#22252c'),
    'wall':  ('#c98f62', '#5b6170'),
    'wall2': ('#bd8459', '#545a69'),
    'trim':  ('#7a4e34', '#33363f'),
    'floor': ('#8a5a3a', '#3e3f46'),
    'plank': ('#6e4630', '#2f3037'),
    'wood':  ('#a06a44', '#4a4a52'),
    'wood2': ('#7e5034', '#3a3a42'),
    'card':  ('#e8c890', '#8a826e'),
    'paper': ('#fbf6ea', '#b8b4aa'),
}
SUNNY = {'wall': '#e0a46a', 'wall2': '#d49a62', 'floor': '#9a6a42', 'plank': '#7a5034',
         'wood': '#b07a4e', 'wood2': '#8a5a3a', 'card': '#ecd09a', 'paper': '#fff8ea',
         'ceil': '#4a3426', 'trim': '#8a5a3a'}


def grey(t):
    """How grey/dim the room is: ages with him, the sun warms it again."""
    g = S.age(t)
    return clamp(.85*g*(1-.85*S.sun(t)))


def C(name, t):
    warm, old = PAL[name]
    c = color(warm, old, grey(t))
    s = S.sun(t)
    if s:
        c = color(c, SUNNY[name], .55*s)
    return c


# ------------------------------------------------------------------ room
WIN = (398, 470, 474, 588)
CARD = (192, 512, 246, 580)


def draw_room(p, t):
    p.rect((-300, -400, 900, 372), C('ceil', t))
    p.rect((-300, 372, 900, 812), C('wall', t))
    for x in range(-300, 900, 34):                        # wallpaper stripes
        p.rect((x, 372, x+12, 812), C('wall2', t), a=.7)
    p.rect((-300, 372, 900, 382), C('trim', t))
    p.rect((-300, 800, 900, 814), C('trim', t))
    p.rect((-300, 814, 900, 1400), C('floor', t))
    for y in (838, 868, 908, 960):
        p.line([(-300, y), (900, y)], C('plank', t), 1.3)
    for k, x in enumerate(range(-280, 900, 64)):
        y0 = (838, 868, 908)[k % 3]
        p.line([(x, y0), (x+3, y0+(30 if y0 < 900 else 50))], C('plank', t), 1.0)
    draw_window(p, t)
    draw_card(p, t)
    draw_sunbeam(p, t)


SKY = {'winter': ('#9fb0c4', '#dde4ec'), 'spring': ('#7fb8ea', '#e2f2ff'),
       'summer': ('#5ea8ea', '#d4f0ff'), 'autumn': ('#f0a860', '#ffe0b0')}
LEAF = {'winter': None, 'spring': '#f4b4c8', 'summer': '#4f9a4f', 'autumn': '#e0782a'}


def draw_window(p, t):
    x0, y0, x1, y1 = WIN
    name = S.seg_name(t)
    season = S.SEASON[name]
    top, hor = SKY[season]
    s = S.sun(t)
    if name == 'final':
        top, hor = color('#7c8494', '#5aa6ea', s), color('#b8bec8', '#fff0c8', s)
    for i in range(10):
        p.rect((x0, mix(y0, y1, i/10), x1, mix(y0, y1, (i+1)/10)+1), color(top, hor, i/9))
    if name == 'final':
        # overcast clouds part, the sun comes out
        sx, sy = x0+50, y0+40
        p.glow(sx, sy, 60, '#fff2c0', .9*s)
        p.ellipse((sx-11, sy-11, sx+11, sy+11), '#fff6d8', a=s)
        for k, (cx, cy, w) in enumerate(((x0+18, y0+30, 30), (x0+58, y0+22, 34), (x0+40, y0+56, 40))):
            dx = (-1 if k % 2 else 1)*70*s
            p.ellipse((cx-w/2+dx, cy-10, cx+w/2+dx, cy+10), color('#9aa0ac', '#ffffff', s), a=.95-.4*s)
    # a tree branch outside shows the season
    trunk = '#5a4034'
    p.line([(x1, y1-20), (x0+40, y0+62), (x0+18, y0+48)], trunk, 3.2)
    p.line([(x0+44, y0+64), (x0+52, y0+40)], trunk, 2.2)
    leaf = LEAF[season]
    rnd = random.Random(5)
    if leaf:
        for k in range(26):
            lx, ly = rnd.uniform(x0+8, x1-6), rnd.uniform(y0+30, y0+86)
            r = rnd.uniform(3, 5.2)
            p.ellipse((lx-r, ly-r*.8, lx+r, ly+r*.8), leaf)
        if season == 'autumn':      # falling leaves
            for k in range(4):
                q = ((t*.5 + k*.27) % 1)
                lx = x0 + 10 + 60*((k*.37) % 1) + 6*math.sin(t*3+k)
                p.ellipse((lx-2.6, y0+q*(y1-y0)-1.8, lx+2.6, y0+q*(y1-y0)+1.8), leaf)
    else:
        rnd2 = random.Random(9)
        for k in range(16):        # snow
            sp = rnd2.uniform(16, 28)
            a = 1-S.sun(t)
            sx = rnd2.uniform(x0, x1) + 3*math.sin(t*1.5+k)
            sy = y0 + ((rnd2.uniform(0, 100) + t*sp) % (y1-y0))
            p.ellipse((sx-1.3, sy-1.3, sx+1.3, sy+1.3), '#ffffff', a=.85*a)
        p.rect((x0, y1-7, x1, y1), color('#e8eef6', '#fff4e0', S.sun(t)))
    fr = color('#f2ece0', C('wall', t), .25)
    p.rect((x0-6, y0-6, x1+6, y0), fr); p.rect((x0-6, y0, x0, y1), fr); p.rect((x1, y0, x1+6, y1), fr)
    p.rect(((x0+x1)/2-1.6, y0, (x0+x1)/2+1.6, y1), fr)
    p.rect((x0, (y0+y1)/2-1.6, x1, (y0+y1)/2+1.6), fr)
    p.rect((x0-9, y1, x1+9, y1+6), C('wood', t))


def draw_sunbeam(p, t):
    x0, y0, x1, y1 = WIN
    s = S.sun(t)
    young = 1-grey(t) if S.seg_name(t) != 'final' else 0.
    a = max(.10*young, .22*s)
    if a <= 0:
        return
    p.poly([(x0, y0), (x1, y0), (300, 830), (170, 830)], '#ffe2a0', a=a*.55)
    p.poly([(x0+10, y0+10), (x1-20, y0+10), (290, 830), (200, 830)], '#fff0c8', a=a*.5)
    if s:
        p.glow(300, 640, 150, '#ffd890', .35*s)


def sun_motes(p, t):
    s = max(S.sun(t), .5*(1-grey(t)) if S.seg_name(t) != 'final' else 0.)
    if s <= .02:
        return
    rnd = random.Random(3)
    for k in range(18):
        q = rnd.random()
        x = mix(430, 230, q) + 10*math.sin(t*.7+k)
        y = mix(560, 800, q) + ((t*6 + rnd.uniform(0, 40)) % 40) - 20
        r = rnd.uniform(.8, 1.6)
        p.ellipse((x-r, y-r, x+r, y+r), '#fff6d8', a=.5*s*(.5+.5*math.sin(t*2+k)))


def draw_card(p, t):
    """Year card on the wall: big readable year; the old page flies off at each cut."""
    x0, y0, x1, y1 = CARD
    paper = C('paper', t)
    red = color('#c8402e', C('wall', t), .15+.3*grey(t))
    p.line([((x0+x1)/2, y0-14), ((x0+x1)/2, y0)], C('trim', t), 1.2)
    p.ellipse(((x0+x1)/2-2.5, y0-17, (x0+x1)/2+2.5, y0-12), C('trim', t))
    p.rect((x0+3, y0+4, x1+3, y1+4), '#000000', a=.22)
    for k in range(3):
        p.rect((x0+k, y0+k, x1+k, y1+k), color(paper, '#000000', .18+.08*k))
    p.rect((x0, y0, x1, y1), paper)
    p.rect((x0, y0, x1, y0+16), red)
    world_text(p, ((x0+x1)/2, y0+8.5), 'YEAR', 9, '#ffffff')
    world_text(p, ((x0+x1)/2, y0+42), str(S.YEAR[S.seg_name(t)]), 19, '#2a2420')
    for c in S.CUTS:
        age = t - c
        if 0 <= age < .38:
            q = age/.38
            rnd = random.Random(int(c*100))
            cx = (x0+x1)/2 - (24 + rnd.uniform(0, 26))*q
            cy = (y0+y1)/2 - 24*math.sin(math.pi*min(1, q*1.3)) + 90*q*q
            w, h = (x1-x0)*mix(1, .7, q), (y1-y0)*mix(1, .7, q)
            ang = -(rnd.uniform(.5, 1)*130*q + 10*q)
            pts = [rot(cx, cy, ang, u, v) for u, v in ((-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2))]
            a = 1 - smooth((q-.6)/.4)
            p.poly(pts, paper, a=a)
            p.poly([pts[0], pts[1], (mix(pts[1][0], pts[2][0], .24), mix(pts[1][1], pts[2][1], .24)),
                    (mix(pts[0][0], pts[3][0], .24), mix(pts[0][1], pts[3][1], .24))], red, a=a)
            old = S.YEAR[S.seg_name(c-.01)]
            sc = mix(1, .7, q)
            world_text(p, rot(cx, cy, ang, 0, 8*sc), str(old), 19*sc, '#2a2420', a=a, ang=ang)


# ------------------------------------------------------------------ dresser + box
def draw_dresser(p, t):
    x0, x1, y0 = S.DRESSER
    wood, wood2 = C('wood', t), C('wood2', t)
    p.rect((x0-4, y0-6, x1+4, y0+2), wood2, radius=2)
    p.rect((x0, y0+2, x1, 818), wood)
    for k in range(3):
        yy = y0+10 + k*36
        p.rect((x0+6, yy, x1-6, yy+30), color(wood, '#000000', .10), radius=2)
        p.rect(((x0+x1)/2-8, yy+12, (x0+x1)/2+8, yy+16), color('#d8b880', wood, .3*grey(t)), radius=2)
    for lx in (x0+4, x1-10):
        p.rect((lx, 818, lx+6, 827), wood2)


CARDBOARD = '#c8955a'
CARD_DK = '#a87640'


def box_col(t, c):
    return color(c, '#7a7468', .55*grey(t))


def draw_box_back(p, t):
    """Inside back wall of the box + the contents (sticking out above the rim) + the lid."""
    x0, x1, rim, bot = S.BOX
    p.rect((x0+2, rim-4, x1-2, bot), box_col(t, '#7a5530'))
    draw_contents(p, t)
    draw_lid(p, t)


def draw_box_front(p, t):
    x0, x1, rim, bot = S.BOX
    body = box_col(t, CARDBOARD)
    p.rect((x0, rim, x1, bot), body)
    p.rect((x0, rim, x1, rim+4), box_col(t, CARD_DK))
    p.line([(x0+4, rim+8), (x1-4, rim+8)], box_col(t, '#d8aa70'), 1.0)
    # label
    p.rect((x0+6, rim+14, x1-6, rim+36), box_col(t, '#f4ead4'), radius=2)
    world_text(p, ((x0+x1)/2, rim+25.5), 'SOMEDAY', 11.5, box_col(t, '#3a2a20'))
    g = S.age(t)
    if g > .3:      # dust on the box
        rnd = random.Random(4)
        for k in range(int(26*g)):
            dx, dy = rnd.uniform(x0+2, x1-2), rnd.uniform(rim+2, bot-2)
            p.ellipse((dx-.8, dy-.8, dx+.8, dy+.8), '#e8e0d0', a=.35*g*(1-S.sun(t)*.3))


def draw_lid(p, t):
    phi = S.lid_angle(t)
    hx, hy = S.HINGE
    ex, ey = S.lid_edge(phi)
    a = math.radians(phi)
    nx, ny = -math.sin(a), math.cos(a)    # lid thickness direction
    th = 6
    pts = [(hx, hy), (ex, ey), (ex - nx*th, ey - ny*th), (hx - nx*th, hy - ny*th)]
    p.poly(pts, box_col(t, '#b88550'))
    p.line([(hx, hy), (ex, ey)], box_col(t, '#6a4424'), 2.0)
    p.line([(hx - nx*th, hy - ny*th), (ex - nx*th, ey - ny*th)], box_col(t, '#e0b070'), 1.2)
    if S.age(t) > .3 and phi < 40:
        g = S.age(t)
        rnd = random.Random(8)
        for k in range(int(14*g)):
            q = rnd.uniform(.05, .95)
            x, y = mix(hx, ex, q), mix(hy, ey, q)
            p.ellipse((x-.8, y-5.5, x+.8, y-3.9), '#e8e0d0', a=.4*g)


# contents: where each item sits in the box (x, y = top-left-ish anchor, sticking up above the rim)
SLOT = {'shirt': (372, 660, 'flat'), 'ticket': (380, 646, 'tilt'), 'letter': (394, 642, 'tilt2'),
        'camera': (374, 636, 'flat'), 'bottle': (414, 612, 'up')}


def draw_contents(p, t):
    items = S.box_items(t)
    fade = .6*S.age(t)
    for it in S.ORDER:
        if it not in items:
            continue
        x, y, how = SLOT[it]
        if it == 'shirt':
            p.rect((x-2, y-2, x+54, y+12), shirt_col(fade), radius=3)
            for k in range(4):
                p.ellipse((x+4+k*13, y+1, x+10+k*13, y+7), color('#fff4d0', '#b8b0a0', fade))
        elif it == 'ticket':
            draw_ticket(p, (x+16, y+8), -14, t, scale=.8, stamp=False)
        elif it == 'letter':
            draw_letter(p, (x+14, y+8), 12, scale=.85)
        elif it == 'camera':
            draw_camera(p, (x+16, y+12), -6, scale=.9)
        elif it == 'bottle':
            draw_bottle(p, (x, y+22), 12, scale=1.)


# ------------------------------------------------------------------ items
SHIRT = '#ff8a2a'          # bright orange flowered shirt
FLOWER = '#fff2c8'
FLOWER2 = '#2ab0a8'


def shirt_col(fade):
    return color(SHIRT, '#c8b8a2', fade)


def shirt_held(p, s, t, fold=0., fade=0., holes=False):
    """Front view of the shirt hanging from both hands (collar between them)."""
    (nx, ny), (fx, fy) = s['hand'], s['farhand']
    cx, top = (nx+fx)/2, min(ny, fy)+2
    half = mix(abs(nx-fx)/2 + 12, abs(nx-fx)/2 + 4, fold)
    L = mix(88, 30, fold)
    sl = mix(18, 2, fold)
    body = shirt_col(fade)
    ang = 0.

    def P(u, v):
        return rot(cx, top, ang, u, v)
    pts = [P(-half, 0), P(-8, -2), P(0, 6), P(8, -2), P(half, 0), P(half+sl, 14*(1-fold)+4),
           P(half+sl*.5, 26*(1-fold)+6), P(half-4, 22*(1-fold)+8), P(half-4, L), P(-half+4, L),
           P(-half+4, 22*(1-fold)+8), P(-half-sl*.5, 26*(1-fold)+6), P(-half-sl, 14*(1-fold)+4)]
    p.poly(pts, body)
    # collar + buttons + flowers
    p.poly([P(-9, -2), P(0, 10), P(9, -2), P(5, -3), P(0, 4), P(-5, -3)], color('#ffffff', body, .3+.3*fade))
    for k in range(int(4*(1-fold))+1):
        bx, by = P(0, 14+k*14)
        p.ellipse((bx-1.2, by-1.2, bx+1.2, by+1.2), color('#ffffff', body, .3))
    rnd = random.Random(11)
    for k in range(10):
        u, v = rnd.uniform(-half+6, half-6), rnd.uniform(10, L-6)
        if abs(u) < 4:
            continue
        fxy = P(u, v)
        flower(p, fxy, 3.2*(1-.4*fold), color(FLOWER if k % 3 else FLOWER2, body, .55*fade))
    if holes:
        for u, v, r in ((-8, 40, 2.6), (12, 58, 2.0), (-14, 66, 1.6)):
            if v < L-4:
                hx, hy = P(u, v)
                p.ellipse((hx-r, hy-r, hx+r, hy+r), C('wall', t))


def flower(p, xy, r, col):
    x, y = xy
    for k in range(5):
        a = k*2*math.pi/5
        p.ellipse((x+math.cos(a)*r*.7-r*.55, y+math.sin(a)*r*.7-r*.55, x+math.cos(a)*r*.7+r*.55,
                   y+math.sin(a)*r*.7+r*.55), col)
    p.ellipse((x-r*.35, y-r*.35, x+r*.35, y+r*.35), '#ff4a4a')


def draw_ticket(p, xy, ang, t, scale=1., stamp=True, stamp_a=1.):
    """Plane ticket: cream card, blue band, plane icon; EXPIRED stamp when old."""
    x, y = xy
    w, h = 50*scale, 24*scale

    def P(u, v):
        return rot(x, y, ang, u*scale, v*scale)
    paper = color('#fbf3e0', '#d8ceb8', .5*S.age(t))
    p.poly([P(-25, -12), P(25, -12), P(25, 12), P(-25, 12)], paper)
    p.poly([P(-25, -12), P(25, -12), P(25, -5), P(-25, -5)], color('#2a6ad0', '#5a6a88', .5*S.age(t)))
    # plane icon
    pl = [(-9, 2), (6, 2), (10, 4), (6, 6), (-9, 6)]
    p.poly([P(u-10, v) for u, v in pl], '#2a4a8a')
    p.poly([P(-12, 4), P(-14, -1), P(-11, -1), P(-7, 4)], '#2a4a8a')
    p.poly([P(-4, 4), P(-8, 11), P(-4, 11), P(3, 4)], '#2a4a8a')
    for k in range(3):
        p.line([P(6, 1+k*3.5), P(20, 1+k*3.5)], '#9a9080', 1.0*scale)
    p.line([P(12, -12), P(12, 12)], '#c0b6a0', .7)
    if stamp:
        sc = color('#e0302a', paper, 0.)
        a0 = -14
        corners = [rot(x, y, ang+a0, u*scale, v*scale) for u, v in ((-23, -8), (23, -8), (23, 8), (-23, 8))]
        p.poly(corners + [corners[0]], sc, a=.0)
        p.line(corners + [corners[0]], sc, 1.6*scale, a=.9*stamp_a)
        world_text(p, (x, y), 'EXPIRED', 12*scale, '#e0302a', a=.95*stamp_a, ang=ang+a0)


def draw_letter(p, xy, ang, scale=1.):
    x, y = xy

    def P(u, v):
        return rot(x, y, ang, u*scale, v*scale)
    p.poly([P(-17, -11), P(17, -11), P(17, 11), P(-17, 11)], '#fbf6ee')
    p.line([P(-17, -11), P(0, 2), P(17, -11)], '#c8bca8', 1.1*scale)
    hx, hy = P(0, 3)
    r = 4.2*scale
    p.ellipse((hx-r*1.9, hy-r*1.5, hx-r*.1, hy+r*.3), '#e0303a')
    p.ellipse((hx+r*.1, hy-r*1.5, hx+r*1.9, hy+r*.3), '#e0303a')
    p.poly([P(-7.4, 2), P(7.4, 2), P(0, 10.5)], '#e0303a')


def draw_camera(p, xy, ang, scale=1.):
    x, y = xy

    def P(u, v):
        return rot(x, y, ang, u*scale, v*scale)
    p.poly([P(-18, -9), P(-8, -9), P(-5, -14), P(6, -14), P(9, -9), P(18, -9), P(18, 12), P(-18, 12)], '#2c2f38')
    p.poly([P(-18, -2), P(18, -2), P(18, 4), P(-18, 4)], '#8a6a4a')
    cx, cy = P(1, 1)
    r = 8*scale
    p.ellipse((cx-r, cy-r, cx+r, cy+r), '#c8ccd4')
    p.ellipse((cx-r*.68, cy-r*.68, cx+r*.68, cy+r*.68), '#1a1c22')
    p.ellipse((cx-r*.3-1.5, cy-r*.3-1.5, cx-r*.3+1, cy-r*.3+1), '#9ab4ff')
    fx, fy = P(12, -6)
    p.rect((fx-3, fy-2, fx+3, fy+2), '#f4f4f0')


def draw_bottle(p, xy, ang, scale=1.):
    """Champagne bottle, xy = base centre."""
    x, y = xy

    def P(u, v):
        return rot(x, y, ang, u*scale, v*scale)
    p.poly([P(-7, 0), P(7, 0), P(7, -26), P(4, -33), P(2.6, -46), P(-2.6, -46), P(-4, -33), P(-7, -26)], '#2f6a3c')
    p.poly([P(-3, -38), P(3, -38), P(2.8, -48), P(-2.8, -48)], '#e8c048')
    p.poly([P(-6.4, -6), P(6.4, -6), P(6.4, -18), P(-6.4, -18)], '#f4ecd8')
    p.line([P(-5, -2), P(-5, -24)], '#ffffff', 1.0, a=.35)


def draw_held(p, s, t, item, where):
    if item == 'shirt':
        shirt_held(p, s, t, fold=S.fold(t), fade=S.shirt_fade(t), holes=S.seg_name(t) == 'final')
        return
    hx, hy = s['hand']
    a = S.age(t)
    if item == 'ticket':
        draw_ticket(p, (hx+4, hy-10), -8, t, scale=1., stamp=False)
    elif item == 'letter':
        draw_letter(p, (hx+3, hy-9), -6)
    elif item == 'camera':
        draw_camera(p, (hx+4, hy-8), -4)
    elif item == 'bottle':
        draw_bottle(p, (hx+2, hy+16), 8)


# ------------------------------------------------------------------ worn shirt (drawn on the actor)
def shirt_torso(p, s, t):
    w = s.get('worn', 0)
    if w <= 0:
        return
    fade = s.get('fade', 0)
    body = shirt_col(fade)
    hx, hy = s['hip']; sx, sy = s['shoulder']; nx_, ny_ = s['neck']
    ux, uy = sx-hx, sy-hy
    d = math.hypot(ux, uy); ux, uy = ux/d, uy/d
    vx, vy = -uy, ux
    r = 16.5
    hem = (hx + ux*2, hy + uy*2)
    top = (sx + ux*4, sy + uy*4)
    pts = [(hem[0]+vx*r, hem[1]+vy*r), (top[0]+vx*(r-1), top[1]+vy*(r-1)),
           (top[0]+ux*6, top[1]+uy*6), (top[0]-vx*(r-1), top[1]-vy*(r-1)), (hem[0]-vx*r, hem[1]-vy*r)]
    p.poly(pts, body, a=w)
    f = s['facing']
    fx, fy = (vx, vy) if vx*f > 0 else (-vx, -vy)
    rnd = random.Random(21)
    for k in range(7):
        q, side = rnd.uniform(.12, .88), rnd.uniform(-.75, .75)
        cx = mix(hem[0], top[0], q) + vx*r*side
        cy = mix(hem[1], top[1], q) + vy*r*side
        flower(p, (cx, cy), 3.0, color(FLOWER if k % 3 else FLOWER2, body, .55*fade))
    # buttons on the front edge
    for k in range(3):
        q = .25+.22*k
        bx = mix(hem[0], top[0], q) + fx*(r-3)
        by = mix(hem[1], top[1], q) + fy*(r-3)
        p.ellipse((bx-1.1, by-1.1, bx+1.1, by+1.1), '#ffffff', a=.8*w)


def shirt_sleeve(p, s, t, near=True):
    w = s.get('worn', 0)
    if w <= 0:
        return
    body = shirt_col(s.get('fade', 0))
    sh = s['shoulder'] if near else s['farshoulder']
    el = s['elbow'] if near else s['farelbow']
    end = (mix(sh[0], el[0], .62), mix(sh[1], el[1], .62))
    ux, uy = end[0]-sh[0], end[1]-sh[1]
    d = math.hypot(ux, uy) or 1
    vx, vy = -uy/d, ux/d
    r0, r1 = 13, 11.5
    pts = [(sh[0]+vx*r0-ux/d*4, sh[1]+vy*r0-uy/d*4), (end[0]+vx*r1, end[1]+vy*r1),
           (end[0]-vx*r1, end[1]-vy*r1), (sh[0]-vx*r0-ux/d*4, sh[1]-vy*r0-uy/d*4)]
    p.poly(pts, body, a=w)
    p.line([(end[0]+vx*r1, end[1]+vy*r1), (end[0]-vx*r1, end[1]-vy*r1)], color(body, '#000000', .18), 1.2, a=w)


# ------------------------------------------------------------------ moth, puffs
def draw_moth(p, t):
    m = S.moth(t)
    if not m:
        return
    x, y, flap = m
    wing = 5 + 3*flap
    p.poly([(x, y), (x-8, y-wing), (x-10, y+2)], '#8a8070')
    p.poly([(x, y), (x+8, y-wing), (x+10, y+2)], '#a09684')
    p.ellipse((x-1.6, y-3, x+1.6, y+4), '#4a4236')


def dust_puff(p, t):
    """Dust from the box when the lid falls open; dust shaken off the shirt when he tugs it."""
    for t0, (x, y), n in ((S.LID_FALL_END, (400, 640), 16), (S.PULL[1]-.1, (330, 640), 10),
                          (S.TUG[0]+.2, (310, 640), 12)):
        age = t - t0
        if S.seg_name(t) == 'final' and 0 <= age < .8:
            q = age/.8
            rnd = random.Random(int(t0*100))
            for k in range(n):
                ang = rnd.uniform(-170, -10)
                sp = rnd.uniform(14, 38)
                r = math.radians(ang)
                px_ = x + math.cos(r)*sp*(1-(1-q)**2)
                py_ = y + math.sin(r)*sp*(1-(1-q)**2)*.7 - 8*q
                rr = 1.6 + 2.8*q
                p.ellipse((px_-rr, py_-rr, px_+rr, py_+rr), '#e0d8c8', a=.5*(1-q))


def snap_spark(p, t, s):
    """Small lines at his fingers on each snap of the dance."""
    for t0 in S.BEATS:
        age = t - t0
        if 0 <= age < .22:
            q = age/.22
            hx, hy = s['hand']
            for k in range(5):
                a = math.radians(-90 + (k-2)*34)
                r0, r1 = 9 + 10*q, 14 + 12*q
                p.line([(hx+math.cos(a)*r0, hy+math.sin(a)*r0), (hx+math.cos(a)*r1, hy+math.sin(a)*r1)],
                       '#fff2b0', 1.6, a=1-q)
