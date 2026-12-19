"""Set and props for "Stop Watching" (comparison): one living room, side view.

He stands at x~300 facing right.  The low cabinet (x 346-466, top y 700) carries
a watering can (left) and a potted plant (right) in front of a window with a
roller blind; its pull ring hangs on the window's left edge.  A DAY card hangs
low on the wall behind him; his phone's feed cards float up into the space left
of his head.  World units follow the B10 540-wide stage; SOLE = 827.
"""
import math
import random
from functools import lru_cache

from PIL import Image, ImageDraw

from drawing import clamp, mix, rgb, color, font
from rig import smooth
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
#          warm (day)      gloom (dark, phone-lit)
PAL = {
    'ceil':  ('#4a3a2c', '#141822'),
    'wall':  ('#e2b27a', '#28303f'),
    'wall2': ('#d6a46c', '#252c3a'),
    'wains': ('#c08a58', '#222836'),
    'trim':  ('#8a5a3a', '#1c2130'),
    'floor': ('#9a6a44', '#1e2230'),
    'plank': ('#7e5436', '#181c28'),
    'wood':  ('#a8744a', '#2e3242'),
    'wood2': ('#86583a', '#252836'),
    'card':  ('#e8c890', '#4a4a52'),
    'paper': ('#fbf6ea', '#8a8c94'),
    'blind': ('#efe2c6', '#4a4e5c'),
    'pot':   ('#c86a42', '#4e3a38'),
}
SUNNY = {'ceil': '#5a4430', 'wall': '#f2c48a', 'wall2': '#e8b880', 'wains': '#d49a62', 'trim': '#9a6a42',
         'floor': '#b07a4c', 'plank': '#8a5c3a', 'wood': '#ba8452', 'wood2': '#966440', 'card': '#f0d49c',
         'paper': '#fffaf0', 'blind': '#fff4dc', 'pot': '#dc7a4a'}
SCREEN = '#7ad8ff'


def C(name, t):
    warm, dark = PAL[name]
    c = color(warm, dark, S.gloom(t))
    s = S.sun(t)
    if s:
        c = color(c, SUNNY[name], .6*s)
    return c


def lit(c, t, k=.22):
    """Tint a surface with the phone's blue light."""
    return color(c, SCREEN, k*S.phone_glow(t)*S.gloom(t))


# ------------------------------------------------------------------ room
CARD = (216.0, 652.0, 266.0, 716.0)


def draw_room(p, t):
    p.rect((-300, -400, 900, 400), C('ceil', t))
    p.rect((-300, 400, 900, 812), lit(C('wall', t), t))
    for x in range(-300, 900, 30):                        # wallpaper stripes
        p.rect((x, 400, x+10, 730), C('wall2', t), a=.6)
    p.rect((-300, 730, 900, 812), C('wains', t))           # wainscot
    p.rect((-300, 726, 900, 732), C('trim', t))
    p.rect((-300, 400, 900, 410), C('trim', t))
    p.rect((-300, 800, 900, 814), C('trim', t))
    p.rect((-300, 814, 900, 1400), C('floor', t))
    for y in (840, 872, 912):
        p.line([(-300, y), (900, y)], C('plank', t), 1.3)
    for k, x in enumerate(range(-280, 900, 64)):
        y0 = (840, 872, 912)[k % 3]
        p.line([(x, y0), (x+3, y0+(32 if y0 < 900 else 50))], C('plank', t), 1.0)
    draw_window(p, t)
    draw_sunbeam(p, t)
    draw_day_card(p, t)


SKY = {'day': ('#6ab4ee', '#d8f0ff'), 'sunset': ('#f27a52', '#ffd27a'), 'rainbow': ('#8ac4ee', '#eaf6ff'),
       'stars': ('#0e1430', '#283868'), 'rain': ('#6a7484', '#9aa2b0'), 'grey': ('#6a7280', '#9ca2ac')}


def draw_window(p, t):
    x0, y0, x1, y1 = S.WIN
    name = S.seg_name(t)
    view = S.VIEW[name]
    top, hor = SKY[view]
    s = S.sun(t)
    if name == 'final':
        top, hor = color(top, '#58aaf0', s), color(hor, '#fff2c8', s)
    for i in range(12):
        p.rect((x0, mix(y0, y1, i/12), x1, mix(y0, y1, (i+1)/12)+1), color(top, hor, i/11))
    rnd = random.Random(7)
    cx = (x0+x1)/2
    if view == 'day':
        p.glow(x1-18, y0+26, 40, '#fff4c0', .8)
        p.ellipse((x1-27, y0+17, x1-9, y0+35), '#fff8d8')
        for (ux, uy, w) in ((x0+22, y0+40, 30), (x0+40, y0+70, 26)):
            p.ellipse((ux-w/2, uy-7, ux+w/2, uy+7), '#ffffff', a=.9)
    elif view == 'sunset':
        p.glow(cx+10, y1-20, 46, '#ffe0a0', .9)
        p.ellipse((cx-4, y1-34, cx+24, y1-6), '#fff0b8')
        for k in range(4):
            yy = y1-60+k*9
            p.line([(x0+6+k*7, yy), (x0+34+k*5, yy)], '#ffb27a', 2.0, a=.7)
        for k in range(3):                               # birds in the sunset
            bx, by = x0+18+k*14, y1-58+4*(k % 2) + 2*math.sin(t*3+k)
            p.line([(bx-4, by-2), (bx, by), (bx+4, by-2)], '#5a2a3a', 1.0)
    elif view == 'rainbow':
        for k, c in enumerate(('#ff5a5a', '#ffa84a', '#ffe45a', '#6ad46a', '#5aa8ff', '#9a6aff')):
            r = 64 - k*5
            pts = [(cx+8+math.cos(math.radians(a))*r, y1+4-math.sin(math.radians(a))*r*.92) for a in range(0, 181, 6)]
            p.line(pts, c, 4.6, a=.85)
    elif view == 'stars':
        p.ellipse((x1-30, y1-66, x1-14, y1-50), '#fff6dc')
        p.ellipse((x1-25, y1-68, x1-10, y1-53), SKY['stars'][0])
        for k in range(22):
            sx, sy = rnd.uniform(x0+4, x1-4), rnd.uniform(y0+4, y1-24)
            tw = .5+.5*math.sin(t*6+k*1.7)
            r = .8+.9*tw
            p.ellipse((sx-r, sy-r, sx+r, sy+r), '#ffffff', a=.6+.4*tw)
    elif view == 'rain':
        for k in range(26):
            sx = rnd.uniform(x0, x1)
            sy = y0 + ((rnd.uniform(0, 160) + t*260) % (y1-y0))
            p.line([(sx, sy), (sx-2.4, sy+8)], '#dfe6f0', 1.0, a=.75)
    elif view == 'grey' and s > 0:
        p.glow(x1-22, y0+40, 60, '#fff2c0', .9*s)
        p.ellipse((x1-34, y0+28, x1-10, y0+52), '#fff6d8', a=s)
    # rooftops / hills on the horizon
    hill = {'day': '#5a9a5a', 'sunset': '#7a3a4a', 'rainbow': '#5a9a5a', 'stars': '#101828',
            'rain': '#4a5a5a', 'grey': '#5a646a'}[view]
    if name == 'final':
        hill = color(hill, '#6aaa5a', s)
    p.poly([(x0, y1-14), (x0+20, y1-24), (x0+44, y1-16), (x0+62, y1-26), (x1, y1-18), (x1, y1), (x0, y1)], hill)
    if view == 'stars':
        for k in range(4):
            wx = x0+10+k*18
            p.rect((wx, y1-12, wx+4, y1-8), '#ffd86a', a=.8)
    draw_bird(p, t)
    draw_blind(p, t)
    fr = color('#f4eee2', C('wall', t), .35)
    p.rect((x0-6, y0-6, x1+6, y0), fr); p.rect((x0-6, y0, x0, y1), fr); p.rect((x1, y0, x1+6, y1), fr)
    p.rect(((x0+x1)/2-1.5, y0, (x0+x1)/2+1.5, y1), fr)
    p.rect((x0-10, y1, x1+10, y1+7), C('wood', t))       # sill


def draw_blind(p, t):
    x0, y0, x1, y1 = S.WIN
    b = S.blind(t)
    bottom = mix(y0+6, y1, b)
    col = C('blind', t)
    if b > .01:
        p.rect((x0-2, y0, x1+2, bottom), col)
        for k in range(1, 6):                              # soft fabric folds
            yy = mix(y0, bottom, k/6)
            p.line([(x0, yy), (x1, yy)], color(col, '#000000', .08), 1.0)
        # light glowing through the fabric in the day
        dayk = 1 - S.gloom(t)
        if dayk > .05:
            p.glow((x0+x1)/2, mix(y0, bottom, .5), 40, '#fff2c8', .25*dayk)
        p.rect((x0-3, bottom-4, x1+3, bottom+1), color(col, '#000000', .25))      # bottom bar
    # leaking light line under a fully closed blind
    if S.seg_name(t) == 'final' and b > .9:
        p.line([(x0, y1-1), (x1, y1-1)], '#fff0c8', 1.6, a=.55)
    p.rect((x0-8, y0-12, x1+8, y0+2), color(C('trim', t), '#ffffff', .15), radius=3)     # roller box
    # pull cord + ring on the left edge
    ry = S.ring_y(t)
    cord = color('#fff6e4', C('wall', t), .15)
    dark = color('#3a2a20', C('wall', t), .3)
    p.line([(S.RING_X+.8, y0-4), (S.RING_X+.8, ry-5)], dark, 2.6)
    p.line([(S.RING_X, y0-4), (S.RING_X, ry-5)], cord, 1.5)
    ring(p, S.RING_X+.6, ry+1.6, 6.5, 6.5, dark, 3.6)
    ring(p, S.RING_X, ry+1, 6.5, 6.5, cord, 2.4)


def ring(p, x, y, rx, ry, col, w):
    p.line([(x+math.cos(a*math.pi/12)*rx, y+math.sin(a*math.pi/12)*ry) for a in range(25)], col, w)


def draw_sunbeam(p, t):
    x0, y0, x1, y1 = S.WIN
    s = S.sun(t)
    day = 0.
    if S.seg_name(t) == 'c1':
        day = 1 - S.blind(t)*1.6
    a = max(.12*clamp(day), .24*s)
    if a <= 0:
        return
    p.poly([(x0, y0+10), (x0, y1), (250, 830), (130, 830)], '#ffe6a8', a=a*.6)
    p.poly([(x0, y0+30), (x0, y1-10), (240, 830), (170, 830)], '#fff2d0', a=a*.5)
    if s:
        p.glow(330, 620, 170, '#ffd890', .32*s)
    g = S.glare(t)
    if g:
        hx, hy, _ = S.phone_pos(S.him_state(t))
        p.glow(hx, hy, 46, '#fff8e0', .9*g)


def sun_motes(p, t):
    s = max(S.sun(t), .6*(1-S.blind(t)*2) if S.seg_name(t) == 'c1' else 0.)
    if s <= .02:
        return
    rnd = random.Random(3)
    for k in range(18):
        q = rnd.random()
        x = mix(400, 220, q) + 10*math.sin(t*.7+k)
        y = mix(560, 800, q) + ((t*6 + rnd.uniform(0, 40)) % 40) - 20
        r = rnd.uniform(.8, 1.6)
        p.ellipse((x-r, y-r, x+r, y+r), '#fff6d8', a=.5*s*(.5+.5*math.sin(t*2+k)))


def draw_day_card(p, t):
    """DAY card on the wall: big readable day number; the old page flies off at each cut."""
    x0, y0, x1, y1 = CARD
    paper = C('paper', t)
    red = color('#d0402e', C('wall', t), .15+.3*S.gloom(t))
    p.line([((x0+x1)/2, y0-14), ((x0+x1)/2, y0)], C('trim', t), 1.2)
    p.ellipse(((x0+x1)/2-2.5, y0-17, (x0+x1)/2+2.5, y0-12), C('trim', t))
    p.rect((x0+3, y0+4, x1+3, y1+4), '#000000', a=.22)
    for k in range(3):
        p.rect((x0+k, y0+k, x1+k, y1+k), color(paper, '#000000', .18+.08*k))
    p.rect((x0, y0, x1, y1), paper)
    p.rect((x0, y0, x1, y0+16), red)
    world_text(p, ((x0+x1)/2, y0+8.5), 'DAY', 9.5, '#ffffff')
    world_text(p, ((x0+x1)/2, y0+40), str(S.DAY[S.seg_name(t)]), 21, '#2a2420')
    for c in S.CUTS:
        age = t - c
        if 0 <= age < .38:
            q = age/.38
            rnd = random.Random(int(c*100))
            cx = (x0+x1)/2 - (20 + rnd.uniform(0, 20))*q
            cy = (y0+y1)/2 - 20*math.sin(math.pi*min(1, q*1.3)) + 80*q*q
            w, h = (x1-x0)*mix(1, .7, q), (y1-y0)*mix(1, .7, q)
            ang = -(rnd.uniform(.5, 1)*120*q + 10*q)
            pts = [rot(cx, cy, ang, u, v) for u, v in ((-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2))]
            a = 1 - smooth((q-.6)/.4)
            p.poly(pts, paper, a=a)
            p.poly([pts[0], pts[1], (mix(pts[1][0], pts[2][0], .24), mix(pts[1][1], pts[2][1], .24)),
                    (mix(pts[0][0], pts[3][0], .24), mix(pts[0][1], pts[3][1], .24))], red, a=a)
            old = S.DAY[S.seg_name(c-.01)]
            sc = mix(1, .7, q)
            world_text(p, rot(cx, cy, ang, 0, 6*sc), str(old), 21*sc, '#2a2420', a=a, ang=ang)


# ------------------------------------------------------------------ cabinet, pot, plant, can
def draw_cabinet(p, t):
    x0, x1, y0 = S.CABINET
    wood, wood2 = lit(C('wood', t), t, .15), C('wood2', t)
    p.rect((x0-4, y0-6, x1+4, y0+2), wood2, radius=2)
    p.rect((x0, y0+2, x1, 816), wood)
    for k in range(2):
        xx = x0+6 + k*((x1-x0-12)/2)
        p.rect((xx+2, y0+12, xx+(x1-x0-12)/2-2, 806), color(wood, '#000000', .10), radius=2)
        p.ellipse((xx+(x1-x0-12)/4-3, y0+50, xx+(x1-x0-12)/4+3, y0+56), color('#e8c890', wood, .3*S.gloom(t)))
    for lx in (x0+4, x1-10):
        p.rect((lx, 816, lx+6, 827), wood2)


def draw_pot(p, t):
    x0, x1, rim, bot = S.POT
    col = lit(C('pot', t), t, .12)
    p.poly([(x0+4, rim+8), (x1-4, rim+8), (x1-9, bot), (x0+9, bot)], col)
    p.rect((x0, rim, x1, rim+9), color(col, '#ffffff', .12), radius=2)
    p.line([(x0+2, rim+9), (x1-2, rim+9)], color(col, '#000000', .25), 1.2)
    # soil (darker / wet after watering)
    wet = clamp((t-S.POUR[0]-.1)/.5) if S.seg_name(t) == 'final' else 0.
    dry = 1 - S.health(t)
    soil = color(color('#5a3a26', '#9a8264', dry*(1-wet)), '#3a2416', wet*.7)
    p.rect((x0+3, rim+1, x1-3, rim+5), soil)
    if dry > .5 and wet < .5:      # cracks in dry soil
        for k in range(3):
            cx = x0+10+k*12
            p.line([(cx, rim+2), (cx+3, rim+4), (cx+1, rim+5)], '#6a5440', .8, a=(dry-.5)*2*(1-wet))


LEAF_G = ['#3aa84a', '#5cc46a']


def leaf_col(h):
    if h > .5:
        return color('#b8a040', '#3aa84a', (h-.5)*2)
    return color('#7a5430', '#b8a040', h*2)


def draw_leaf(p, x, y, ang, size, h, a=1.):
    """Leaf blade from its base (x, y) pointing along ang."""
    L, Wd = 24*size, 10*size
    pts = []
    for k in range(13):
        u = k/12
        pts.append(rot(x, y, ang, u*L, -Wd*math.sin(math.pi*u)**.9*(1-.15*u)))
    for k in range(12, -1, -1):
        u = k/12
        pts.append(rot(x, y, ang, u*L, Wd*math.sin(math.pi*u)**.9*(1-.15*u)*(.85 if h < .4 else 1)))
    col = leaf_col(h)
    p.poly(pts, col, a=a)
    p.line([rot(x, y, ang, 1, 0), rot(x, y, ang, L*.9, 0)], color(col, '#000000', .25), .9, a=a)
    if h < .45:    # crumpled dry edge
        p.line([rot(x, y, ang, L*.55, Wd*.4), rot(x, y, ang, L*.8, Wd*.1)], color(col, '#000000', .35), .8, a=a)


def draw_plant(p, t):
    h = S.health(t)
    stem = color('#7a6a3a', '#3a8a3a', h)
    for k in range(len(S.STEMS)):
        pts = S.stem_points(k, h)
        p.line(pts, stem, 3.0 - .4*k, caps=True)
    for x, y, a, sz, hh, state in S.leaves(t):
        if state == 'on':
            draw_leaf(p, x, y, a, sz, hh)
    b = S.bloom(t)
    if b > 0:
        (fx, fy), th = S.stem_at(0, 1., h)
        r = 11*b
        for k in range(6):
            aa = math.radians(k*60 + 90*b)
            px_, py_ = fx+math.cos(aa)*r*.75, fy-6*b+math.sin(aa)*r*.75
            p.ellipse((px_-r*.55, py_-r*.55, px_+r*.55, py_+r*.55), '#ff6a8a')
        p.ellipse((fx-r*.38, fy-6*b-r*.38, fx+r*.38, fy-6*b+r*.38), '#ffd84a')
        if b < 1:
            p.glow(fx, fy-6, 40, '#fff0b0', .6*math.sin(math.pi*b))


def draw_fallen(p, t):
    for x, y, a, sz, hh, state in S.leaves(t):
        if state != 'on':
            draw_leaf(p, x, y, a, sz, hh)


def can_pts(bx, by, tilt):
    def P(u, v):
        return rot(bx, by, tilt, u, v)
    return P


def draw_can(p, t):
    bx, by, tilt = S.can_state(t)
    P = can_pts(bx, by, tilt)
    col = lit(color('#3a9ab4', '#2a4a5a', S.gloom(t)*.6), t, .15)
    dk = color(col, '#000000', .3)
    # handle (arc over the top) - the grip point is (0, -40)
    arc = [P(math.cos(math.radians(a))*13, -28 - math.sin(math.radians(a))*12) for a in range(0, 181, 12)]
    p.line(arc, dk, 3.0)
    # spout
    p.poly([P(10, -8), P(36, -34), P(39, -31), P(14, -2)], col)
    p.poly([P(34, -36), P(42, -32), P(39, -27), P(33, -31)], dk)
    # body
    p.poly([P(-15, 0), P(15, 0), P(13, -28), P(-13, -28)], col)
    p.line([P(-14, -10), P(14, -10)], color(col, '#ffffff', .3), 1.4)
    p.poly([P(-13, -28), P(13, -28), P(11, -31), P(-11, -31)], dk)


def spout_tip(t):
    bx, by, tilt = S.can_state(t)
    return can_pts(bx, by, tilt)(41, -30)


def draw_water(p, t):
    w = S.pouring(t)
    if w <= 0:
        return
    tx, ty = spout_tip(t)
    gx, gy = S.STEM[0]-4, S.POT[2]+2
    pts = []
    for k in range(13):
        u = k/12
        pts.append((mix(tx, gx, u) + 4*math.sin(math.pi*u), mix(ty, gy, u*u)))
    p.line(pts, '#9ad8ff', 3.6*w, a=.85)
    for k in range(7):
        u = ((t*3.2 + k/7) % 1)
        x, y = mix(tx, gx, u) + 4*math.sin(math.pi*u), mix(ty, gy, u*u)
        p.ellipse((x-1.4, y-1.8, x+1.4, y+1.8), '#d8f2ff', a=.9*w)
    for k in range(5):                                   # splash at the soil
        a = math.radians(-160 + k*35 + 10*math.sin(t*20+k))
        r = 3 + 3*((t*7+k*.3) % 1)
        p.ellipse((gx+math.cos(a)*r-1, gy+math.sin(a)*r-1, gx+math.cos(a)*r+1, gy+math.sin(a)*r+1), '#bfe8ff', a=.8*w)


def grow_sparkle(p, t):
    if S.seg_name(t) != 'final':
        return
    for t0 in [S.GROW[0]+.12*i+.3 for i in range(len(S.LEAVES))] + [S.BLOOM[1]-.1]:
        age = t-t0
        if 0 <= age < .4:
            q = age/.4
            x, y = S.stem_at(0, 1., S.health(t))[0] if t0 > S.BLOOM[0] else (0, 0)
            if t0 <= S.BLOOM[0]:
                i = round((t0-S.GROW[0]-.3)/.12)
                x, y, a, sz = S.leaf_pose(i, S.health(t))
                x, y = rot(x, y, a, 14*sz, 0)
            for k in range(5):
                aa = math.radians(k*72 + 20)
                r0, r1 = 5+8*q, 8+11*q
                p.line([(x+math.cos(aa)*r0, y-6+math.sin(aa)*r0), (x+math.cos(aa)*r1, y-6+math.sin(aa)*r1)],
                       '#fff6b0', 1.3, a=1-q)


# ------------------------------------------------------------------ phone
def draw_phone(p, t, s):
    if not S.phone_in_hand(t):
        return
    x, y, ang = S.phone_pos(s)
    on = S.screen_on(t)

    def P(u, v):
        return rot(x, y, ang, u, v)
    p.poly([P(-7.5, -13), P(7.5, -13), P(7.5, 13), P(-7.5, 13)], '#1a1d26')
    scr = color('#203040', SCREEN, on)
    kinds = S.cards(t)
    if kinds and on > .5:
        scr = color(SCREEN, CARD_BG[kinds[-1][0]], .35)
    p.poly([P(-6, -11), P(6, -11), P(6, 11), P(-6, 11)], scr)
    if on > .5:
        off = (t*40) % 8
        for k in range(4):
            yy = -9 + ((k*6 - off) % 20)
            p.line([P(-4, yy), P(4, yy)], '#ffffff', 1.0, a=.5*on)


def phone_light(p, t, s, front=False):
    if not S.phone_in_hand(t):
        return
    g = S.phone_glow(t)
    if g <= .01:
        return
    x, y, _ = S.phone_pos(s)
    if front:
        p.glow(x-6, y-10, 38, SCREEN, .45*g)
    else:
        p.glow(x-10, y-20, 150, SCREEN, .30*g*(.4+.6*S.gloom(t)))


# ------------------------------------------------------------------ feed cards
CARD_BG = {'beach': '#5ec8f0', 'party': '#6a3ab4', 'car': '#8ad0ff', 'trophy': '#3a5ad0', 'plane': '#7ac0ff',
           'hearts': '#ff8ab4', 'cake': '#ffd4e0', 'mountain': '#8ac8ff', 'dumbbell': '#ff9a4a',
           'music': '#2a1a4a', 'ring': '#e0d0ff', 'pool': '#4ad0e0'}


def heart(p, x, y, r, col, a=1.):
    p.ellipse((x-r, y-r*.8, x, y+r*.2), col, a=a)
    p.ellipse((x, y-r*.8, x+r, y+r*.2), col, a=a)
    p.poly([(x-r*.95, y-r*.15), (x+r*.95, y-r*.15), (x, y+r*.95)], col, a=a)


def draw_card_scene(p, kind, x0, y0, x1, y1, t):
    """Tiny glossy 'perfect life' picture inside a feed card."""
    w, h = x1-x0, y1-y0
    cx, cy = (x0+x1)/2, (y0+y1)/2
    p.rect((x0, y0, x1, y1), CARD_BG[kind])
    if kind == 'beach':
        p.rect((x0, y0+h*.55, x1, y0+h*.75), '#2a8ad0')
        p.rect((x0, y0+h*.75, x1, y1), '#f4d890')
        p.ellipse((x1-16, y0+4, x1-6, y0+14), '#fff2a0')
        p.line([(x0+14, y1-2), (x0+18, y0+10)], '#6a4a2a', 2.0)
        for a in (-160, -120, -60, -20):
            p.line([(x0+18, y0+10), (x0+18+math.cos(math.radians(a))*9, y0+10+math.sin(math.radians(a))*5+4)], '#2a9a4a', 2.0)
    elif kind == 'party':
        rnd = random.Random(2)
        for k in range(14):
            c = rnd.choice(['#ff5a8a', '#ffe45a', '#5ae0ff', '#9aff6a'])
            px_, py_ = rnd.uniform(x0+3, x1-3), y0 + ((rnd.uniform(0, h) + t*14) % h)
            p.rect((px_-1.2, py_-1.2, px_+1.2, py_+1.2), c)
        for k, c in enumerate(('#ff5a6a', '#ffd84a', '#5ab4ff')):
            bx = x0+12+k*16
            p.ellipse((bx-5, y0+8, bx+5, y0+20), c)
            p.line([(bx, y0+20), (bx+1, y1-2)], '#ffffff', .7)
    elif kind == 'car':
        p.rect((x0, y1-8, x1, y1), '#5a5a64')
        p.poly([(cx-20, y1-9), (cx-18, y1-16), (cx-8, y1-17), (cx-3, y1-24), (cx+10, y1-24), (cx+16, y1-17),
                (cx+22, y1-15), (cx+22, y1-9)], '#ff3a3a')
        p.rect((cx-1, y1-22, cx+9, y1-18), '#bfe8ff')
        for wx in (cx-11, cx+13):
            p.ellipse((wx-4, y1-13, wx+4, y1-5), '#20222a')
    elif kind == 'trophy':
        p.poly([(cx-10, y0+6), (cx+10, y0+6), (cx+7, y0+18), (cx-7, y0+18)], '#ffcc3a')
        p.rect((cx-2, y0+18, cx+2, y0+24), '#e0a82a')
        p.rect((cx-7, y0+24, cx+7, y0+28), '#c0882a')
        for k in range(5):
            sx = x0+6+k*13
            p.ellipse((sx-1.2, y0+5+(k % 2)*8, sx+1.2, y0+7.4+(k % 2)*8), '#ffffff')
    elif kind == 'plane':
        p.ellipse((x0+6, y1-12, x0+30, y1-2), '#ffffff', a=.9)
        p.ellipse((x1-28, y0+10, x1-6, y0+20), '#ffffff', a=.9)
        px_ = cx + ((t*20) % 10) - 5
        p.poly([(px_-14, cy), (px_+12, cy-2), (px_+15, cy), (px_+12, cy+2)], '#f8f8ff')
        p.poly([(px_-2, cy), (px_-8, cy+9), (px_-4, cy+9), (px_+4, cy)], '#d8dce8')
        p.poly([(px_-12, cy), (px_-15, cy-6), (px_-12, cy-6), (px_-8, cy)], '#d8dce8')
    elif kind == 'hearts':
        heart(p, cx-8, cy, 8, '#ff2a5a')
        heart(p, cx+9, cy-3, 6, '#ffffff')
    elif kind == 'cake':
        p.rect((cx-16, cy-2, cx+16, y1-3), '#ffffff')
        p.rect((cx-16, cy+4, cx+16, cy+8), '#ff7aa8')
        for k in range(4):
            fx = cx-12+k*8
            p.line([(fx, cy-2), (fx, cy-9)], '#5ab4ff', 1.6)
            p.ellipse((fx-1.6, cy-14, fx+1.6, cy-9), '#ffcc3a')
    elif kind == 'mountain':
        p.poly([(x0, y1), (x0+20, y0+10), (x0+40, y1)], '#4a6a9a')
        p.poly([(x0+24, y1), (x0+46, y0+6), (x1, y1)], '#5a7aaa')
        p.poly([(x0+42, y0+12), (x0+46, y0+6), (x0+51, y0+13)], '#ffffff')
        p.ellipse((x1-14, y0+3, x1-5, y0+12), '#fff2a0')
    elif kind == 'dumbbell':
        p.rect((cx-14, cy-1.6, cx+14, cy+1.6), '#30323a')
        for sx in (-14, 14):
            p.rect((cx+sx-3, cy-9, cx+sx+3, cy+9), '#30323a', radius=1.5)
        p.line([(x0+6, y0+6), (x0+12, y0+12)], '#ffffff', 1.4)
    elif kind == 'music':
        for k, c in enumerate(('#ff5ad8', '#5ae0ff', '#ffe45a')):
            p.poly([(x0+12+k*22, y0), (x0+4+k*22, y1), (x0+20+k*22, y1)], c, a=.35)
        p.ellipse((cx-8, cy+2, cx-2, cy+7), '#ffffff')
        p.line([(cx-2, cy+4), (cx-2, cy-10), (cx+6, cy-8)], '#ffffff', 1.6)
    elif kind == 'ring':
        ring(p, cx, cy+6, 9, 9, '#e0a82a', 3)
        p.poly([(cx-6, cy-4), (cx, cy-12), (cx+6, cy-4), (cx, cy+1)], '#bff4ff')
    elif kind == 'pool':
        for k in range(3):
            yy = y0+8+k*8
            p.line([(x0+4, yy), (cx, yy-2), (x1-4, yy)], '#bff4ff', 1.2)
        p.ellipse((cx-9, cy-2, cx+9, cy+12), '#ff5a6a')
        p.ellipse((cx-4, cy+3, cx+4, cy+7), CARD_BG['pool'])


def draw_feed(p, t):
    for kind, x, y, sc, a, tilt in S.cards(t):
        if a <= .01:
            continue
        w, h = 72*sc, 56*sc
        p.glow(x, y, 70*sc, SCREEN, .35*a)
        x0, y0 = x-w/2, y-h/2
        p.rect((x0-1.5, y0-1.5, x0+w+1.5, y0+h+1.5), SCREEN, a=.55*a, radius=6*sc)
        p.rect((x0, y0, x0+w, y0+h), '#ffffff', a=a, radius=5*sc)
        if sc > .5:
            # draw the picture on a separate layer to apply alpha cleanly
            pad = 4*sc
            draw_card_scene_alpha(p, kind, x0+pad, y0+pad, x0+w-pad, y0+h-15*sc, t, a)
            heart(p, x0+pad+5*sc, y0+h-7*sc, 4*sc, '#ff3a5a', a=a)
            p.rect((x0+pad+13*sc, y0+h-9.5*sc, x0+pad+38*sc, y0+h-5.5*sc), '#c8ccd6', a=a, radius=2)
            p.rect((x0+w-pad-14*sc, y0+h-9.5*sc, x0+w-pad, y0+h-5.5*sc), '#e0e4ea', a=a, radius=2)


def draw_card_scene_alpha(p, kind, x0, y0, x1, y1, t, a):
    if a >= .99:
        draw_card_scene(p, kind, x0, y0, x1, y1, t)
        return
    layer = Image.new('RGBA', p.im.size)
    q = p.clone(layer)
    draw_card_scene(q, kind, x0, y0, x1, y1, t)
    layer.putalpha(layer.getchannel('A').point(lambda v: round(v*a)))
    p.im.paste(layer, (0, 0), layer)


# ------------------------------------------------------------------ bird
def draw_bird(p, t):
    b = S.bird(t)
    if not b:
        return
    x, y, flap, landed = b
    col = '#5a4a8a'
    p.ellipse((x-6, y-5, x+5, y+3), col)
    p.ellipse((x+2, y-8, x+8, y-2), col)
    p.poly([(x+8, y-5.5), (x+11, y-4.5), (x+8, y-3.5)], '#ffb03a')
    p.ellipse((x+4.5, y-6.4, x+6, y-4.9), '#ffffff')
    p.poly([(x-6, y-2), (x-11, y-5), (x-10, y)], col)
    wing = -6*flap if not landed else 0
    p.poly([(x-3, y-3), (x+3, y-3), (x-1, y-3+wing-4)], color(col, '#ffffff', .2))
    if landed:
        p.line([(x-1, y+3), (x-1, y+6)], '#ffb03a', .8)
        p.line([(x+2, y+3), (x+2, y+6)], '#ffb03a', .8)
